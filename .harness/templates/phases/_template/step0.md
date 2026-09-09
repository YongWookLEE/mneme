# Step 0: example-step

## 목표

{STEP_GOAL_AND_REASON}

## 읽어야 할 파일

`AGENTS.md` 또는 `CLAUDE.md`는 CLI가 자동 탐색한다. 전체 프로젝트 문서를 다시 열지 말고, 이 작업과 직접 관련된 아래 코드·테스트와 문서 섹션만 읽어라:

- `{RELEVANT_CODE_OR_TEST_PATH}`
- `docs/{RELEVANT_DOC_PATH}.md`의 `{MARKDOWN_HEADING}`

변경 유형별 필수 참조:

| 변경 종류 | 반드시 선택할 참조 |
|---|---|
| 아키텍처·디렉터리 경계 | `ARCHITECTURE` 관련 섹션 |
| 라이브러리·런타임·기술 선택 | 관련 ADR |
| 공개 API·데이터 스키마 | `PRD`, `ARCHITECTURE`, 관련 ADR |
| 인증·보안 | `SECURITY`, 관련 ADR |
| 배포·외부 비용·운영 | `OPERATIONS`, 관련 ADR |
| 사용자 경험·레이아웃 | `UI Guide` 관련 섹션 |

관련 문서가 없으면 문서 생성을 자동으로 확대하지 마라. 현재 승인 범위에 필요한 결정인지 먼저 확인하고, 승인 범위를 바꾸는 결정이면 아래 재승인 경계를 따른다.

## 이전 Step에서 소비하는 인터페이스

- `{INPUT_SYMBOL_OR_ARTIFACT}`: {INPUT_CONTRACT}

## 다음 Step에 제공할 인터페이스

- `{OUTPUT_SYMBOL_OR_ARTIFACT}`: {OUTPUT_CONTRACT}

## 불변 조건

- {INVARIANT}. 출처: `docs/{SOURCE_DOC_PATH}.md`의 `{SOURCE_HEADING}`

## 재승인 경계

- 현재 승인 범위: {APPROVED_SCOPE}
- 범위 밖 작업: {OUT_OF_SCOPE_WORK}
- 승인 범위를 바꾸는 제품 기능, 아키텍처, 공개 API, 인증·보안, 외부 비용, 배포 또는 운영 데이터 결정이 필요하면 구현을 중단하고 메인 조정자에게 보고한다. 메인이 `.harness/state.json`을 `planning`으로 되돌린다.

## 작업

{THIS_STEP_WORK_SCOPE}

이 step에서 수정할 파일:

- `{FILE_PATH_1}`: {CHANGE_SUMMARY_1}
- `{FILE_PATH_2}`: {CHANGE_SUMMARY_2}

## Acceptance Criteria

```bash
{LINT_COMMAND}
{TEST_COMMAND}
```

## 검증 절차

1. 위 Acceptance Criteria 커맨드를 실행한다.
2. 아키텍처 체크리스트를 확인한다:
   - 위에서 선택한 Architecture 섹션의 디렉터리 구조를 따르는가?
   - 위에서 선택한 ADR의 기술 선택을 벗어나지 않았는가?
   - `AGENTS.md` 또는 `CLAUDE.md`의 CRITICAL 규칙을 위반하지 않았는가?
3. 아래 실행 근거를 기록하고 결과를 메인에 반환한다. 상태 JSON·HANDOFF·커밋은 메인 조정자가 관리한다.

## 실행 근거

- 검증 명령·종료 코드 또는 산출물 검사 결과: {VERIFICATION_EVIDENCE}
- 검증한 revision 또는 변경 범위: {VERIFIED_SCOPE}
- 독립 리뷰 결과·미해결 항목: {REVIEW_EVIDENCE}
- 실제 동작 변경에 맞춰 갱신한 문서: {UPDATED_DOCS}

마지막 변경 뒤의 근거만 유효하다. 필수 리뷰 미완료를 통과로 기록하지 않는다. 상태·시각은 메인 조정자 한 곳에서 관리한다.

## 금지사항

- {FORBIDDEN_ACTION}. 이유: {REASON}
- 이 step 범위 밖의 기능을 추가하지 마라.
- 기존 테스트를 깨뜨리지 마라.
