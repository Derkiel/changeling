#!/usr/bin/env python3
"""의미 검색 서버. 임베딩 모델을 메모리에 올려 두고 changeling 의 질의에 답한다.

전용 가상환경(~/.changeling/dense/venv)의 파이썬으로 돈다. changeling.py 는 표준 라이브러리만 쓰므로 모델을 직접
부르지 않고, 이 서버에 소켓으로 묻는다(plugin/scripts/dense.py).

  dense_server.py serve    소켓을 열고 질의를 받는다. 한동안 질의가 없으면 스스로 끝난다
  dense_server.py check    모델을 올려 질의 하나를 바꿔 보고 끝낸다 (설치 확인)
  dense_server.py eval     평가 세트(plugin/eval/search)로 지금 설정한 모델을 잰다

모델을 올리는 데 3~13초가 든다(라이브러리 불러오기가 대부분). 그래서 질의마다 새로 띄우지 않고 한 번 띄운 것을
쓴다. 문서 쪽 벡터는 미리 계산해 색인 폴더에 두고, 바뀐 페이지만 다시 계산한다. 질문은 들어올 때 벡터로 바꾼다.
모델은 설정(dense_model, dense_kind)으로 정한다. 색인은 모델마다 따로 두므로 모델을 바꿔도 서로 섞이지 않는다.
"""
import hashlib
import json
import os
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402  (표준 라이브러리만 쓰는 모듈)
import dense  # noqa: E402

CHUNK_CHARS = 6000   # 긴 페이지는 줄 경계에서 이 길이로 나눠 넣는다. 조각의 벡터는 한 페이지로 합친다
MAX_CHUNKS = 20
BATCH = 4            # 색인은 몇 쪽씩 끊어 한다. 그 사이에 들어온 질의가 오래 기다리지 않게


def log(msg):
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}", flush=True)


# ---------- 모델 어댑터 ----------
# 새 모델을 붙이려면 여기 둘 가운데 맞는 종류를 고르면 된다. 둘 다 "문서 하나 = 벡터 여러 개(행렬)"로 돌려주고,
# 점수는 MaxSim(질의 벡터마다 가장 가까운 문서 벡터를 찾아 평균) 하나로 낸다. 벡터가 하나인 모델에서는 그대로 코사인 유사도다.

class Colbert:
    """토큰마다 벡터를 내는 late-interaction 모델 (PyLate). 예: nlpai-lab/KURE-v2"""

    def __init__(self, c, device):
        from pylate import models
        # float32: 모델 카드 기본(bfloat16)은 CPU에서 색인이 10배 느리다(60쪽 67.9초 → 7.1초, 1위 결과는 같다. 측정)
        self.m = models.ColBERT(model_name_or_path=c["dense_model"], device=device).float()

    def docs(self, texts):
        return self.m.encode(texts, is_query=False, batch_size=BATCH, show_progress_bar=False)

    def query(self, text):
        return self.m.encode([text], is_query=True, show_progress_bar=False)[0]


class Single:
    """문서 하나에 벡터 하나를 내는 모델 (sentence-transformers). 예: nlpai-lab/KURE-v1, BAAI/bge-m3"""

    def __init__(self, c, device):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(c["dense_model"], device=device)
        self.qp, self.dp = str(c.get("dense_query_prefix") or ""), str(c.get("dense_doc_prefix") or "")

    def docs(self, texts):
        return [v[None, :] for v in self.m.encode([self.dp + t for t in texts], batch_size=BATCH, show_progress_bar=False)]

    def query(self, text):
        return self.m.encode([self.qp + text], show_progress_bar=False)[0][None, :]


KINDS = {"colbert": Colbert, "single": Single}


def load_model(c):
    kind = str(c.get("dense_kind") or "colbert")
    if kind not in KINDS:
        raise SystemExit(f"dense_kind 는 {', '.join(KINDS)} 가운데 하나여야 한다: {kind!r}")
    return KINDS[kind](c, str(c.get("dense_device") or "cpu"))


def unit(np, m):
    m = np.asarray(m, dtype=np.float32)
    if m.ndim == 1:
        m = m[None, :]
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


# ---------- 색인 ----------

def page_text(p):
    return f"{p.slug}\n{p.meta.get('description', '')}\n{p.body}"


