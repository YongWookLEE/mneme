# 프로젝트: Mneme

> Mneme — 그리스 기억의 뮤즈. 여러 AI 클라이언트가 공유하는 단일 영구 기억층.

이 저장소는 Basic Harness 템플릿을 사용한다. Codex는 이 파일을 프로젝트 헌법으로 우선 읽고, `docs/`와 `phases/`의 지시를 함께 따라야 한다.

## 기술 스택

- Spring Boot 3.x + Spring AI MCP Server + Spring Security OAuth2 + Spring Data JPA + Micrometer + Caffeine
- Kotlin (JDK 21, strict null safety), Kotlin 패키지 루트 `com.mneme`
- PostgreSQL 16 + pgvector + pg_trgm
- 백엔드 테스트: JUnit5 + Kotest assertions + Testcontainers
- 프론트엔드: React 18 + Vite + TypeScript + shadcn/ui + TanStack Query + react-i18next + Vitest + Playwright
- 빌드: Gradle (Kotlin DSL) + npm
- 개발/배포: Docker Compose
- CI: GitHub Actions

## 아키텍처 규칙 (CRITICAL)

- 사용자 데이터 격리: 모든 리포지토리 메서드 user_id 첫 인자. `IsolationRegressionTest`로 자동 검증. 권한 위반은 404.
- 메모리는 soft delete만(`archived_at`). 영구 DELETE 금지.
- API 키 평문 저장 금지. sha256 + prefix 8자.
- SQL/프롬프트에 사용자 입력 직접 보간 금지. prepared statement / 인용 블록.
- 로그·에러에 평문 키·토큰·메모리 본문·임베딩 노출 금지.
- MCP 도구 이름 `mn_` prefix 유지.
- Rate limit·일일 토큰 한도 우회 금지.
- 컨트롤러 `@Transactional` 사용 금지. 외부 호출은 트랜잭션 밖에서.
- Flyway forward-only. rollback 스크립트 금지.
- 외부 노출 ID는 base32 prefix(`mem_`/`fld_`/...). 내부 UUID 노출 금지.
- 디렉터리 구조는 `docs/ARCHITECTURE.md` 준수.
- ADR 결정 임의 변경 금지.

## 개발 프로세스

- 새 기능은 테스트 우선.
- 세션 시작 시 `docs/HANDOFF.md` 먼저 읽기.
- 각 step은 `phases/{task}/stepN.md` 범위만.
- Acceptance Criteria 명령을 직접 실행해 검증.
- 작업 종료 직전 `docs/HANDOFF.md` 갱신.
- 마일스톤 도달 시 `CHANGELOG.md` 갱신.
- 커밋: conventional commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `security:`, `perf:`).

## Phase 상태 관리

- 성공: `"status": "completed"` + `"summary"`.
- 실패(3회 후): `"status": "error"` + `"error_message"`.
- 사용자 개입 필요: `"status": "blocked"` + `"blocked_reason"` 후 중단.

## 문서 게이트

- 항상 완성 유지: `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/ADR.md`, `docs/UI_GUIDE.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`, `docs/DEVELOPMENT.md`, `docs/SECURITY.md`, `docs/CONTRIBUTING.md`, `CLAUDE.md`, `AGENTS.md`, `README.md`, `CHANGELOG.md`.
- 미완성 토큰 금지.

## 금지 명령

- `rm -rf`, `git push --force`, `git reset --hard`, `DROP TABLE`
- Flyway baseline 재설정, 운영 DB 직접 DDL

## 명령어

- `docker compose up -d` - 로컬 전체 스택
- `./gradlew :backend:bootRun` - 백엔드 단독
- `npm --prefix frontend run dev` - 프론트엔드 dev
- `./gradlew :backend:build` / `npm --prefix frontend run build` - 빌드
- `./gradlew :backend:ktlintCheck` / `npm --prefix frontend run lint` - 린트
- `./gradlew :backend:test` - 백엔드 테스트 전체
- `./gradlew :backend:test --tests "*IsolationRegressionTest"` - 격리 회귀
- `npm --prefix frontend run test` / `e2e` - 프론트엔드 테스트
- `docker compose exec postgres psql -U mneme -d mneme` - DB 접속

