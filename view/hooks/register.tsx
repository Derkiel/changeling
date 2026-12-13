import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Brain, ViewAgent, ViewBrain, ViewSession, ViewTool } from '../types'

const PANE = 'changeling-view'
const TITLE = '작업 현황'
// 사람이 패널을 닫았다는 기억. 세션을 넘어 남아야 하므로 $.state 가 아니라 $.store 에 둔다.
const CLOSED = 'closedByPerson'
const TICK_MS = 60_000

// 값의 모양을 바꾸면 태그를 올린다: 예전 코드가 남긴 값은 핫 리로드 뒤에도 남아 있기 때문이다.
const SESSION0: ViewSession = { status: 'idle', tokensIn: 0, tokensOut: 0, advisorCalls: 0 }
const sessionAtom = atom({ plugin: 'changeling-view', key: 'session' } as const, SESSION0, { shape: 'session-1' })
const agentsAtom = atom({ plugin: 'changeling-view', key: 'agents' } as const, [], { shape: 'agents-1' })
const toolsAtom = atom({ plugin: 'changeling-view', key: 'tools' } as const, [], { shape: 'tools-1' })
const brainAtom = atom({ plugin: 'changeling-view', key: 'brain' } as const, { status: 'unread', isRunning: false }, { shape: 'brain-2' })

// session.start 에서 만든, $ 를 쓰는 동작들. $ 는 변수에 담거나 넘길 수 없어 클로저로 붙잡아 둔다.
// 모듈 변수는 리로드 때 처음부터 다시 시작하고, 엔진도 리로드 때 타이머를 멈추므로 둘이 같이 사라져 맞는다.
type Ops = { refresh: (force: boolean) => Promise<void>; setup: (withModel: boolean) => Promise<void>; startTimer: () => void }
let ops: Ops | undefined
let tick: { cancel: () => void } | undefined

const quiet = (p: Promise<unknown> | undefined): void => void p?.catch(() => {})
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b)

function stopTimer(): void {
  tick?.cancel()
  tick = undefined
}

// ---------- view.json ----------

const num = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) ? v : 0)
const str = (v: unknown): string => (typeof v === 'string' ? v : '')
const isObj = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === 'object' && !Array.isArray(v)
const obj = (v: unknown): Record<string, unknown> => (isObj(v) ? v : {})
const arr = (v: unknown): unknown[] => (Array.isArray(v) ? v : [])

// 핵심 도구가 나중에 키를 더하거나 빼도 패널이 죽지 않게, 쓰는 키만 형식을 확인해 옮긴다.
function normalize(raw: Record<string, unknown>): Brain {
  const p = obj(raw.pending)
  const k = isObj(raw.knowledge) ? raw.knowledge : undefined
  const m = isObj(raw.maintain) ? raw.maintain : undefined
  return {
    ts: str(raw.ts),
    tasks: arr(raw.tasks).map(t => str(obj(t).title)).filter(t => t !== ''),
    pending: {
      working: num(p.working),
      unverified: num(p.unverified),
      conflicts: num(p.conflicts),
      candidates: num(p.candidates),
      drifted: num(p.drifted),
    },
    knowledge: k && { confirmed: num(k.confirmed), process: num(k.process), lessons: num(k.lessons) },
    due: arr(raw.due).map(str).filter(d => d !== ''),
    maintain: m && {
      mode: str(m.mode) || 'auto',
      runningUntil: str(m.running_until) || undefined,
      last: str(m.last) || undefined,
      ok: typeof m.ok === 'boolean' ? m.ok : undefined,
      note: str(m.note),
      fails: num(m.fails),
      model: str(m.model),
      seconds: typeof m.seconds === 'number' ? m.seconds : undefined,
    },
    recent: arr(raw.recent)
      .map(r => ({ ts: str(obj(r).ts), text: str(obj(r).text) }))
      .filter(r => r.text !== ''),
    routines: arr(raw.routines)
      .map(r => ({ name: str(obj(r).name), status: str(obj(r).status), schedule: str(obj(r).schedule) }))
      .filter(r => r.name !== ''),
    exam: str(raw.exam),
  }
}

// 죽은 정리 프로세스가 running_until 을 남길 수 있어, 그 시각이 지났으면 돌고 있지 않은 것으로 본다.
function isRunning(brain: Brain, now: number): boolean {
  const until = Date.parse(brain.maintain?.runningUntil ?? '')
  return Number.isFinite(until) && now < until
}

