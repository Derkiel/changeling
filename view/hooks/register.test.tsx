import { expect, mock, test } from 'claude-code/testing'
import type { On } from 'claude-code'

// 핵심 도구가 쓰는 view.json 의 예시(사용자와 정한 형식 그대로).
const SAMPLE = {
  v: 1,
  ts: '2026-12-12T23:10:00+09:00',
  brain: '/Users/x/changeling-brain',
  tasks: [{ slug: '2026-12-12-weekly-report', title: '주간 보고 초안', status: 'wip', updated: '2026-12-12' }],
  pending: { working: 3, unverified: 5, conflicts: 1, candidates: 2, drifted: 0 },
  knowledge: { confirmed: 12, process: 4, lessons: 9 },
  queue: 2,
  inbox: 0,
  due: ['정리 대기 세션 2개'],
  maintain: {
    mode: 'auto',
    running_until: null,
    last: '2026-12-12T22:40:00+09:00',
    ok: true,
    note: '결과: 규칙 1개 추가, 주간보고 플레이북에 점검 2개 추가',
    fails: 0,
    model: 'sonnet',
    seconds: 212,
    tokens_in: 180000,
    tokens_out: 5200,
  },
  recent: [{ ts: '2026-12-12', kind: 'maintain', text: '자동 정리 212초 (sonnet): 대기 세션 2개 → 0개.' }],
  routines: [{ name: 'weekly-report-draft', status: 'trial', schedule: 'weekly fri 08:30' }],
  exam: '시험: 마지막 2026-12-12 5/6',
}

const NOW = Date.parse('2026-12-12T23:10:00+09:00')
const SURFACES = ['terminal', 'desktop', 'vscode', 'mobile'] as const
const PANE = {
  plugin: 'changeling-view',
  component: 'Pane',
  requestId: 'changeling-view',
  props: {
    title: '작업 현황',
    isFocused: false,
    bodyColumns: 40,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 },
    view: {},
  },
} as const
const START = { cwd: '/', surface: 'terminal', isInteractive: true } as const
const ENGINE = { plugin: 'engine', tier: 'core' } as const

// 플러그인 아래에 있는 것은 이 테스트의 훅뿐이라, 플러그인이 부르는 것을 여기서 모두 대신 답한다.
function world(on: On, file?: string, stored: Record<string, unknown> = {}) {
  const opened: string[] = []
  mock.env(on, { HOME: '/home/t' })
  mock.store(on, stored)
  const clock = mock.clock(on, { now: NOW })
  on('command.register', () => ({ value: { command: 'changeling-view' } }))
  on('ui.open', (_, e) => (opened.push(e.id), { value: { isPlaced: true } }))
  on('ui.panes', () => ({
    value: [{ id: 'changeling-view', title: '작업 현황', isShown: true, isFocused: false, isPlaced: true }],
  }))
  on('session.model', () => ({ value: 'claude-sonnet-4-6' }))
  on('settings.read', () => ({ value: { advisorModel: 'opus' } }))
  on('session.redact', (_, e) => ({ value: e.text.replace(/sk-ant-\S+/g, '[REDACTED]') }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  if (file !== undefined) {
    on('fs.stat', (_, e) => {
      expect(e.path).toBe('/home/t/.changeling/view.json')
      return { value: { kind: 'file', size: file.length, mtimeMs: 1, isLink: false, version: 1 } }
    })
    on('fs.read', () => ({ value: file }))
  }
  return { clock, opened }
}

test('(a) view.json 이 있으면 두뇌 구획에 작업 제목과 마지막 정리가 보인다', async ($, on) => {
  world(on, JSON.stringify(SAMPLE))
  await $.session.start(START)

  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...PANE, surface })
    const text = async (pattern: RegExp) => (await ui.find({ type: 'Text', text: pattern }))?.text
    expect(await text(/주간 보고/)).toBe('진행 중: 주간 보고 초안')
    expect(await text(/마지막 정리/)).toBe('마지막 정리 22:40 · 성공 · 212초 · sonnet')
    expect(await text(/확인 대기/)).toBe('확인 대기: 미확인 3 · [?] 5 · 충돌 1 · 후보 교훈 2')
    expect(await text(/아는 것/)).toBe('아는 것: 확정 12쪽 · 업무 절차 4개 · 교훈 9건')
    expect(await text(/밀린 일/)).toBe('밀린 일: 정리 대기 세션 2개')
    expect(await text(/되풀이/)).toBe('되풀이: weekly-report-draft · 시험 운영 · weekly fri 08:30')
    expect(await text(/^시험/)).toBe('시험: 마지막 2026-12-12 5/6')
    expect(await text(/^12-12/)).toBe('12-12 자동 정리 212초 (sonnet): 대기 세션 2개 → 0개.')
    expect(await text(/조언/)).toBe('조언: opus · 0회')
    await ui.unmount()
  }
})

