# AgentTrace

**AI와 함께 만든 코드의 목표·결정 이유·변경·테스트·사람 검토·커밋을 작업 카드로 연결하는 로컬 개발 도구입니다.**

## 왜 만들었나요? (Why)

Git diff에는 무엇이 바뀌었는지가 남지만, 왜 그 방법을 골랐고 어떤 테스트를 했는지는 대화와 터미널에 흩어집니다. AgentTrace는 검토와 작업 인계에 필요한 근거를 한곳에서 찾도록 돕습니다. 테스트 이후 코드가 바뀌면 과거 성공을 현재 검증으로 오인하지 않도록 재검토 상태를 표시합니다. 시간 절감 효과는 아직 사용자 실험으로 측정하지 않았습니다.

## 무엇을 만들었나요? (What)

- 목표·제약·요구사항 번호를 가진 작업 카드와 결정 이유·대안 기록
- 명시적인 변경 수집: 파일 목록, diff, 추가 파일 내용과 시각
- 실제 테스트 명령·종료 코드·출력 및 실행 전후 파일 상태 기록
- 사람의 목표/결정 확인, 검토 승인·수정 요청, 기존 Git 커밋 연결
- 누락 항목과 재검토 표시, 요구사항·커밋 검색, JSON 내보내기·삭제
- VS Code 탐색기의 목록과 상세 패널, 동일 기능의 Python CLI

![실제 Git·CLI 시연 결과를 시각화한 이미지. 사람 확인은 시연 스크립트의 모의 동작입니다.](docs/images/demo-result.svg)

위 이미지는 실제 프로그램 실행 결과를 시각화한 **결과 이미지**이며 IDE 스크린샷은 아닙니다. [원본 실행 결과](docs/evidence/demo-result.json)와 [동일 UI 렌더러의 정적 상세 화면 예시](docs/demo-preview.html)를 제공합니다. HTML 예시는 내려받아 브라우저로 열 수 있으며 조작은 비활성화됩니다. IDE 목록·상세 화면은 실제 개발 호스트에서 확인했지만 모든 버튼의 전체 흐름을 검증한 것은 아닙니다.

## 어떻게 동작하나요? (How)

`VS Code extension.js → Python cli.py → agenttrace/ → 대상 Git 저장소`

카드는 대상 저장소의 Git 메타데이터 `agenttrace-v2/`에 저장합니다. 별도 서버·계정·외부 AI API Key 없이 동작합니다. AgentTrace 자체가 LLM을 호출하거나 코드를 자동 작성하지는 않습니다. 개발 Agent가 CLI를 명시적으로 호출해 기록합니다.

| 경로 | 역할 |
| --- | --- |
| agenttrace/store.py | UUID별 JSON 저장, 원자 교체·쓰기 잠금 |
| agenttrace/repository.py | 저장소 고정, Git 변경 수집·파일 내용 지문 |
| agenttrace/service.py | 결정·검증·검토·커밋 연결과 현재 상태 판정 |
| agenttrace/redaction.py | 기본 민감정보 패턴 필터 |
| cli.py | Agent와 사용자의 구조화된 기록 명령 |
| extension.js / ui.js | VS Code 목록·버튼·상세 타임라인 |
| demo.py / tools/prepare_demo.py | 실제 Git 시연 및 IDE 시연 준비 |

## 환경 및 의존성

- Python **3.11 이상**, Git **2.29 이상**, VS Code **Desktop 1.85 이상**
- Node.js **20 이상**: 화면 자동 테스트·결과 이미지 재생성에만 필요
- pip/npm 의존성 설치 불필요. `vscode.dev` 브라우저판은 지원하지 않습니다.
- 확인 환경: macOS, Python 3.12.2, Node 23.11.0. Windows/Linux와 모든 최소 버전 조합의 실제 실행은 미확인입니다.

## 처음 실행하기

1. 공개 저장소를 clone합니다.

```sh
git clone https://github.com/ddmswl/AgentTrace.git
cd AgentTrace
```

2. `package.json`, `cli.py`, `AGENTS.md`가 보이는 최상위 폴더에서 진행합니다.
3. 환경을 확인합니다.

```sh
python3 --version
git --version
```