def chunks(text):
    if len(text) <= CHUNK_CHARS:
        return [text]
    out, cur = [], ""
    for ln in text.splitlines(keepends=True):
        while len(ln) > CHUNK_CHARS:  # 줄 하나가 너무 길면 그 줄도 자른다
            out.append(cur + ln[:CHUNK_CHARS - len(cur)])
            ln, cur = ln[CHUNK_CHARS - len(cur):], ""
        if len(cur) + len(ln) > CHUNK_CHARS:
            out.append(cur)
            cur = ""
        cur += ln
    if cur.strip():
        out.append(cur)
    return out[:MAX_CHUNKS]


class Index:
    """페이지 → 벡터 행렬. 디스크에는 페이지마다 float16 파일 하나와 목록(manifest.json)을 둔다."""

    def __init__(self, np, model, root, brain):
        self.np, self.model, self.root, self.brain = np, model, root, brain
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()         # 모델은 한 번에 한 곳에서만 쓴다
        self.data = {}                       # rel -> float32 행렬
        self.sig = {}                        # rel -> 내용 서명
        self.live = {}                       # rel -> (kind, status): 지금 두뇌에 있는 페이지
        self.packed = None                   # (큰 행렬, 페이지 시작 위치, rel 목록)
        self.pending = 0
        self.calib = None                    # 알림 문턱. 색인 스레드가 채운다
        self.scanned = 0.0
        self.wake = threading.Event()
        try:
            manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
        for rel, e in manifest.items():
            f = self.root / e.get("file", "")
            try:
                self.data[rel] = np.load(f).astype(np.float32)
                self.sig[rel] = e.get("sig")
            except (OSError, ValueError):
                continue

    def scan(self):
        """두뇌의 지금 페이지 목록과 바뀐 것. 파일을 다 읽으므로 몇 초에 한 번만 한다."""
        todo, live = [], {}
        for p in changeling.pages(self.brain):
            if not p.meta or not p.kind or p.status in changeling.DEAD:
                continue
            text = page_text(p)
            sig = hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
            live[p.rel] = (p.kind, p.status)
            if self.sig.get(p.rel) != sig:
                todo.append((p.rel, sig, text))
        self.live, self.pending, self.scanned = live, len(todo), time.time()
        return todo

    def build(self):
        np = self.np
        todo = self.scan()
        for i in range(0, len(todo), BATCH):
            part = todo[i:i + BATCH]
            pieces = [chunks(t) for _, _, t in part]
            with self.lock:
                vecs = self.model.docs([c for cs in pieces for c in cs])
            at = 0
            for (rel, sig, _), cs in zip(part, pieces):
                m = np.concatenate([unit(np, v) for v in vecs[at:at + len(cs)]], axis=0)
                at += len(cs)
                name = hashlib.sha1(rel.encode("utf-8")).hexdigest()[:20] + ".npy"
                tmp = self.root / (name + ".tmp.npy")
                np.save(tmp, m.astype(np.float16))
                os.replace(tmp, self.root / name)
                self.data[rel], self.sig[rel] = m, sig
            self.pending = max(0, len(todo) - i - len(part))
            self.packed = None
            self.save()
        gone = [rel for rel in self.data if rel not in self.live]
        for rel in gone:  # 없어진 페이지의 벡터는 지운다(이 폴더는 다시 만들 수 있는 색인만 담는다)
            self.data.pop(rel, None)
            self.sig.pop(rel, None)
            try:
                (self.root / (hashlib.sha1(rel.encode("utf-8")).hexdigest()[:20] + ".npy")).unlink()
            except OSError:
                pass
        if gone:
            self.packed = None
            self.save()

    def save(self):
        manifest = {rel: {"sig": self.sig[rel], "n": int(self.data[rel].shape[0]),
                          "file": hashlib.sha1(rel.encode("utf-8")).hexdigest()[:20] + ".npy"} for rel in self.data}
        changeling.write_atomic(self.root / "manifest.json", json.dumps(manifest, ensure_ascii=False))

    def loop(self, c):
        while True:
            self.wake.wait()
            self.wake.clear()
            try:
                self.build()
                if self.calib is None:
                    self.calib = calibrate(self.np, self.model, c, self.lock)
                    log(f"알림 문턱 {self.calib}")
            except Exception as e:  # 색인이 실패해도 서버는 있는 색인으로 계속 답한다
                log(f"색인 실패: {type(e).__name__}: {e}")

    def search(self, q):
        """[[페이지 경로, 점수]] 를 색인된 모든 페이지에 대해 점수 순으로. 종류를 거르고 글자 검색과 합치는 일은 묻는 쪽이 한다."""
        np = self.np
        if time.time() - self.scanned > 15:  # 페이지를 직접 고친 경우도 다음 질의쯤에는 따라온다
            self.wake.set()
        with self.lock:
            qv = unit(np, self.model.query(q))
        packed = self.packed
        if packed is None:
            rels = [r for r in self.data if self.data[r].shape[0]]
            if not rels:
                return []
            packed = self.packed = pack(np, [self.data[r] for r in rels]) + (rels,)
        big, offs, rels = packed
        score = maxsim(np, qv, big, offs)
        return [[rels[i], round(float(score[i]), 4)] for i in np.argsort(-score)]


