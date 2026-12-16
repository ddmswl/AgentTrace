# 요구사항 추적 표

기준일: 2026-12-16. 파일 경로는 이 저장소 기준이다. 자동 테스트 통과는 IDE·사용자 평가를 대체하지 않는다.

| ID | 요구사항 | 구현 | 확인한 방법 | 상태·한계 |
| --- | --- | --- | --- | --- |
| R01 | 목표·제약·요구사항과 사람 확인 | cli.py, agenttrace/store.py, service.py | full_flow, goal_edit, empty_goal 테스트 | 자동 검증 완료 |
| R02 | 선택·이유·대안, 초안/확인 구분 | service.py decision/confirm-decision, ui.js | decision_draft 테스트 | 자동 검증 완료 |
| R03 | 지정한 저장소에 고정 | repository.py, CLI --repo | 다른 cwd에서 CLI 실행, 서브폴더 거절 | 자동 검증 완료 |
| R04 | 변경 파일·diff·새 파일·시각 | repository.py snapshot, service.py capture | untracked_file, redaction 테스트와 실제 시연 | 자동 검증 완료, 크기 제한 있음 |
| R05 | 테스트 실행·결과·대상 파일 상태 | service.py verify | 성공/실패/시간 초과/실행 오류/테스트 중 변경 | 자동 검증 완료 |
| R06 | 기존 커밋 연결·역조회 | repository.py resolve/fingerprint, service.py link/listing | full_flow 역조회, invalid commit, 실제 Git 시연 | 자동 검증 완료 |
| R07 | 사람 승인·수정 요청, 오래된 승인 구분 | service.py review/review_key | 코드·목표·이유 변경 후 상태 확인 | 엔진 검증 완료, 실제 사람 검토는 별도 |
| R08 | Why·이유·변경·검증·검토·커밋 누락 | service.py status, ui.js | 미검증 시연, 실패/변경 후 상태 | 자동 검증 완료 |
| R09 | IDE 목록·상세·검색·확인·실행 | extension.js, ui.js, package.json | Node 렌더링/문법 확인, IDE suite 제공 | 실제 개발 호스트의 목록·상세 패널·실패/성공 이력 표시 확인. 버튼 전체 흐름은 미확인 |
| R10 | Agent의 실제 기록 연동 | cli.py, AGENTS.md | demo.py가 CLI를 실제 호출해 Git/테스트 연결 | 실제 개발 대화에서 R-DEMO-100 카드·변경·실패/성공 테스트 기록. 전체 세션 자동 수집 없음 |
| R11 | 민감정보 필터·삭제 | redaction.py, store.py, service.py | 목표/이유/diff/출력/내보내기 검사, 이벤트/카드 삭제 | 기본 패턴 범위 검증, 완전한 비밀 탐지는 아님 |
| R12 | 로컬 원자 저장·오류·내보내기 | store.py, service.py export | 동시 쓰기 8건·손상 JSON/이벤트·기존 파일 덮어쓰기 거절 | 자동 검증 완료. import 기능은 계획하지 않음 |
| R13 | 사용자 2~3명 시연·피드백 | docs/EVALUATION.md | 실제 응답 없음 | 미수행. 시연 스크립트를 사람 피드백으로 계산하지 않음 |
| R14 | 이미지 포함 README, 설치·실행 | README.md, docs/images/demo-result.svg | 실제 출력에서 이미지 생성, 별도 복사본에서 테스트·시연 재현 완료 | CLI 절차 재현 완료, IDE 단계는 대기 |
| R15 | 실제 사용하는 Agent/Harness 설정 | AGENTS.md, .vscode/launch.json, tasks.json | 기록·검증 명령, 시연 준비 반복 실행 | 운영지침 사용. 별도 Hook/MCP/Skill 미사용 |
| R16 | 3쪽 이내 제출 PDF | 추적 표·기여·검증 문서가 입력 자료 | 3쪽 PDF 생성·렌더 확인, 공개 레포 주소 반영 | PDF·공개 게시 완료. 인증 없는 clone 재현 통과 |

## 원계획의 변경·미구현 요구

| 원계획 | 현재 처리 | 이유 |
| --- | --- | --- |
| 전체 에이전트 세션 자동 수집 | 명시적 CLI 기록으로 변경 | 필요한 결정만 수집하며 에이전트별 비공개 로그 의존을 줄임 |
| 상시 로컬 기록 서비스 | CLI 프로세스 방식으로 변경 | 외부 패키지/서버 없이 실행·재현 가능 |
| .agenttrace/ 저장 초안 | Git 메타데이터 agenttrace-v2/로 변경 | 기록 자체가 변경 지문과 일반 커밋에 섞이지 않음 |
| 관계 그래프 화면 | ID·요구사항·커밋 검색과 타임라인으로 변경 | 추적 흐름을 우선 검증. 그래프 시각화 미구현 |
| 기존 Python MVP 재사용 | 개념을 유지하고 엔진 재구현 | 원본 ZIP 전송 실패. 로컬 Node 버전은 보존·실행 확인 |
| IDE 패널 | 목록·상세 패널 실제 표시 확인, 전체 버튼 검증 대기 | 이전 자동 실행 차단 이후 사용자 수동 실행과 Agent UI 점검 수행 |
| 사용자 피드백 | 미수행 유지 | 실제 참여자의 응답이 필요 |

원래 파일별 모듈 분리 초안 중 decisions/review/status/verification은 service.py로 묶었다. 작은 엔진의 상태 규칙을 한곳에서 검사하기 위한 구현 선택이다.

## 게시 준비 갱신

개인 임시 경로를 제거하고 preLaunchTask로 tools/prepare_demo.py를 실행한다. 최초 실행에서 현재 clone 경로에 시연을 만들고 이후 실행은 기존 작업을 보존한다. https://github.com/ddmswl/AgentTrace 를 Public으로 게시하고 인증 없는 clone·테스트·시연 준비 재현을 확인했다.