4. VS Code에서 **File → Open Folder**로 이 최상위 폴더를 열고 직접 검토한 소스를 신뢰합니다.
5. **실행 및 디버그**(`⌘+Shift+D` / `Ctrl+Shift+D`)에서 **AgentTrace 시연**을 선택하고 초록색 실행 버튼을 누릅니다.
6. 준비 작업이 `demo-output/title-project`에 시연 Git 저장소와 카드 두 개를 만들고, **Extension Development Host / 확장 개발 호스트** 새 창에 해당 폴더를 엽니다. 처음 준비하는 데 몇 초 걸릴 수 있습니다. 기존 시연 폴더가 있으면 수정 내용과 기록을 유지합니다.
7. **새 창에서** 작업 공간을 신뢰하고, 왼쪽 탐색기 아래 **AgentTrace 작업 카드**의 화살표를 펼칩니다. 완료 카드와 미완료 카드의 **제목**을 클릭하면 상세 화면이 열립니다.

`__pycache__/*.pyc`는 자동 생성되는 이진 캐시 파일입니다. 작업 카드나 소스 파일이 아닙니다. 코드는 `.py` 파일을, 기록은 탐색기 아래의 **AgentTrace 작업 카드**에서 엽니다.

시연의 사람 확인·승인은 스크립트가 모의 수행합니다. 실제 사용자의 평가나 승인 실적으로 계산하지 않습니다. 새 시연을 원하면 기존 폴더를 보관한 뒤 아래 CLI 시연을 실행하세요. 기존 작업 폴더를 자동 초기화하지 않습니다.

### 문제가 생기면

| 증상 | 확인·해결 |
| --- | --- |
| AgentTrace 명령이 검색되지 않음 | 명령 팔레트를 **원래 창이 아닌 확장 개발 호스트 새 창**에서 여세요. Window 메뉴로 구분합니다. |
| 폴더를 다시 열고 확장 연결이 사라짐 | 원래 창에서 기존 디버그 실행을 중지하고 **AgentTrace 시연**을 다시 실행하세요. 새 창은 필요한 폴더를 자동으로 엽니다. |
| 목록 항목이 접혀 있음 | 탐색기 맨 아래 **AgentTrace 작업 카드** 옆 화살표를 펼칩니다. |
| 제한 모드 | 직접 검토한 시연 작업 공간을 신뢰해야 Python/Git 실행이 허용됩니다. |
| Python 실행 실패 | 설정 `agenttrace.pythonPath`에 Python 3.11+ 실행 파일을 지정하세요. 준비 작업의 Python은 `.vscode/tasks.json`의 `command`에서 변경합니다. |
| 카드가 없거나 필터가 적용됨 | `AgentTrace: 검색`에서 검색어를 비우고 `누락 필터` 상태를 확인한 뒤 `새로고침`합니다. |
| url.parse() DeprecationWarning | 경고 자체는 실행 중단을 뜻하지 않습니다. 별도 활성화 오류가 있는지 디버그 콘솔을 확인합니다. |

Windows에서 실행 파일 이름이 `python`이면 `tasks.json`의 `command`도 `python`으로 바꾸고 VS Code의 `agenttrace.pythonPath`를 동일하게 지정하세요.

## CLI 시연 및 검증

최상위 폴더에서 실행합니다. CLI 시연은 별도 임시 Git 저장소를 만들며 출력의 `repo`가 실제 위치입니다.

```sh
python3 demo.py demo-output
python3 -m unittest discover -s tests -v
node --test tests/ui.test.js
node --check extension.js
node --check ui.js
```

성공 기준: `failed_test.result`는 `failed`, `passed_test.result`는 `passed`, `complete_status.complete`는 `true`, 미완료 카드는 `false`, 코드 변경 뒤 상태는 `재검토`입니다. 실제 결과 이미지 재생성은 `node tools/render_demo.js demo-output`입니다. 마지막 명령은 `docs/images/`, `docs/evidence/`, HTML 예시를 갱신합니다.

## 내 작업에 적용하기

시연 폴더 대신 **첫 커밋이 있는 Git 저장소 최상위 폴더 한 개**를 개발 호스트에서 엽니다. 실제 저장소를 열 때는 `.vscode/launch.json`의 두 번째 `args`를 원하는 저장소 경로로 바꾸고 `preLaunchTask`를 제거하면 됩니다. 공개할 설정에 개인 절대 경로를 남기지 마세요.

1. 카드 영역 `+`로 목표·제약·요구사항을 작성하고 목표를 직접 확인합니다.
2. 결정 초안에 선택·이유·대안을 작성하고 검토 후 결정 확인을 누릅니다.
3. 코드를 수정한 뒤 **변경 수집**을 누릅니다.
4. **테스트 실행**에 JSON 인자 배열을 넣고 대상 경로와 명령을 확인합니다. 시연 프로젝트 예: `["python3", "-m", "unittest", "discover", "-v"]`.
5. 실패하면 수정 → 재수집 → 재검증합니다. 결과를 읽고 검토 승인 또는 수정 요청을 기록합니다.
6. Git 커밋은 직접 만든 후 **기존 커밋 연결**에 `HEAD`나 해시를 입력합니다. 제품은 커밋·push를 자동으로 수행하지 않습니다.

