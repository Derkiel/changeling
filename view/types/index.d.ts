// changeling-view 가 $.state 에 두는 값의 계약.
// 모양이 바뀌면 register.tsx 의 shape 태그를 올려서, 예전 코드가 남긴 값을 버리게 한다.

/** 이 세션의 주 모델과 사용량. */
export type ViewSession = {
  /** 주 모델 id (turn.step 이 실제로 보낸 것, 아직 없으면 $.session.model()). */
  model?: string
  /** 주 모델 요청의 추론 강도. turn.step 이 한 번이라도 돌아야 안다. */
  effort?: string
  status: 'busy' | 'waiting' | 'idle'
  waitingFor?: string
  /** turn.step 응답 usage 합계: 입력은 캐시 읽기·쓰기를 더한 값. 서브에이전트 요청 포함. */
  tokensIn: number
  tokensOut: number
  /** turn.step 결과의 serverToolUses 중 name 이 advisor 인 것의 수. */
  advisorCalls: number
  /** 설정 advisorModel 값. 없거나 끈 상태면 undefined. */
  advisorModel?: string
}

export type ViewAgent = {
  id: string
  type: string
  model: string
  startedAt: number
  endedAt?: number
  status: 'running' | 'done' | 'failed' | 'stopped'
}

export type ViewTool = {
  id: string
  tool: string
  summary: string
  isDone: boolean
}

/** view.json 에서 패널이 쓰는 부분만 골라 정리한 것. */
export type Brain = {
  ts: string
  tasks: string[]
  pending: { working: number; unverified: number; conflicts: number; candidates: number; drifted: number }
  knowledge?: { confirmed: number; process: number; lessons: number }
  due: string[]
  maintain?: {
    mode: string
    runningUntil?: string
    last?: string
    ok?: boolean
    note: string
    fails: number
    model: string
    seconds?: number
  }
  recent: { ts: string; text: string }[]
  /** 세션 없이 예약 실행이 돌리는 일. status 는 trial | active | paused. */
  routines: { name: string; status: string; schedule: string }[]
  /** 마지막 시험 결과 한 줄. 본 적이 없으면 빈 문자열. */
  exam: string
}

export type ViewBrain = {
  status: 'unread' | 'missing' | 'ok'
  brain?: Brain
  /** 읽은 시각에 running_until 이 아직 미래였는지. 시간이 지나면 타이머가 다시 따진다. */
  isRunning: boolean
}

declare module 'claude-code' {
  interface PluginState {
    'changeling-view': {
      session: Shaped<ViewSession>
      agents: Shaped<ViewAgent[]>
      tools: Shaped<ViewTool[]>
      brain: Shaped<ViewBrain>
    }
  }
}