<!-- BEGIN:basic-harness-approval-gate -->
## Basic Harness 승인 게이트

- 상태가 없거나 planning/complete이면 최초에는 `docs/`만 준비한다. 구현·테스트·의존성·빌드 설정과 Phase/Step은 만들지 않는다.
- 완성된 문서·로드맵의 명시적 승인 후 상태를 `approved`로 기록한다. 최초 구현 의도나 단순 go 호출은 승인이 아니다.
- 승인 후 `.harness/scripts/materialize_plan.py`를 실행하고 승인된 docs에서 Phase/Step을 생성한다.
- 승인된 범위의 실행 요청은 추가 승인 없이 진행한다. 준비만 요청하면 이미 승인되어 있어도 구현하지 않는다.
- 범위 밖 기능·아키텍처·DB·공개 API·인증·보안·외부 비용·배포·운영 데이터 결정이나 완료 기준 약화는 planning으로 돌아가 사용자 결정을 받는다. Step 분할·검증·승인 조건을 만족시키는 버그 수정은 승인을 상속한다.
- `/harness`는 의도와 상태를 판단한다. `/harness-ready`, `/harness-go`, `/harness-review`는 각각 `.harness/workflows/ready.md`, `go.md`, `review.md`를 사용한다. Codex는 같은 이름의 로컬 스킬을 사용한다. 필요한 workflow만 읽는다.

## 실행·검증·컨텍스트

- 메인은 승인·상태를 조정하고 구현·테스트는 native 하위 에이전트의 별도 문맥에 위임한다. 관련 Step은 작업자 한 명이 이어서 처리하고 메인에는 짧은 결과·근거만 반환한다. 이미 배정받은 작업자는 추가 작업자를 만들지 않는다. 대화형 새 세션은 HANDOFF에서 위치를 확인하고 작업자는 Step 선택 참조부터 읽는다.
- 동작 변경·결함은 재현 테스트부터, 문서·단순 설정은 해당 산출물에 맞는 검증을 한다. 마지막 변경 뒤 검증과 필수 독립 리뷰 근거가 있어야 완료다. 상태 문자열만으로 재개를 결정하지 않는다.
- 메인만 기존 상태·시각을 갱신한다. Phase 생성·재개는 `.harness/scripts/validate_phase.py --project . --phase <dir>`, 완료는 `--complete`를 추가해 JSON 계약을 검사한다. 기존 `phases/index.json`의 `dir`와 Step 번호를 보존한다. Python 실행기는 배포하지 않는다.
- 변경에 해당하는 허용된 제품 문서만 갱신한다. 문서 게이트를 이유로 범위 밖 AGENTS/CLAUDE placeholder를 수정하지 않는다. 모든 Step 검증과 독립 리뷰 뒤 상태를 확정·검사하고, 그 뒤에 HANDOFF와 완료 보고를 작성한다. 전체 로드맵 완료 시에만 state를 complete로 바꾼다.

## Superpowers 관계

Superpowers는 선택적 전문 도구다. 설치 여부만으로 전체 계획·실행·TDD·리뷰 체인을 호출하지 않는다. 복잡한 설계·어려운 디버깅 등 구체적인 필요나 사용자 요청이 있을 때 해당 스킬만 사용한다. 미설치 환경에서도 공통 workflow로 작업한다.

### 실행 조정자 배타 원칙

한 Phase의 조정자는 메인 하나다. 작업자는 구현·검증·근거 기록, 리뷰어는 독립 검토만 수행한다. 전체 로그는 작업자 문맥에 두고 메인에는 요약·근거 경로만 반환한다.
<!-- END:basic-harness-approval-gate -->