// 핵심 도구(changeling.py)와 같은 규칙: CHANGELING_HOME, 없으면 ~/.changeling, 앞의 ~ 는 홈으로 펼친다.
function viewPath(custom: string | undefined, home: string | undefined): string | undefined {
  let base = custom !== undefined && custom !== '' ? custom : '~/.changeling'
  if (base === '~' || base.startsWith('~/')) {
    if (home === undefined || home === '') return undefined
    base = home + base.slice(1)
  }
  return `${base.replace(/\/+$/, '')}/view.json`
}

function parseBrain(text: string, now: number): ViewBrain {
  const raw: unknown = JSON.parse(text)
  if (!isObj(raw)) return { status: 'missing', isRunning: false }
  const brain = normalize(raw)
  return { status: 'ok', brain, isRunning: isRunning(brain, now) }
}

function advisorFrom(setting: unknown, disabled: string | undefined): string | undefined {
  const isOff = disabled !== undefined && disabled !== '' && disabled !== '0' && disabled.toLowerCase() !== 'false'
  return !isOff && typeof setting === 'string' && setting !== '' && setting !== 'off' ? setting : undefined
}

function markEnded(list: ViewAgent[], id: string, status: ViewAgent['status'], now: number): ViewAgent[] {
  return list.map(a => (a.id === id && a.status === 'running' ? { ...a, status, endedAt: now } : a))
}

// ---------- 도구 호출 요약 ----------

const FILE_TOOLS = new Set(['Read', 'Write', 'Edit', 'MultiEdit', 'NotebookEdit'])
// 비밀값일 수 있는 긴 토막(키, 토큰)은 접는다. 경로는 / 로 끊겨 이 길이에 잘 안 걸린다.
// 자르기 전에 접어야 30자 끝에 걸린 키 앞부분이 길이 조건을 피해 남지 않는다.
const mask = (s: string): string => s.replace(/[A-Za-z0-9_+=-]{24,}/g, '…')
const clip = (s: string): string => mask(s.replace(/\s+/g, ' ').trim()).slice(0, 30)
const basename = (p: string): string => p.split(/[\\/]/).pop() ?? ''

function host(url: string): string {
  try {
    return new URL(url).host
  } catch {
    return ''
  }
}

// 요약에 쓸 글과, 비밀값 가리기($.session.redact)를 거쳐야 하는지.
function summaryOf(tool: string, input: Record<string, unknown>): { text: string; isFree: boolean } {
  if (FILE_TOOLS.has(tool)) return { text: basename(str(input.file_path) || str(input.notebook_path)), isFree: false }
  // 주소는 쿼리에 토큰이 붙을 수 있어 호스트만 보인다.
  if (tool === 'WebFetch') return { text: host(str(input.url)), isFree: false }
  if (tool === 'Agent' || tool === 'Task') return { text: str(input.description), isFree: false }
  if (tool === 'Skill') return { text: str(input.skill), isFree: false }
  if (tool === 'Bash' || tool === 'PowerShell') return { text: str(input.command), isFree: true }
  if (tool === 'Grep' || tool === 'Glob') return { text: str(input.pattern), isFree: true }
  if (tool === 'WebSearch') return { text: str(input.query), isFree: true }
  // 그 밖의 도구(MCP 등)는 입력 모양을 몰라 아무것도 옮기지 않는다.
  return { text: '', isFree: false }
}

// ---------- 그리기 ----------

type Line = { text: string; dim?: boolean; head?: boolean }

function family(id: string): string {
  const m = /(haiku|sonnet|opus|fable)/i.exec(id)
  return m?.[1] !== undefined ? m[1].toLowerCase() : id || '모델 모름'
}

// claude-haiku-4-5-20251001 → haiku 4.5, sonnet[1m] → sonnet 1M. 날짜 꼬리는 버전으로 읽지 않는다.
function shortModel(id: string): string {
  const m = /(haiku|sonnet|opus|fable)(?:[-_ ](\d{1,2})(?!\d)(?:[-.](\d{1,2})(?!\d))?)?/i.exec(id)
  if (m?.[1] === undefined) return id.slice(0, 24)
  const version = m[2] === undefined ? '' : m[3] === undefined ? ` ${m[2]}` : ` ${m[2]}.${m[3]}`
  return `${m[1].toLowerCase()}${version}${/\[1m\]/i.test(id) ? ' 1M' : ''}`
}