def pack(np, mats):
    offs, n = [], 0
    for m in mats:
        offs.append(n)
        n += m.shape[0]
    return np.concatenate(mats, axis=0), np.asarray(offs)


def maxsim(np, qv, big, offs):
    """질의 벡터마다 그 페이지에서 가장 가까운 벡터를 찾아 평균한다. 벡터가 하나인 모델에서는 코사인 유사도와 같다."""
    return np.maximum.reduceat(qv @ big.T, offs, axis=1).mean(axis=0)


# ---------- 알림 문턱 보정 ----------

def percentile(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def calibrate(np, model, c, lock=None):
    """요청마다 관련 페이지를 알릴 때 쓰는 문턱을 이 모델의 점수 눈금에 맞춰 잡는다.

    점수의 크기는 모델마다 다르다. 그래서 문턱을 숫자로 박아 두지 않고, 평가 세트의 무관한 요청 30개가 평가 세트의 60쪽에서
    얻는 1위 점수의 분포에서 뽑는다: hi 는 무관한 요청의 93%가 넘지 못하는 점수, lo 는 75%가 넘지 못하는 점수,
    gap 은 무관한 요청의 95%에서 1위와 2위의 차이가 이보다 작은 값. 모델을 바꾸면 처음 뜰 때 한 번 다시 잡는다(10초쯤).
    KURE-v2 에서는 hi 0.565, lo 0.478, gap 0.114 가 나온다(2026-12-12 측정)."""
    ev = Path(__file__).resolve().parent.parent / "eval" / "search"
    texts = []
    for p in sorted((ev / "corpus").glob("*.md")):
        meta, body = changeling.parse_fm(p.read_text(encoding="utf-8"))
        texts.append(f"{p.stem}\n{meta.get('description', '')}\n{body}")
    neg = [x.strip() for x in (ev / "negatives.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    # 문턱은 질의 앞에 붙이는 말과 평가 세트에도 달려 있다. 그것이 바뀌면 옛 문턱을 쓰지 않고 다시 잡는다
    made_from = hashlib.sha1("\x00".join([str(c.get("dense_query_prefix") or "")] + texts + neg).encode("utf-8")).hexdigest()[:8]
    f = dense.home() / "calib" / f"{dense.model_key(c)}-{made_from}.json"
    try:
        got = json.loads(f.read_text(encoding="utf-8"))
        if all(isinstance(got.get(k), float) for k in ("hi", "lo", "gap")):
            return got
    except (OSError, ValueError):
        pass
    mats = []
    for i in range(0, len(texts), BATCH):  # 조금씩 끊어서, 그 사이에 들어온 질의가 오래 기다리지 않게
        with (lock or threading.Lock()):
            mats += [unit(np, v) for v in model.docs(texts[i:i + BATCH])]
    big, offs = pack(np, mats)
    tops, gaps = [], []
    for q in neg:
        with (lock or threading.Lock()):
            qv = unit(np, model.query(q))
        sc = np.sort(maxsim(np, qv, big, offs))[::-1]
        tops.append(float(sc[0]))
        gaps.append(float(sc[0] - sc[1]))
    got = {"hi": round(percentile(tops, 0.93), 3), "lo": round(percentile(tops, 0.75), 3),
           "gap": round(percentile(gaps, 0.95), 3), "model": c["dense_model"], "at": changeling.now()}
    f.parent.mkdir(parents=True, exist_ok=True)
    changeling.write_atomic(f, json.dumps(got, ensure_ascii=False))
    return got


# ---------- 서버 ----------

def serve():
    c = changeling.cfg()
    d = dense.home()
    d.mkdir(parents=True, exist_ok=True)
    lock = dense.hold_lock()  # 서버는 하나만 뜬다
    if lock is None:
        return
    t0 = time.time()
    polite(c)
    import numpy as np
    model = load_model(c)
    brain = changeling.brain()
    key = dense.index_dir(c).name
    ix = Index(np, model, dense.index_dir(c), brain)
    log(f"모델 {c['dense_model']} ({c.get('dense_kind') or 'colbert'}) 준비 {time.time() - t0:.1f}초, 색인 {len(ix.data)}쪽")
    threading.Thread(target=ix.loop, args=(c,), daemon=True).start()
    ix.wake.set()
    srv, addr, token = dense.listen()
    info = {"pid": os.getpid(), "addr": addr, "token": token, "model": c["dense_model"],
            "kind": c.get("dense_kind") or "colbert", "started": changeling.now(), "load_seconds": round(time.time() - t0, 1)}
    dense.write_private(d / "server.json", json.dumps(info, ensure_ascii=False))
    idle = 60 * float(c.get("dense_idle_min", 30))
    last, served = time.time(), 0
    srv.settimeout(5)
    try:
        while True:
            if time.time() - last > idle and not ix.pending:
                log(f"{idle / 60:.0f}분 동안 질의가 없어 끝낸다 (답한 질의 {served}건)")
                break
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            with conn:
                try:
                    conn.settimeout(5)
                    req = json.loads(dense.read_line(conn) or "{}")
                    if token and req.get("token") != token:
                        continue
                    op = req.get("op")
                    if req.get("key") not in (None, key):
                        # 설정한 모델이나 두뇌가 바뀌었다. 물러나면 묻는 쪽이 새 설정으로 다시 띄운다
                        conn.sendall(b'{"ok": false, "error": "key"}\n')
                        log("모델이나 두뇌 설정이 바뀌어 끝낸다")
                        break
                    if op == "search":
                        t = time.time()
                        res = {"ok": True, "hits": ix.search(str(req.get("q", ""))[:2000]), "calib": ix.calib,
                               "ms": int((time.time() - t) * 1000)}
                        served += 1
                        last = time.time()
                    elif op == "reindex":
                        ix.wake.set()
                        res = {"ok": True}
                    elif op == "stop":
                        conn.sendall(b'{"ok": true}\n')
                        break
                    else:
                        res = {"ok": True}
                    res.update(model=info["model"], kind=info["kind"], indexed=len(ix.data), pending=ix.pending,
                               served=served, started=info["started"])
                    conn.sendall(json.dumps(res, ensure_ascii=False).encode("utf-8") + b"\n")
                except (OSError, ValueError) as e:
                    log(f"요청 처리 실패: {type(e).__name__}: {e}")
    finally:
        srv.close()
        dense.forget_server(os.getpid())
        lock.close()


def polite(c):
    """뒤에서 도는 프로세스다. 우선순위를 낮추고 코어의 절반만 쓴다(첫 색인 때 컴퓨터가 느려지지 않게)."""
    try:
        os.nice(10)
    except (OSError, AttributeError):
        pass
    try:
        import torch
        torch.set_num_threads(int(c.get("dense_threads") or max(1, (os.cpu_count() or 2) // 2)))
    except (ImportError, RuntimeError, ValueError):
        pass


def overrides(c, argv):
    for flag, key in (("--model", "dense_model"), ("--kind", "dense_kind"), ("--query-prefix", "dense_query_prefix"),
                      ("--doc-prefix", "dense_doc_prefix")):
        if flag in argv:
            c[key] = argv[argv.index(flag) + 1]
    return c


def check(argv):
    c = overrides(changeling.cfg(), argv)
    t0 = time.time()
    import numpy as np
    model = load_model(c)
    q = unit(np, model.query("몸이 안 좋아서 오늘 못 나갈 것 같은데 누구한테 말해"))
    dv = unit(np, model.docs(["sick-leave\n병가 신청\n- 병가는 당일 오전 9시까지 팀장에게 알린다."])[0])
    print(json.dumps({"ok": True, "model": c["dense_model"], "kind": c.get("dense_kind") or "colbert",
                      "query_vectors": int(q.shape[0]), "dim": int(q.shape[1]),
                      "score": round(float((q @ dv.T).max(axis=1).mean()), 3), "seconds": round(time.time() - t0, 1)},
                     ensure_ascii=False))


def evaluate(argv):
    """평가 세트로 모델을 잰다. 실제 검색 경로(changeling.search, changeling.related)를 그대로 쓴다.
    새 모델로 바꾸기 전에 --model 로 견줘 볼 수 있다(이미 받아 둔 모델만)."""
    import shutil
    import tempfile
    import numpy as np
    c = overrides(changeling.cfg(), argv)
    ev = Path(__file__).resolve().parent.parent / "eval" / "search"
    read = lambda name: [x.strip() for x in (ev / name).read_text(encoding="utf-8").splitlines() if x.strip()]
    sets = {"본": ([json.loads(x) for x in read("queries.jsonl")], read("negatives.txt")),
            "검증": ([json.loads(x) for x in read("queries-held.jsonl")], read("negatives-held.txt"))}
    alias = json.loads((ev / "aliases.json").read_text(encoding="utf-8"))
    polite(c)
    t0 = time.time()
    model = load_model(c)
    out = {"model": c["dense_model"], "kind": c.get("dense_kind") or "colbert", "load_seconds": round(time.time() - t0, 1)}
    cal = out["calib"] = calibrate(np, model, c)
    out["sets"] = {}
    for with_alias in (False, True):
        tmp = Path(tempfile.mkdtemp(prefix="changeling-eval-"))
        try:
            b = tmp / "brain"
            (b / "domain").mkdir(parents=True)
            for p in (ev / "corpus").glob("*.md"):
                text = p.read_text(encoding="utf-8")
                if with_alias:
                    head, sep, rest = text.partition("\n# ")
                    title, _, body = rest.partition("\n")
                    text = f"{head}{sep}{title}\n\n{changeling.ALIAS}: {', '.join(alias[p.stem])}\n{body}"
                (b / "domain" / p.name).write_text(text, encoding="utf-8")
            ix = Index(np, model, tmp / "index", b)
            t = time.time()
            ix.build()
            built = time.time() - t
            ms = []

            def ask(q, both=True):
                t1 = time.time()
                got = dict(ix.search(q))
                ms.append((time.time() - t1) * 1000)
                return got, cal

            none = lambda q: (None, None)
            for name, (qs, neg) in sets.items():
                for label, fn in (("의미+글자", ask), ("글자만", none)):
                    top = {q["q"]: [r[3].slug for r in changeling.search(b, q["q"], 3, dense=fn)] for q in qs}
                    told = {q["q"]: [p.slug for p in changeling.related(b, q["q"], dense=fn)] for q in qs}
                    types = sorted({q["type"] for q in qs})
                    out["sets"][f"{name} · {'찾는 말 있음' if with_alias else '찾는 말 없음'} · {label}"] = {
                        "r1": sum(top[q["q"]][:1] == q["gold"] for q in qs),
                        "r3": sum(q["gold"][0] in top[q["q"]] for q in qs), "of": len(qs),
                        "r3_by_type": {t_: f"{sum(q['gold'][0] in top[q['q']] for q in qs if q['type'] == t_)}/"
                                           f"{sum(1 for q in qs if q['type'] == t_)}" for t_ in types},
                        "told": sum(q["gold"][0] in told[q["q"]] for q in qs),
                        "told_extra": sum(len([x for x in told[q["q"]] if x != q["gold"][0]]) for q in qs),
                        "noise": sum(bool(changeling.related(b, q, dense=fn)) for q in neg), "noise_of": len(neg)}
            out[f"index_seconds_{'alias' if with_alias else 'plain'}"] = round(built, 1)
            out["query_ms"] = int(sum(ms) / max(1, len(ms)))
            out["vectors"] = int(sum(m.shape[0] for m in ix.data.values()))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if "--json" in argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"모델 {out['model']} ({out['kind']}) · 올리는 데 {out['load_seconds']}초 · 60쪽 색인 {out['index_seconds_plain']}초 · "
          f"질의 {out['query_ms']} ms · 알림 문턱 hi {cal['hi']} lo {cal['lo']} gap {cal['gap']}")
    print("세트 · 조건 · 방식 | 1위 정답 | 3위 안 정답 | 알린 정답 (정답 아닌 알림) | 무관한 요청에 알림")
    for name, r in out["sets"].items():
        print(f"{name} | {r['r1']}/{r['of']} | {r['r3']}/{r['of']} | {r['told']}/{r['of']} (+{r['told_extra']}) | {r['noise']}/{r['noise_of']}")


if __name__ == "__main__":
    action = (sys.argv[1:] or ["serve"])[0]
    if action == "serve":
        serve()
    elif action == "check":
        check(sys.argv[2:])
    elif action == "eval":
        evaluate(sys.argv[2:])
    else:
        sys.exit(__doc__)
