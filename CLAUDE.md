# 프로젝트: Mneme

> Mneme — 그리스 기억의 뮤즈. 여러 AI 클라이언트가 공유하는 단일 영구 기억층.

이 저장소는 Basic Harness 템플릿을 사용한다. Claude는 이 파일을 프로젝트 헌법으로 우선 읽고, `docs/`와 `phases/`의 지시를 함께 따라야 한다.

## 기술 스택

- Spring Boot 3.x + Spring AI MCP Server + Spring Security OAuth2 + Spring Data JPA + Micrometer + Caffeine
- Kotlin (JDK 21, strict null safety), Kotlin 패키지 루트 `com.mneme`
- PostgreSQL 16 + pgvector + pg_trgm 확장 (메타데이터·전문검색·벡터 단일 DB)
- 백엔드 테스트: JUnit5 + Kotest assertions + Testcontainers
- 프론트엔드: React 18 + Vite + TypeScript + shadcn/ui + TanStack Query + react-i18next + Vitest + Playwright(E2E)
- 빌드: Gradle (Kotlin DSL) + npm
- 개발/배포: Docker Compose (Spring Boot + Postgres+pgvector + Caddy + Vite dev)
- CI: GitHub Actions (lint + test + build, 배포는 manual approve)

## 아키텍처 규칙

- CRITICAL: **사용자 데이터 격리**. 모든 리포지토리 메서드는 user_id를 첫 인자로 명시. 통합 테스트 `IsolationRegressionTest`가 모든 11개 도구·REST 엔드포인트에서 교차 접근 → 404 자동 검증. 신규 엔드포인트 추가 시 이 테스트에 케이스 추가 의무. 권한 위반은 항상 404.
- CRITICAL: **메모리는 soft delete만**(`archived_at`). 영구 DELETE 금지. 사용자 계정 삭제 시에만 30일 유예 후 완전 제거.
- CRITICAL: **API 키 평문 저장 금지**. sha256 해시 + prefix(앞 8자) 식별만. 발급 응답에서만 1회 노출.
- CRITICAL: **SQL/프롬프트에 사용자 입력 직접 보간 금지**. prepared statement / Spring AI 메서드 인자 / 인용 블록.
- CRITICAL: **로그·에러 응답에 평문 키·토큰·메모리 본문·임베딩 노출 금지**. 자동 마스킹 미들웨어 적용.
- CRITICAL: **MCP 도구 이름은 `mn_` prefix 유지**.
- CRITICAL: **Rate limit·일일 LLM 토큰 한도 우회 금지**. 임계치 초과는 호출 차단 + 알림.
- CRITICAL: **컨트롤러에서 `@Transactional` 사용 금지**. 트랜잭션 경계는 서비스 레이어. 외부 호출(OpenAI/이메일)은 트랜잭션 밖에서.
- CRITICAL: **Flyway 마이그레이션은 forward-only**. rollback 스크립트 작성 금지. 잘못된 마이그레이션은 새 버전으로 보정.
- CRITICAL: **외부 노출 ID는 base32 prefix 형식**(`mem_`/`fld_`/`tag_`/`key_`). 내부 UUID 그대로 노출 금지.
- 컴포넌트, 타입, 유틸리티, 테스트는 `docs/ARCHITECTURE.md` 디렉터리 구조 준수.
- ADR에 기록된 기술 선택을 임의로 바꾸지 않는다. 변경 시 이유·트레이드오프 먼저 문서화.

## 개발 프로세스

- CRITICAL: 새 기능 구현 시 반드시 테스트를 먼저 작성하고, 테스트가 통과하는 구현을 작성한다.
- 새 세션 시작 시 `docs/HANDOFF.md`를 먼저 읽어 현재 phase/step과 다음 작업을 파악한다.
- 각 step은 `phases/{task}/stepN.md`에 명시된 범위만 수행한다. 추가 기능이나 파일을 만들지 않는다.
- Acceptance Criteria의 검증 명령을 직접 실행하고 결과를 확인한다.
- 작업 종료 직전 `docs/HANDOFF.md`를 갱신한다.
- 마일스톤 도달 시 `CHANGELOG.md`에 항목을 추가한다.
- 커밋 메시지는 conventional commits 형식: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `security:`, `perf:`.

## Phase 상태 관리

- `phases/{task}/index.json`의 현재 step 상태를 작업 결과에 맞게 갱신한다.
- 성공: `"status": "completed"` + `"summary"` 한 줄.
- 3회 시도 후에도 실패: `"status": "error"` + 구체적 `"error_message"`.
- 사용자 개입 필요(API 키, OAuth, 수동 설정): `"status": "blocked"` + `"blocked_reason"` 후 중단.
- `created_at`, `started_at`, `completed_at`, `failed_at`, `blocked_at`은 메인 조정자가 관리.

## 문서 게이트

- 다음 파일은 항상 완성 상태를 유지한다: `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/ADR.md`, `docs/UI_GUIDE.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`, `docs/DEVELOPMENT.md`, `docs/SECURITY.md`, `docs/CONTRIBUTING.md`, `CLAUDE.md`, `AGENTS.md`, `README.md`, `CHANGELOG.md`.
- 문서 안에 미완성 토큰을 남기지 않는다.

## 금지 명령

- `rm -rf`
- `git push --force`
- `git reset --hard`
- `DROP TABLE`
- Flyway baseline 재설정
- 운영 DB에 직접 DDL

위 명령 또는 같은 효과를 내는 파괴적 작업은 사용자 명시 승인 없이 실행하지 않는다.

## 명령어

- `docker compose up -d` - 로컬 전체 스택 (백엔드 8080, 프론트 5173, Postgres 5432, Caddy 443/80)
- `docker compose logs -f backend` - 백엔드 로그 추적
- `./gradlew :backend:bootRun` - 백엔드 단독 개발 실행
- `npm --prefix frontend run dev` - 프론트엔드 dev 서버 단독
- `./gradlew :backend:build` - 백엔드 빌드 (jar)
- `npm --prefix frontend run build` - 프론트엔드 정적 빌드
- `./gradlew :backend:ktlintCheck` / `:backend:ktlintFormat` - 백엔드 린트
- `npm --prefix frontend run lint` / `lint:fix` - 프론트엔드 린트
- `./gradlew :backend:test` - 백엔드 단위 + 통합 (Testcontainers)
- `./gradlew :backend:test --tests "*IsolationRegressionTest"` - 격리 회귀 테스트만
- `npm --prefix frontend run test` - 프론트엔드 단위 테스트
- `npm --prefix frontend run e2e` - Playwright E2E
- `./gradlew :backend:flywayMigrate` - 마이그레이션 수동 실행 (로컬 디버깅)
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