test('(b) view.json 이 없으면 "두뇌가 아직 없다" 한 줄이고 나머지는 그대로 그려진다', async ($, on) => {
  world(on)
  await $.session.start(START)

  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Text', text: /두뇌가/ }))?.text).toBe('두뇌가 아직 없다 (/changeling:setup)')
    expect((await ui.find({ type: 'Text', text: /sonnet/ }))?.text).toBe('sonnet 4.6 · 대기')
    expect(await ui.find({ type: 'Text', text: /최근 한 일/ })).toBeDefined()
    await ui.unmount()
  }
})

test('(c) 서브에이전트를 띄우면 목록과 모델 요약에 나타나고, 끝나면 흐리게 바뀐다', async ($, on) => {
  const { clock } = world(on)
  on('agent.spawn', () => ({ model: 'claude-haiku-4-5-20251001', agentId: 'a1' }))
  on('agent.report', (_, e) => ({ text: e.text }))
  await $.session.start(START)

  const spawned = await $.agent.spawn({
    tool_use_id: 't1',
    prompt: '설정 파일을 찾아라',
    description: '설정 찾기',
    subagentType: 'Explore',
    provider: ENGINE,
    parentModel: 'claude-sonnet-4-6',
    background: false,
    fork: false,
  })
  // 원래 결과를 바꾸지 않는다.
  expect(spawned).toEqual({ model: 'claude-haiku-4-5-20251001', agentId: 'a1' })
  await clock.settle()

  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /띄운 수/ }))?.text).toBe('띄운 수: haiku 1')
  expect((await ui.find({ type: 'Text', text: /Explore/ }))?.text).toBe('실행 중 Explore · haiku 4.5 · 0초')

  await clock.advance(12_000)
  const report = await $.agent.report({ agentId: 'a1', subagentType: 'Explore', provider: ENGINE, status: 'completed', text: '찾았다' })
  expect(report).toEqual({ text: '찾았다' })
  await clock.settle()
  expect((await ui.find({ type: 'Text', text: /Explore/ }))?.text).toBe('끝남 Explore · haiku 4.5 · 12초')
  await ui.unmount()
})

test('(d) 도구 호출이 "최근 한 일"에 나타나고, 도는 동안은 실행 중으로 보인다', async ($, on) => {
  const { clock } = world(on)
  let release = () => {}
  on('tool.call', (_, e) =>
    e.tool === 'Read' ? new Promise(done => (release = () => done({ result: {} }))) : { result: {} },
  )
  await $.session.start(START)

  const reading = $.tool.call({ tool: 'Read', file_path: '/a/b/register.tsx' })
  await clock.settle()
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /Read/ }))?.text).toBe('실행 중 Read  register.tsx')
  release()
  await reading
  await clock.settle()
  expect((await ui.find({ type: 'Text', text: /Read/ }))?.text).toBe('Read  register.tsx')

  // 명령은 앞 30자만, 비밀값은 가려서 보인다.
  await $.tool.call({ tool: 'Bash', command: 'curl -H "x-api-key: sk-ant-api03-abcdefghijklmnopqrstuvwxyz" https://x' })
  await clock.settle()
  const bash = (await ui.find({ type: 'Text', text: /Bash/ }))?.text ?? ''
  expect(bash).toBe('Bash  curl -H "x-api-key: [REDACTED]')
  expect(bash.includes('abcdefghijklmnop')).toBe(false)
  await ui.unmount()
})