function tokens(n: number): string {
  if (n < 1000) return String(n)
  if (n < 1_000_000) return `${(n / 1000).toFixed(n < 10_000 ? 1 : 0)}k`
  return `${(n / 1_000_000).toFixed(1)}M`
}

function duration(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000))
  if (s < 60) return `${s}초`
  if (s < 3600) return `${Math.floor(s / 60)}분 ${s % 60}초`
  return `${Math.floor(s / 3600)}시간 ${Math.floor((s % 3600) / 60)}분`
}

// ISO 문자열의 시각을 그대로 옮긴다: 핵심 도구가 사용자의 현지 시각으로 쓰고, mod 환경의 시간대는 알 수 없다.
function when(iso: string, ref: string): string {
  const m = /^(\d{4}-(\d{2})-(\d{2}))T(\d{2}):(\d{2})/.exec(iso)
  if (m === null) return iso.slice(0, 16)
  const sameDay = ref.slice(0, 10) === m[1]
  return `${sameDay ? '' : `${m[2]}-${m[3]} `}${m[4]}:${m[5]}`
}

const STATUS: Record<ViewSession['status'], string> = { busy: '일하는 중', waiting: '입력 기다림', idle: '대기' }
const AGENT_STATUS: Record<ViewAgent['status'], string> = {
  running: '실행 중',
  done: '끝남',
  failed: '실패',
  stopped: '중단',
}

function sessionLines(s: ViewSession): Line[] {
  const status = s.status === 'waiting' && s.waitingFor === 'permission prompt' ? '권한 확인 기다림' : STATUS[s.status]
  const head = [s.model ? shortModel(s.model) : '모델 확인 중', s.effort ? `추론 ${s.effort}` : '', status]
  const lines: Line[] = [{ text: '이 세션', head: true }, { text: head.filter(Boolean).join(' · ') }]
  if (s.tokensIn + s.tokensOut > 0) lines.push({ text: `입력 ${tokens(s.tokensIn)} · 출력 ${tokens(s.tokensOut)}` })
  return lines
}

function agentLines(agents: readonly ViewAgent[], now: number): Line[] {
  // 빈 구획은 한 줄로: 인라인 패널은 높이 한도가 있어 아래 구획(두뇌)이 잘리기 쉽다.
  if (agents.length === 0) return [{ text: '서브에이전트: 아직 없음', dim: true }]
  const lines: Line[] = [{ text: '서브에이전트', head: true }]
  const counts = new Map<string, number>()
  for (const a of agents) counts.set(family(a.model), (counts.get(family(a.model)) ?? 0) + 1)
  const summary = [...counts].sort((x, y) => y[1] - x[1]).map(([name, n]) => `${name} ${n}`)
  lines.push({ text: `띄운 수: ${summary.join(' · ')}` })
  const ordered = [...agents].reverse().sort((x, y) => Number(y.status === 'running') - Number(x.status === 'running'))
  for (const a of ordered.slice(0, 8)) {
    const took = a.startedAt > 0 ? duration((a.endedAt ?? now) - a.startedAt) : ''
    const text = [`${AGENT_STATUS[a.status]} ${a.type}`, shortModel(a.model), took].filter(Boolean).join(' · ')
    lines.push({ text, dim: a.status !== 'running' })
  }
  return lines
}

function advisorLines(s: ViewSession): Line[] {
  if (s.advisorModel === undefined && s.advisorCalls === 0) return []
  const parts = [s.advisorModel === undefined ? '' : shortModel(s.advisorModel), `${s.advisorCalls}회`]
  return [{ text: `조언: ${parts.filter(Boolean).join(' · ')}` }]
}

function toolLines(tools: readonly ViewTool[]): Line[] {
  if (tools.length === 0) return [{ text: '최근 한 일: 아직 없음', dim: true }]
  const lines: Line[] = [{ text: '최근 한 일', head: true }]
  for (const t of [...tools].reverse().slice(0, 6)) {
    const name = t.tool.replace(/^mcp__/, '').replace(/__/g, ':')
    lines.push({ text: `${t.isDone ? '' : '실행 중 '}${name}${t.summary ? `  ${t.summary}` : ''}`, dim: t.isDone })
  }
  return lines
}

const ROUTINE_STATUS: Record<string, string> = { trial: '시험 운영', active: '도는 중', paused: '멈춤' }

