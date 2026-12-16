# 검증 기록

실행일: 2026-12-16 (Asia/Seoul).

| 구분 | 실제 수행 | 결과 |
| --- | --- | --- |
| 기존 Node.js 버전 | node legacy/demo/run.js | 임시 Git 저장소의 두 카드 시연 통과 |
| Python 핵심 | python3 -m unittest discover -s tests -v | 19개 통과 |
| HTML 렌더링 | node --test tests/ui.test.js | 2개 통과 |
| JavaScript 문법 | node --check extension.js / ui.js | 통과 |
| 실제 Git·CLI 시연 | python3 demo.py | 실패→수정→성공→연결, 미완료와 재검토 상태 확인 |
| 새 경로 재현 | 소스 폴더를 별도 임시 경로로 복사, README의 테스트·시연·문법 명령 실행 | 별도 설치 없이 모두 통과 |
| 문서·게시 준비 기초 점검 | 상대 링크 검사, 알려진 키 패턴 정적 검색 | 끊어진 문서 링크·해당 키 패턴 없음. 전체 보안 점검을 보증하지 않음 |
| 실제 IDE | 사용자 수동 실행 및 Agent UI 접근성 점검 | 명령·목록·상세 패널·실패/성공 이력 확인. 모든 버튼의 전체 흐름은 미확인 |
| 실제 사용자 평가 | 미수행 | EVALUATION.md에 질문과 기록 표 준비 |
| GitHub 공개·push | ddmswl/AgentTrace Public 생성·push | 원격에서 Public 표시 확인, 인증 없이 clone 성공 |

현재 검증 환경: macOS, Python 3.12.2, Node.js 23.11.0, 설치된 VS Code CLI 1.148.0.
최소 지원 버전 전체·Windows·Linux에서의 실제 실행은 별도로 확인하지 않았다.

## 테스트 범위

- 정상 흐름과 저장 후 재조회·커밋 역조회.
- 목표·결정·코드 변경에 따른 확인·검증·승인 상태 갱신.
- 테스트 실패·시간 초과·명령 실행 오류·실행 중 파일 변경.
- 명시적 대상 저장소, 잘못된 해시와 카드 ID, 빈 목표.
- 새 파일 수집, 필터 적용, 민감 파일 내용 제외, 이벤트·카드 삭제.
- 원자 저장의 동시 이벤트 유실 방지, 손상 JSON/이벤트 오류, 내보내기 덮어쓰기 거절.
- 목표·이벤트의 HTML 삽입 방지와 CSP 출력.

macOS의 /var → /private/var 실제 경로 정규화 때문에 첫 실행에서 테스트 기대값 1건이 실패했다.
엔진은 실제 경로를 올바르게 사용했으며 테스트의 기대값을 resolve()로 수정한 뒤 전체 통과했다.

## IDE 통합 테스트 재현

먼저 python3 demo.py를 실행하고 출력 repo 경로를 사용한다. VS Code CLI가 PATH에 있으면 다음 예시를 실행할 수 있다.

```sh
code --new-window --wait \
  --user-data-dir /tmp/agenttrace-ide-test-user \
  --extensions-dir /tmp/agenttrace-ide-test-extensions \
  --extensionDevelopmentPath="$(pwd)" \
  --extensionTestsPath="$(pwd)/tests/ide-suite.js" \
  "/demo.py가 출력한/repo/경로"
```

처음 열 때 직접 생성한 시연 작업 공간을 신뢰해야 한다. 테스트는 확장 활성화, 두 webview 표시, 코드 변경 후 재검토, 복원 후 상태를 확인한다. 자동 IDE suite의 통과는 아직 확인하지 않았다. 수동 UI 확인과 구분한다.

## 남은 확인

- 실제 VS Code 버튼 조작, 키보드 접근과 화면 크기별 사용성.
- 테스트의 출력·환경 변화, ignored 파일과 외부 의존성 변화는 지문 범위 밖임.
- 임의 비밀 문자열 누락·필터 과잉 치환 가능성.
- 강제 종료 후 잠금 복구, 대규모·지속적인 동시 파일 수정, 서브모듈/LFS 등은 제한 범위.
- GitHub clone 후 IDE 전체 실행 및 실제 사용자 피드백. 새 경로 복사본의 CLI 재현은 확인했다.

## 2026-12-16 게시 준비 재검증

Python 19개와 Node 2개 테스트를 재실행해 통과했다. 개인 임시 경로를 제거한 launch/tasks 설정을 추가했다. prepare_demo.py는 최초 생성 후 재실행 시 수정 파일과 카드 기록을 보존한다. 별도 경로의 소스 복사본에서 테스트·CLI 시연·준비 반복 실행을 확인했다. 이후 원격 공개 게시와 인증 없는 clone 재현도 확인했다.

기존 자동 IDE 실행은 OS -10826 오류로 막혔지만, 이후 사용자 수동 실행과 Agent의 접근성 UI 점검으로 실제 상세 화면을 확인했다. OS 화면 캡처 도구는 SCStreamError -3811로 실패하여 가짜 IDE 스크린샷을 만들지 않았다.

## 공개 게시와 원격 clone 재현

- 저장소: https://github.com/ddmswl/AgentTrace (Public)
- 소스 기준 커밋: 97980824c1733a73abf8de7bc5d7f9c31c28a516
- credential.helper를 비우고 대화형 인증을 끈 상태로 별도 경로에 clone 성공.
- clone한 소스에서 Python 19개, Node 2개 테스트와 demo.py 실행 통과.
- tools/prepare_demo.py 최초 실행은 카드 2개를 생성하고 두 번째 실행은 기존 저장소를 보존. 별도 복사본에서는 수정 코드의 해시가 재실행 전후 같은 것도 확인.
- README 상대 링크와 알려진 키 패턴·개인 절대 경로를 점검. 전체 보안 검사를 보증하지 않음.
- 자동 시연의 모의 승인과 독립 사용자 평가, 실제 IDE 전체 버튼 검증을 혼동하지 않음.