## Agent / Harness 설정

실제 사용하는 운영지침은 [AGENTS.md](AGENTS.md)입니다. [.vscode/launch.json](.vscode/launch.json)과 [tasks.json](.vscode/tasks.json)은 개발 호스트와 시연 준비 설정입니다. 별도 Hook·MCP 서버·사용자 정의 Skill은 이 제품에 구현하지 않았습니다.

사람은 목적·범위·설계 방향과 최종 검토를 맡습니다. 개발 Agent는 허용 범위에서 코드·테스트·문서를 작성하고 CLI로 근거를 기록합니다. Agent가 자신의 초안을 사람 확인으로 확정하거나 실제 사용자 평가를 만들어내지 않습니다.

```sh
TOOL="/AgentTrace의/절대경로"
REPO="/대상/Git저장소의/절대경로"
python3 "$TOOL/cli.py" --repo "$REPO" new --goal "목표" --requirement R01
# 출력의 id를 CARD에 지정합니다.
CARD="출력된-카드-ID"
python3 "$TOOL/cli.py" --repo "$REPO" decision "$CARD" --choice "방법" --reason "근거" --alternatives "대안"
python3 "$TOOL/cli.py" --repo "$REPO" capture "$CARD"
python3 "$TOOL/cli.py" --repo "$REPO" verify "$CARD" -- python3 -m unittest discover -v
python3 "$TOOL/cli.py" --repo "$REPO" show "$CARD"
```

`confirm-why`, `confirm-decision`, `review --approved`는 사람이 직접 검토한 후 수행합니다. 테스트는 셸 문자열이 아닌 인자 배열로 실행하며 파이프·리디렉션을 해석하지 않습니다. 전체 대화·비공개 내부 추론은 수집하지 않습니다.

## 검증 범위와 제한

Python 19개·Node 화면 테스트 2개 통과. 실제 사용자 조작으로 개발 호스트 실행·명령·목록을 확인했고, Agent의 UI 점검으로 실제 상세 패널과 실패/성공 이력을 확인했습니다. 독립 사용자 2~3명 평가와 실제 버튼 전체 흐름은 미완료입니다. 자동 시연의 모의 승인은 사용자 평가가 아닙니다.

- 상태 비교는 저장소 전체의 무시되지 않은 파일 내용·모드 기준입니다. 다른 작업의 변경도 이전 카드의 재검토를 유발할 수 있습니다.
- 외부 서비스·테스트 환경·무시 파일 변화는 지문 범위 밖입니다. 완료 표시는 정확성 보증이 아닙니다.
- 기본 패턴 필터는 임의 비밀·개인정보를 모두 탐지하지 못합니다. API Key를 소스에 직접 넣지 마세요.
- 최대 3,000개 파일·32 MiB, diff 200,000자, 새 텍스트 파일별 100 KB, 테스트 출력 마지막 16 KB. 테스트 기본 120초, 최대 600초입니다.
- 카드 경로 고정 때문에 저장소 이동·기존 기록 자동 이전은 지원하지 않습니다. 시연 폴더를 다른 위치로 복사해 재사용하지 말고 그 위치에서 새로 생성하세요.
- 사람 확인은 로컬 조작 기록이며 신원 인증·서명이 아닙니다.
- 내보내기는 기존 파일 덮어쓰기를 거절합니다. 강제 종료 후 `.write-lock`이 남으면 실행 중인 기록 프로세스가 없는지 확인한 뒤 빈 잠금 폴더만 직접 제거하세요.

[요구사항 추적표](docs/TRACEABILITY.md) · [검증 기록](docs/VALIDATION.md) · [사람과 Agent의 기여](docs/CONTRIBUTIONS.md) · [사용자 평가](docs/EVALUATION.md)

원계획의 전체 세션 자동 수집은 명시적 CLI로, 상시 기록 서비스는 프로세스 방식으로 변경했습니다. 관계 그래프는 미구현이며 검색과 타임라인을 제공합니다. 기존 로컬 Node 버전은 `legacy/`에 보존했습니다. 과거 Python MVP ZIP은 전송 오류로 직접 확인하지 못했으므로 동일 구현이라고 주장하지 않습니다.

공개 저장소: https://github.com/ddmswl/AgentTrace
2026-12-16 인증 없이 새로 clone한 소스에서 Python 19개·Node 2개 테스트, CLI 시연, IDE 시연 준비 최초/반복 실행을 확인했습니다. 원격 재현 증거는 검증 기록에 정리했습니다.