test('(e) running_until 이 미래면 "정리 중", 지나면 아니다 (60초 타이머가 다시 따진다)', async ($, on) => {
  const running = { ...SAMPLE, maintain: { ...SAMPLE.maintain, running_until: '2026-12-12T23:30:00+09:00' } }
  const { clock } = world(on, JSON.stringify(running))
  await $.session.start(START)

  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: '정리 중 (sonnet)' })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /마지막 정리/ })).toBeUndefined()

  // 파일은 그대로지만 21분이 지나면 제한 시각을 넘긴다: 죽은 프로세스가 남긴 값으로 본다.
  await clock.advance(21 * 60_000)
  expect(await ui.find({ type: 'Text', text: '정리 중 (sonnet)' })).toBeUndefined()
  expect((await ui.find({ type: 'Text', text: /마지막 정리/ }))?.text).toBe('마지막 정리 22:40 · 성공 · 212초 · sonnet')
  await ui.unmount()
})

test('(f) 예전 버전이 다른 모양으로 남긴 상태 값은 버린다', async ($, on) => {
  // 리로드 전 코드가 쓴 값은 리로드 뒤에도 남는다: 태그 없는 옛 모양을 모든 키에 심는다.
  on('state.get', () => ({ value: { value: [{ tool: 'Bash' }], version: 1 } }))

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /대기/ }))?.text).toBe('모델 확인 중 · 대기')
  expect(await ui.find({ type: 'Text', text: '서브에이전트: 아직 없음' })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: '최근 한 일: 아직 없음' })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: '읽는 중' })).toBeDefined()
  await ui.unmount()
})

test('(g) 사람이 닫았던 기억이 있으면 스스로 열지 않고, 명령으로 열면 기억을 지운다', async ($, on) => {
  // 사람의 닫기(ui.close, origin person)는 테스트의 $ 로 띄울 수 없어, 그 훅이 남기는 기억을 심어 둔다.
  const { opened } = world(on, undefined, { closedByPerson: true })
  await $.session.start(START)
  expect(opened.length).toBe(0)

  const ran = await $.command.run({
    command: 'changeling-view',
    args: '',
    origin: { kind: 'composer' },
    presentation: { isFullscreen: true, columns: 170 },
  })
  expect(ran.text).toBe('작업 현황 패널을 열었다.')
  expect(opened.length).toBe(1)

  // 다음 세션은 다시 스스로 연다.
  await $.session.start(START)
  expect(opened.length).toBe(2)
})

test('(h) 턴 요청의 모델·추론 강도·토큰·조언 호출을 모은다', async ($, on) => {
  const { clock } = world(on)
  on('turn.step', async function* (_, e) {
    return {
      turnId: e.turnId,
      index: e.index,
      answer: '',
      toolUses: [],
      serverToolUses: [{ id: 's1', name: 'advisor', input: {}, startedAt: NOW, endedAt: NOW }],
      stopReason: 'end_turn',
      usage: {
        model: 'claude-sonnet-4-6',
        input_tokens: 1200,
        cache_read_input_tokens: 1_000_000,
        cache_creation_input_tokens: 200_000,
        output_tokens: 18_000,
      },
    }
  })
  await $.session.start(START)

  const stream = $.turn.step({ turnId: 't1', index: 0, model: 'claude-sonnet-4-6', effort: 'high', messageCount: 3 })
  // 끝까지 읽어 훅이 돌려준 최종 결과를 받는다: mod 가 응답을 바꾸지 않고 넘기는지 본다.
  let step = await stream.next()
  while (step.done !== true) step = await stream.next()
  expect(step.value.usage?.output_tokens).toBe(18_000)
  expect(step.value.serverToolUses?.[0]?.name).toBe('advisor')
  await clock.settle()

  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /추론/ }))?.text).toBe('sonnet 4.6 · 추론 high · 대기')
  expect((await ui.find({ type: 'Text', text: /입력/ }))?.text).toBe('입력 1.2M · 출력 18k')
  expect((await ui.find({ type: 'Text', text: /조언/ }))?.text).toBe('조언: opus · 1회')
  await ui.unmount()
})
