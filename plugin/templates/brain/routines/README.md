# routines

되풀이되는 일을 세션이 열려 있지 않아도 미리 해 두는 설계를 둔다. 설계 하나가 파일 하나이고, 결과물은 `out/<이름>/<날짜>.md`에 초안으로 쌓인다.

- 도구가 작업 기록과 세션 기록에서 주기적으로 되풀이된 일을 찾고(`changeling routine candidates`), 뒤 정리가 설계를 만든다. 직접 만들 때: `changeling new routine <이름> --desc "<무엇을 미리 해 두나>" --set schedule="weekly fri 08:30"`
- 일정: `daily HH:MM | weekdays HH:MM | weekly <mon~sun> HH:MM | biweekly <YYYY-MM-DD> HH:MM | monthly <1~28> HH:MM | quarterly <1~3> <1~28> HH:MM | every <N>h` (격주는 기준일과 같은 요일로 두 주마다: 기준일은 그 주기의 아무 날이나 된다. 분기는 분기의 몇째 달 며칠). 컴퓨터가 꺼져 있던 시각은 켜진 뒤 한 번 따라잡는다.
- 왜 하는가, 단계의 `왜:`, 결과물, 끝내기 전 점검, 하지 않는 것이 차 있어야 돈다(`changeling lint`가 알린다).
- 결과물은 초안이다. 뒤에서 도는 세션은 밖으로 보내거나 올리지 못하고, 웹이 필요하면 따로 띄운 조사 세션의 답만 받는다.
- 시험 운영(`trial`)으로 시작한다. 결과물이 두 세션에서 쓰이면 `active`가 되고, 알렸는데도 쓰이지 않으면 저절로 멈춘다(`paused`). 현황은 `changeling routine list`.
- 캘린더·메일 같은 커넥터가 필요하거나 실행 기록을 앱에서 보고 싶은 일은 Claude 데스크톱 앱의 로컬 예약 작업으로 옮길 수 있다: `changeling routine export <이름>`이 앱에 넣을 값을 내고, 앱에 만든 뒤 `--mark`를 붙여 한 번 더 돌리면 이 키트의 예약 실행은 그 일을 돌리지 않는다.