function brainLines(view: ViewBrain): Line[] {
  const lines: Line[] = [{ text: '두뇌', head: true }]
  if (view.status === 'unread') return [...lines, { text: '읽는 중', dim: true }]
  if (view.status === 'missing' || view.brain === undefined) {
    return [...lines, { text: '두뇌가 아직 없다 (/changeling:setup)' }]
  }
  const b = view.brain
  if (b.tasks.length === 0) lines.push({ text: '진행 중 작업 없음', dim: true })
  for (const title of b.tasks.slice(0, 3)) lines.push({ text: `진행 중: ${title}` })
  const p = b.pending
  const waiting: [string, number][] = [
    ['미확인', p.working],
    ['[?]', p.unverified],
    ['충돌', p.conflicts],
    ['후보 교훈', p.candidates],
    ['바뀐 확정', p.drifted],
  ]
  const shown = waiting.filter(([, n]) => n > 0).map(([label, n]) => `${label} ${n}`)
  if (shown.length > 0) lines.push({ text: `확인 대기: ${shown.join(' · ')}` })
  const m = b.maintain
  if (m !== undefined) {
    if (m.mode === 'off') lines.push({ text: '자동 정리 꺼짐' })
    else if (view.isRunning) lines.push({ text: `정리 중${m.model ? ` (${m.model})` : ''}` })
    else if (m.fails >= 2) lines.push({ text: `${m.fails}번 연속 실패${m.note ? `: ${m.note}` : ''}` })
    else if (m.last !== undefined) {
      const result = m.ok === true ? '성공' : m.ok === false ? '실패' : ''
      const secs = m.seconds === undefined ? '' : `${Math.round(m.seconds)}초`
      lines.push({ text: [`마지막 정리 ${when(m.last, b.ts)}`, result, secs, m.model].filter(Boolean).join(' · ') })
    } else lines.push({ text: '아직 정리한 적 없음', dim: true })
  }
  if (b.due.length > 0) lines.push({ text: `밀린 일: ${b.due.join(', ')}` })
  // 세션 없이 도는 일은 여기 말고는 보이는 곳이 없다: 무엇이 어떤 일정으로 걸려 있는지 한 줄씩 보여 준다.
  for (const r of b.routines.slice(0, 3)) {
    lines.push({ text: `되풀이: ${r.name} · ${ROUTINE_STATUS[r.status] ?? r.status}${r.schedule ? ` · ${r.schedule}` : ''}` })
  }
  if (b.exam !== '') lines.push({ text: b.exam })
  const k = b.knowledge
  if (k !== undefined) lines.push({ text: `아는 것: 확정 ${k.confirmed}쪽 · 업무 절차 ${k.process}개 · 교훈 ${k.lessons}건` })
  for (const r of b.recent.slice(0, 3)) lines.push({ text: `${r.ts.slice(5, 10) || r.ts} ${r.text}`, dim: true })
  return lines
}

