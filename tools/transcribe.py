#!/usr/bin/env python3
"""영상·음성 파일을 이 컴퓨터에서 받아쓴다. 파일을 외부 서비스로 보내지 않는다.

mlx-whisper 가 설치된 Python 으로 돌린다 (Apple Silicon 전용).
    <가상환경>/bin/python tools/transcribe.py <파일> [<파일> ...]
결과는 각 파일과 같은 폴더의 transcript.txt 다. 한 폴더에 파일이 여럿이면 <파일 이름>.transcript.txt 로 쓴다.
모델은 처음 돌릴 때 한 번 내려받는다 (mlx-community/whisper-large-v3-turbo, 약 1.6GB).
"""
import sys
from collections import Counter
from pathlib import Path


def main(argv):
    files = [Path(a) for a in argv]
    if not files or any(not f.is_file() for f in files):
        sys.exit(__doc__)
    try:
        import mlx_whisper
    except ImportError:
        sys.exit("mlx-whisper 가 없습니다. 가상환경을 만들어 `pip install mlx-whisper` 를 한 뒤 그 Python 으로 돌리세요.")
    per_dir = Counter(f.parent for f in files)
    for f in files:
        text = mlx_whisper.transcribe(str(f), path_or_hf_repo="mlx-community/whisper-large-v3-turbo",
                                      verbose=None).get("text", "").strip()
        out = f.parent / ("transcript.txt" if per_dir[f.parent] == 1 else f"{f.stem}.transcript.txt")
        out.write_text(text + "\n", encoding="utf-8")
        print(f"{out} ({len(text)}자)")


if __name__ == "__main__":
    main(sys.argv[1:])
