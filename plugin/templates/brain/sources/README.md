# sources

참고한 자료마다 출처 카드를 하나 둔다. 원본(글 전문, 파일, 세션 발췌본)은 `raw/`에 두고 고치지 않는다.

- 파일로 받은 자료: `changeling intake <파일 경로> --desc "<무슨 자료인지>"`. 원본을 `raw/`에 넣고 카드를 만든다. 이미 이 컴퓨터에 있던 자료를 한꺼번에 들일 때는 `--ref`로 자리만 적는다.
- 링크나 붙여 넣은 글: `changeling new source <이름> --desc "<무슨 자료인지>" --set origin=<URL이나 경로> --set trust=external`
- 카드에는 요약, 출처의 주장, 검증 결과, 어디에 반영했는지를 적는다.
- 확인하기 전에는 "출처의 주장"으로만 적는다. 직접 원문이나 실행으로 확인한 것만 "검증"에 적는다.
- 남의 스킬이나 일하는 방법을 들일 때는 카드에 흡수 표를 둔다(`changeling absorb start <카드>`). 절차는 `changeling:absorb` 스킬에 있다.
- 세션 발췌본(`raw/sessions/`)에는 사용자의 대화가 들어 있다. 두뇌를 원격 저장소에 올린다면 이 폴더를 `.gitignore`에 넣을지 먼저 정한다.
- 절차는 `changeling:intake` 스킬에 있다.