// ---------- 훅 ----------
// 어느 훅도 원래 동작을 바꾸지 않는다: next(e) 를 한 번 부르고 그 결과를 그대로 돌려준다.
// 기록하다 생긴 예외는 삼켜서 세션 쪽으로 번지지 않게 한다.

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    let seen = ''
    // 파일의 수정 시각과 크기가 그대로면 다시 읽지 않고, 내용이 바뀌었을 때만 상태를 써서 다시 그리기를 줄인다.
    const refresh = async (force: boolean): Promise<void> => {
      const now = await $.clock.now()
      let fresh: ViewBrain = { status: 'missing', isRunning: false }
      try {
        const custom = await $.env.get('CHANGELING_HOME')
        const home = (await $.env.get('HOME')) ?? (await $.env.get('USERPROFILE'))
        const path = viewPath(custom, home)
        if (path === undefined) throw new Error('홈 경로 없음')
        const stat = await $.fs.stat(path)
        const sig = `${stat.mtimeMs}:${stat.size}`
        const current = await read($, brainAtom)
        if (!force && sig === seen) {
          // 내용은 그대로라도 "정리 중"은 시간이 지나면 풀리므로 그것만 다시 따진다.
          if (current.brain === undefined || isRunning(current.brain, now) === current.isRunning) return
          fresh = { ...current, isRunning: isRunning(current.brain, now) }
        } else {
          const text = await $.fs.read(path)
          seen = sig
          fresh = parseBrain(text, now)
        }
      } catch {
        // 없음, 읽기 실패, 깨진 JSON 모두 "두뇌가 아직 없다" 한 줄로 보인다.
        // 서명을 지워 두어야, 같은 크기·시각으로 다시 생긴 파일도 다음에 읽는다.
        seen = ''
        fresh = { status: 'missing', isRunning: false }
      }
      const settled = fresh
      if (!same(await read($, brainAtom), settled)) await update($, brainAtom, () => settled)
    }
    const setup = async (withModel: boolean): Promise<void> => {
      const [model, setting, disabled] = await Promise.all([
        withModel ? $.session.model().catch(() => undefined) : Promise.resolve(undefined),
        $.settings.read({ key: 'advisorModel' }).catch(() => undefined),
        $.env.get('CLAUDE_CODE_DISABLE_ADVISOR_TOOL').catch(() => undefined),
      ])
      const advisorModel = advisorFrom(setting, disabled)
      const current = await read($, sessionAtom)
      const changed = { ...current, model: model ?? current.model, advisorModel }
      if (!same(current, changed)) await update($, sessionAtom, s => ({ ...s, model: model ?? s.model, advisorModel }))
    }
    // 뒤에서 끝나는 자동 정리를 반영하는 유일한 반복. 패널이 놓여 있을 때만 돈다.
    const startTimer = (): void => {
      if (tick !== undefined) return
      tick = $.clock.every(TICK_MS, () => {
        quiet(
          $.ui.panes().then(panes => {
            if (panes.some(p => p.id === PANE && p.isPlaced)) return refresh(false)
            stopTimer()
            return undefined
          }),
        )
      })
    }
    ops = { refresh, setup, startTimer }

    try {
      await $.command.register({ name: 'changeling-view', description: '작업 현황 패널을 연다' })
    } catch {}
    try {
      await setup(true)
      await refresh(true)
      // 사람이 닫은 적이 있으면 스스로 다시 열지 않는다. 명령으로 열면 이 기억을 지운다.
      if ((await $.store.get(CLOSED)) !== true) {
        quiet($.ui.open({ id: PANE, title: TITLE }).then(opened => opened.isPlaced && startTimer()))
      }
    } catch {}
    return next(e)
  })

  on('command.run', { command: 'changeling-view' }, async $ => {
    let isPlaced = false
    try {
      await $.store.delete(CLOSED)
      isPlaced = (await $.ui.open({ id: PANE, title: TITLE })).isPlaced
      if (isPlaced) ops?.startTimer()
      await ops?.refresh(true)
    } catch {}
    return { text: isPlaced ? '작업 현황 패널을 열었다.' : '작업 현황 패널을 열었지만 이 화면은 패널을 그리지 않는다.' }
  })

  on('ui.close', async ($, e, next) => {
    try {
      if (e.id === PANE) {
        stopTimer()
        if (e.origin.kind === 'person') await $.store.set(CLOSED, true)
      }
    } catch {}
    return next(e)
  })

  on('session.state', async ($, e, next) => {
    try {
      quiet(update($, sessionAtom, s => ({ ...s, status: e.status, waitingFor: e.waitingFor })))
    } catch {}
    return next(e)
  })

  // 주 모델·추론 강도·토큰·조언 호출은 요청마다 이 이벤트에만 실린다. 응답은 손대지 않고 그대로 넘긴다.
  on('turn.step', async function* ($, e, next) {
    try {
      if (e.agentId === undefined) {
        const effort = e.effort === undefined ? undefined : String(e.effort)
        quiet(
          read($, sessionAtom).then(s =>
            s.model === e.model && s.effort === effort ? undefined : update($, sessionAtom, v => ({ ...v, model: e.model, effort })),
          ),
        )
      }
    } catch {}
    const result = yield* next(e)
    try {
      const u = result.usage
      const advice = (result.serverToolUses ?? []).filter(t => t.name === 'advisor').length
      if (u !== null || advice > 0) {
        const added = u === null ? 0 : u.input_tokens + u.cache_read_input_tokens + u.cache_creation_input_tokens
        quiet(
          update($, sessionAtom, s => ({
            ...s,
            tokensIn: s.tokensIn + added,
            tokensOut: s.tokensOut + (u?.output_tokens ?? 0),
            advisorCalls: s.advisorCalls + advice,
          })),
        )
      }
    } catch {}
    return result
  })

  on('turn.complete', async ($, e, next) => {
    try {
      if (e.agentId === undefined) {
        // 턴이 끝날 때 두뇌와 조언 설정(/advisor 로 바뀔 수 있다)을 다시 읽는다.
        quiet(ops?.refresh(false))
        quiet(ops?.setup(false))
      } else {
        // agent.report 가 오지 않는 실행(워크플로, 팀원)도 끝난 것으로 보이게 하는 예비 경로.
        const id = e.agentId
        const status = e.reason === 'aborted' ? 'stopped' : e.reason === 'error' ? 'failed' : 'done'
        quiet($.clock.now().then(now => update($, agentsAtom, list => markEnded(list, id, status, now))))
      }
    } catch {}
    return next(e)
  })

  on('agent.spawn', async ($, e, next) => {
    const result = await next(e)
    try {
      if (result.deny === undefined && result.agentId !== undefined) {
        const id = result.agentId
        const type = e.fork ? 'fork' : e.subagentType
        const model = result.model
        // 이어서 다시 도는 에이전트(e.resume)는 새로 세지 않고 같은 줄을 다시 "실행 중"으로 돌린다.
        quiet(
          $.clock.now().then(now => {
            const row: ViewAgent = { id, type, model, startedAt: now, status: 'running' }
            return update($, agentsAtom, list =>
              list.some(a => a.id === id)
                ? list.map(a => (a.id === id ? { ...row, type: a.type } : a))
                : [...list, row].slice(-50),
            )
          }),
        )
      }
    } catch {}
    return result
  })

  on('agent.report', async ($, e, next) => {
    const result = await next(e)
    try {
      const id = e.agentId
      const status = e.status === 'completed' ? 'done' : e.status === 'failed' ? 'failed' : 'stopped'
      quiet($.clock.now().then(now => update($, agentsAtom, list => markEnded(list, id, status, now))))
    } catch {}
    return result
  })

  on('tool.call', async ($, e, next) => {
    const id = e.tool_use_id
    const tool = String(e.tool)
    // 기록을 기다리지 않고 도구를 바로 돌린다. 끝 표시는 시작 기록이 들어간 뒤에 붙인다.
    let started: Promise<unknown> = Promise.resolve()
    try {
      const { text, isFree } = summaryOf(tool, e as unknown as Record<string, unknown>)
      const masked = isFree && text !== '' ? $.session.redact(text.slice(0, 2000)).catch(() => text) : Promise.resolve(text)
      started = masked
        .then(t => update($, toolsAtom, list => [...list, { id, tool, summary: clip(t), isDone: false }].slice(-200)))
        .catch(() => {})
    } catch {}
    try {
      return await next(e)
    } finally {
      quiet(started.then(() => update($, toolsAtom, list => list.map(t => (t.id === id ? { ...t, isDone: true } : t)))))
    }
  })

  on('session.end', async ($, e, next) => {
    try {
      // /clear 뒤에는 session.start 가 다시 오지 않으니 여기서 이 세션의 기록을 비운다.
      if (e.reason === 'clear') {
        await Promise.all([
          update($, sessionAtom, s => ({ ...s, tokensIn: 0, tokensOut: 0, advisorCalls: 0 })),
          update($, agentsAtom, () => []),
          update($, toolsAtom, () => []),
        ])
      }
    } catch {}
    return next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    // 좁은 화면에서 미뤄졌던 패널이 나중에 놓이면 여기서 처음 그려지므로, 그때 타이머를 건다.
    try {
      ops?.startTimer()
    } catch {}
    const [session, agents, tools, brain, now] = await Promise.all([
      read($, sessionAtom),
      read($, agentsAtom),
      read($, toolsAtom),
      read($, brainAtom),
      $.clock.now().catch(() => 0),
    ])
    // 패널이 하나뿐이면 엔진이 제목 탭을 그리지 않아, 제목을 본문 첫 줄에도 둔다.
    const lines: Line[] = [
      { text: TITLE, head: true },
      ...sessionLines(session),
      ...agentLines(agents, now),
      ...advisorLines(session),
      ...toolLines(tools),
      ...brainLines(brain),
    ]
    return (
      <Box flexDirection="column">
        {lines.map(line => (
          <Text dimColor={line.dim === true} weight={line.head === true ? 'bold' : undefined} wrap="truncate-end">
            {line.text}
          </Text>
        ))}
      </Box>
    )
  })
}
