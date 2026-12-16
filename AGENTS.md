# AgentTrace 개발·기록 지침

## 역할과 권한

사람은 목적·범위·설계 선택과 최종 검토를 맡는다. Agent는 승인된 범위의 코드·문서 작성과 로컬 검증을 맡는다.
GitHub 공개·게시는 사용자의 명시적인 요청 범위에서 수행한다. 원격 게시의 목적·대상이 승인되지 않은 경우 먼저 확인한다. 비밀정보·실제 대화 전체·비공개 내부 추론을 기록하지 않는다.
이 파일은 개발 Agent가 실제 따르는 운영지침이다. 자동 Hook, MCP 서버, 별도 Skill은 현재 사용하지 않는다.

## 작업 방법

- 원래 목적은 목표 → 결정 → 변경 → 검증 → 사람 확인 → 커밋의 추적이다.
- Python 표준 라이브러리와 VS Code 기본 API를 우선한다. 외부 AI API는 기본 동작에 필요하지 않다.
- 테스트 프로세스는 인자 배열과 명시적인 저장소 경로로 실행하고 셸 문자열로 조합하지 않는다.
- 결정 이유는 간결한 설명·대안·근거를 기록한다. Agent의 초안은 사람이 확인하기 전까지 확정하지 않는다.
- 사람 확인·승인을 Agent가 대신 누르지 않는다. 자동 시연의 모의 승인은 반드시 시연으로 표시한다.
- 확인하지 못한 IDE 동작·사용자 평가·GitHub 게시를 완료라고 적지 않는다.

## 실제 기록 명령

AgentTrace 폴더의 절대 경로를 TOOL, 대상 Git 최상위 폴더를 REPO로 지정한다.
대상 저장소에는 첫 커밋이 있어야 한다. 각 명령은 JSON을 출력하며 실패 시 0이 아닌 종료 코드를 반환한다.

```sh
python3 "$TOOL/cli.py" --repo "$REPO" new --goal "목표" --requirement R01
# 위 출력의 id를 CARD로 지정한다. 목표 확인은 사람이 수행한다.
python3 "$TOOL/cli.py" --repo "$REPO" decision "$CARD" --choice "방법" --reason "선택 근거" --alternatives "대안과 제외 이유"
python3 "$TOOL/cli.py" --repo "$REPO" capture "$CARD"
python3 "$TOOL/cli.py" --repo "$REPO" verify "$CARD" -- python3 -m unittest discover -s tests
python3 "$TOOL/cli.py" --repo "$REPO" show "$CARD"
# 사람이 검토·커밋한 뒤 연결한다. 이 명령은 커밋을 만들지 않는다.
python3 "$TOOL/cli.py" --repo "$REPO" link "$CARD" --revision HEAD
```

## 검증 명령

AgentTrace 폴더에서 다음을 실행한다.

```sh
python3 -m unittest discover -s tests -v
node --test tests/ui.test.js
node --check extension.js
python3 demo.py
```

실제 사용자 테스트 전에는 docs/EVALUATION.md의 미수행 항목을 유지한다.

## 재현 가능한 IDE 실행

.vscode/launch.json은 tasks.json의 준비 작업을 실행해 clone 위치의 demo-output/title-project를 연다. tools/prepare_demo.py는 최초에만 시연을 만들고 기존 폴더를 초기화하지 않는다. README와 실행 설정에 개발자 개인 경로를 넣지 않는다.
