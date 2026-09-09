# Mneme Handoff

> 새 세션의 Claude/Codex는 이 파일을 가장 먼저 읽는다.
> 작업 단위가 끝나면 이 파일을 갱신하고 커밋한다.
> 전체 로드맵은 `docs/ROADMAP.md`.

## 마지막 업데이트

- **Phase 목록 복구(2026-09-09)**: 사용자 승인에 따라 실제 폴더 23개를 `phases/index.json`에 등록했다. 기존 Step·ROADMAP의 완료 기록 21개와 사용자 결정 대기 2개(15·30)를 반영했으며, 개별 Phase·Step 문서와 승인 상태는 변경하지 않았다. 이 목록은 과거 기록 복구이며 새로운 제품 완료 판정이 아니다.
- **Phase 계약 검증**: 등록 23개 중 01~10의 10개 통과, 나머지 13개는 기존 결함으로 실패했다. 과거 완료 기록 21개에 대한 `--complete` 검증도 01~10만 통과했다. 11~17·21~23·30~32에는 기존 Step 문서 41개가 없으며 이번 작업에서는 복원하지 않았다.
- **Harness 재개 조건**: 15의 미등록 오류는 해소했지만 `step1.md`부터 문서가 없어 검증이 여전히 실패하고, step 2~4의 사용자 검증도 대기 중이다. 30은 기존 HANDOFF의 호스팅 결정 대기에 맞춰 최상위 `blocked`로 등록하고 원래 deferred 사유를 보존했다. 개별 Step의 기존 `deferred`는 현재 검증기 허용 상태가 아니므로 30의 계약 검증은 실패한다. 해당 Phase를 재개하려면 문서 누락과 상태 계약을 별도 정리해야 한다.

- 시각: 2026-09-09 — **Basic Harness 공통 workflow 전환**. 기존 제품 문서·Phase·승인 상태를 보존하고 Python 실행기와 해당 테스트를 제거했다. 메인이 상태를 관리하고 native 작업자·독립 리뷰어가 구현·검증을 담당한다.
- **이번 Harness 검증**: Python 3.12로 공식 `validate_harness.py`, Python AST·JSON 파싱, Hook shell 구문, `git diff --check` 통과. 제품 소스 변경이 없어 제품 빌드·DB/API 검증은 실행하지 않았다.
- **이전 Harness 기록(2026-08-27)**: canonical 재초기화 당시 실행기·위험 명령 가드·중단 Hook 회귀 테스트 207개 통과 및 legacy 테스트 2개 갱신 기록. 이번 전환의 테스트 결과와 구분한다.
- **승인 상태**: `.harness/state.json`은 `approved`(2026-08-27). materializer는 기존 Phase 골격을 모두 보존했으며, 승인된 로드맵 범위 안의 작업은 추가 승인 없이 재개할 수 있다.
- 이전 제품 업데이트(2026-06-28): **상세 사용 가이드 `/help` 페이지 + 전체 문서 최신화 완료**. 로컬 단독 사용 단계 유지.
- **신규 진입점**: 대시보드 우상단 "도움말" 탭(`/help`) — Mneme란·핵심 개념·페이지별 동작·MCP 도구·내부 LLM 흐름·보안·FAQ 한곳에 정리. README와 docs는 ADR-021~025 추가, MVP 범위/모듈 경계/마이그레이션 표/UI 라우트 모두 현재 상태 반영.
- **현재 운영 형태**: `docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d`로 localhost에서만 동작. 외부 클라이언트는 Codex CLI 한 종 검증 완료(phase 15 step 1).
- **다음 작업 트리거**: 사용자가 사용 중 발견한 불편·버그를 보고 → 그 부분만 보정. 또는 외부 노출(호스팅) 결정 → phase 30 재개.
- **deferred 큐**: phase 30(호스팅 결정), phase 33(사용량 알림), 34(at-rest 암호화), 35(첨부), 36(공유 링크), 37(추가 OAuth), 38(PWA), phase 15 step 2-4(Claude Desktop·ChatGPT·스크린샷).
- 직전 작업(phase 31 selfhost-guide + phase 32 backup-restore):
  - **phase 31**: `docs/SELFHOST.md`(서버 준비 → Google OAuth 등록 → OpenAI 키 → .env → 첫 키 발급 → MCP 연결 → 점검 → 업데이트 → 데이터 이전) + `docs/TROUBLESHOOTING.md`(부팅·인증·MCP·데이터·LLM·성능 카테고리 자주 막힘 케이스). README 문서 표에 3개 신규 링크 추가.
  - **phase 32**: `deploy/scripts/backup/{backup.sh,restore.sh}` — env 기반 pg_dump → gzip → `aws s3 cp`(B2/R2 호환 `AWS_ENDPOINT_URL`). `deploy/scripts/backup/Dockerfile`(postgres:16-alpine + awscli + dcron) + crontab(03:00 UTC) + `deploy/docker-compose.backup.yml` overlay. `docs/BACKUP.md`(B2 가이드 + 환경변수 + 별도 환경 복원 + 분기 리허설). `mneme-backup:latest` 이미지 빌드 검증 통과.
  - **phase 30 hosting-decision**: status=blocked. 사용자가 호스팅 제공자(Hetzner/Fly.io/B2/자체 VPS)와 도메인을 결정해야 진행.
- 이전 작업(phase 21·22·23 Wiki 확장):
  - **phase 21 folder-index**: V4 folder_indexes 테이블 + FolderIndex 엔티티/Repository + ChatService.synthesizeFolderIndex + folder-index.md 시스템 프롬프트(주제별 그루핑 + `[[wiki-link]]` 자동 + 빈 곳 추측). GET/POST `/api/folders/{ext}/index{/rebuild}`. 프론트 FolderIndexPanel — 폴더 선택 시 상단 노출 + 요약/전체 보기 토글. 라이브: 3건 메모리 → 주제별 분류 + wiki-link 자동 ✅
  - **phase 22 lint-tools**: LintService.runAll 4룰(broken/orphan/stub<120B/dup-title) + LintController GET `/api/lint` + 프론트 LintPage `/lint` 카테고리 카드 + Shell '검토' 탭. 라이브: broken 1 + orphan 2 + stub 2 정상 감지.
  - **phase 23 review-feedback**: V5 memory_feedback 테이블 + FeedbackService(targets={folder,summary,tags,index,general}, values={up,down}). FeedbackController POST/GET `/api/memories/{ext}/feedback`. 핵심: **FeedbackHintBuilder가 ChatService.call에 자동 주입** — 시스템 프롬프트 후미에 최근 8건(부정 우선 정렬) 피드백 자동 append. 다음 LLM 요약·분류·태그·인덱스 호출이 자동 반영. 프론트 FeedbackBar(target+note+👍👎+최근 5건). 라이브: up/down 2건 저장·조회 정상.
  - **M8 — Wiki 확장 마일스톤 달성**. 다음은 운영 배포(phase 30~32).
- 이전 작업(phase 15 client-validation step 1 codex-cli):
  - 사용자 직접 Codex CLI에서 `codex mcp add mneme --url http://localhost:8080/sse --bearer-token-env-var MNEME_API_KEY`로 등록 후 도구 호출 정상.
  - Heirmos 가이드(dashboard.heirmos.com/guide) 참고로 `/connect` 페이지와 `/keys` 빌더 위젯의 Codex/Claude CLI 스니펫을 수정(`--bearer-token-env-var` 환경변수 패턴, OAuth 방식 병기).
  - **M5 종단 라이브 검증 완료** — Spring AI MCP server + Reactor 컨텍스트 전파 + OAuth Bearer 인증이 실제 클라이언트 한 종에서 통과. Claude Desktop / ChatGPT는 사용자가 추가 검증 예정.
- 이전 작업(phase 17 memory-map-ui):
  - `GraphController` `GET /api/graph` — 활성 메모리 노드 + wiki-link 엣지 + 깨진 링크 배열. `BacklinksController` `GET /api/memories/{extId}/backlinks` — 이 메모리를 가리키는 활성 메모리 목록.
  - 프론트 `react-force-graph-2d` 도입. `/map` 페이지 — 다크 캔버스 + 메모리 노드(크기는 byteSize 기준) + 엣지 + 사이드 패널의 깨진 링크. 노드 클릭 시 상세 페이지로.
  - `BacklinkPanel` 컴포넌트 — `MemoryDetailPage` 하단에 마운트해 이 메모리를 참조하는 다른 메모리를 노출.
  - Shell 헤더 '맵' 탭.
  - 라이브 2026-06-28: `/api/graph` 4 노드 + 깨진 링크 1건(`[[자바 vs 코틀린]]` archived 메모리 가리킴), `/api/memories/.../backlinks` 200.
  - **M6.5(위키 경험) 마일스톤 달성**.
- 이전 작업(phase 16 wiki-link-parser):
  - `WikiLinkParser`: `[[제목]]` 또는 `[[mem_<base32>]]` 정규식 파싱. 펜스/인라인 코드는 같은 길이 공백으로 마스킹해 코드 안 텍스트는 잡지 않는다. 4건 단위 테스트.
  - `WikiLinkIndexer`(`@Transactional`): source 단위로 `memory_links`를 비우고 파싱 결과를 다시 삽입. `[[mem_…]]` ext id → 본인 메모리만 매칭, `[[제목]]` → 동일 사용자 활성 메모리 제목 매칭(없으면 broken: target_id=null).
  - `MemoryWriteFacade`: create/update에서 본문이 있을 때 `wikiLinkIndexer.reindex` 호출.
  - `BacklinkRenameService` 별도 빈 — Spring AOP self-invocation 한계를 우회. `MemoryWriteFacade.update`에서 `oldTitle≠newTitle`이면 호출되어 다른 메모리 본문 `[[oldTitle]]`을 `[[newTitle]]`로 치환하고 재인덱스.
  - `llm/prompts/wiki-link-guide.md` 시스템 프롬프트 — LLM이 본문에 `[[link]]`를 자연 삽입하도록 안내.
  - 라이브 2026-06-28: 소스 메모리 `[[코틀린 vs 자바 v2]]` 인덱스 저장 → 타겟 제목을 `Kotlin vs Java`로 변경 → 소스 본문 자동 치환 + memory_links target_label 재인덱스 ✅
- 이전 작업(phase 14 observability):
  - `micrometer-registry-prometheus` runtime 의존성 추가 + `management.endpoints.web.exposure.include=health,prometheus`. `SecurityConfig` `/actuator/prometheus` 익명 허용(운영에서는 reverse proxy IP allowlist).
  - `AuditController` `GET /api/audit` — 본인 user_id 이벤트만 createdAt desc. `AuditEventResponse`는 user_id/ip/user_agent를 응답에 노출하지 않음(보안 정책).
  - `UsageDailyRepository` 네이티브 SELECT(엔티티 매핑 없이 row 매핑). `UsageController` `GET /api/usage?from=&to=` 기본 최근 30일.
  - 프론트 `/audit` 페이지(이벤트 리스트) + `/usage` 페이지(요약 카드 + 일별 표). Shell 헤더 '사용량'/'감사' 탭.
  - 라이브 2026-06-28: `/actuator/prometheus` 200(application_ready_time_seconds 등), `/api/audit` key.created/revoked 2건, `/api/usage` 2026-06-28 일자 정상 ✅
- 이전 작업(phase 13 export-import):
  - `ExportService` — 사용자 폴더+태그+메모리(active+archived)를 zip 스트림으로 직렬화. `manifest.json` + `memories/<extId>.md` (frontmatter: title/ext_id/folder_ext_id/summary/tags/archived/timestamps). 격리는 first-arg userId.
  - `ExportController` `GET /api/export` — application/zip + `Content-Disposition: attachment`.
  - `ImportService` 2단계 — `preview`: zip 파싱(.md 파일만, frontmatter 또는 첫 # 헤딩으로 title 추론, zip 디렉터리를 폴더 경로로 매핑), 같은 폴더·동일 제목으로 충돌 표시. Caffeine 30분 TTL session 발급. `apply`: 항목별 skip/replace/create-new 결정 받아 실제 import. `ensureFolder`는 materialized path를 차례로 생성.
  - `ImportController` POST `/api/import/preview` (multipart `file`) + `/api/import/apply?sessionId=...` (JSON body).
  - 프론트 `/data` 페이지 — Export 다운로드 버튼(blob → a.click) + Import 파일 업로드 → preview 항목 + 충돌 표시 + 항목별 select(건너뛰기/대체/새로 작성) + Apply 결과 표시. Shell 헤더 "데이터" 탭.
  - 라이브 2026-06-28: `/api/export` → manifest.json + 5개 메모리 마크다운 zip 정상. preview에 5개 항목, apply(모두 skip) `imported=0, skipped=5` 정상 ✅
- 이전 작업(phase 12 onboarding-guide):
  - `OnboardingTour` 컴포넌트 — 첫 로그인 시 4단계 모달(환영 → 키 발급 → MCP 연결 → 메모리 작성). `localStorage.mneme.onboarded` 플래그로 한 번만 노출. 이전/다음/건너뛰기.
  - `/connect` 페이지 — Claude Desktop(JSON), Codex CLI(한 줄 명령), ChatGPT Developer mode(설정 절차) 3종 스니펫 + 복사 버튼. 스크린샷 자리만 미리(phase 15에서 실제 캡처).
  - Shell 헤더에 "연결" 탭 추가. App.tsx에 `OnboardingTour` + `/connect` 라우트.
  - npm typecheck/lint/test/build 통과.
  - **M6 마일스톤(대시보드 사용 가능) 도달**.
- 이전 작업(phase 11 step 2~4 dashboard editor/search/keys):
  - **step 2**: `react-markdown` + `remark-gfm` + `@tailwindcss/typography` 도입. `MarkdownView` 모노크롬 prose. `MemoryDetailPage` 뷰/편집 토글, PATCH mutation(version 동봉), **낙관적 락 409 ConflictPanel**(서버 vs 내 본문 좌우 + keep mine/take server/manual merge), 보관 액션. 라이브 PATCH 200 + 동일 버전 재 PATCH 409 재현.
  - **step 3**: `SearchBar`(상단 헤더) + `SearchPage` `/search?q=…`. `ArchivePage` 보관 + 복구. `KeysPage` 발급/폐기/회전 + Claude Desktop / Codex MCP 연결 명령 빌더. `ApiKeyController`를 `AuthenticatedUserResolver`로 통일(Bearer 키도 본인 키 관리 가능). `audit_events.ip` INET→TEXT(V3 마이그레이션) — JDBC null 파라미터가 inet 컬럼과 충돌하던 문제 해결.
  - **step 4**: `useShortcut` 훅(Mod+K 검색바 포커스). 입력 내에서 단축키 무시(검색바 Mod+K만 예외).
  - 라이브 2026-06-28: 검색·키 발급(평문 1회 노출)·폐기 204·아카이브·편집·409 충돌 UI 분기 정상 ✅.
- 이전 작업(phase 11 step 1 dashboard shell):
  - 의존성 추가: `react-router-dom`@6, `@tanstack/react-query`@5.
  - Tailwind config에 Mneme 모노크롬 토큰 `ink-50 … ink-900`(보라/푸른기 금지). globals.css 다크 모드.
  - `lib/auth.ts`: localStorage `mneme.bearer` 보관, `getBearer/setBearer/clearBearer`.
  - `api/client.ts`: fetch wrapper(Bearer 헤더 자동 부착, 401 시 키 삭제, JSON 입출력), `apiGet/Post/Patch/Delete`.
  - `api/{folders,memories}.ts`: REST 호출 함수 + DTO 타입.
  - `components/AuthGate.tsx`: 토큰 미설정 시 입력 모달.
  - `components/Shell.tsx`: 헤더(메모리·아카이브·키 탭 + 로그아웃) + Outlet.
  - `components/Sidebar.tsx`: 좌측 폴더 트리(TanStack Query).
  - `pages/MemoryListPage.tsx`: 전체 또는 폴더별 메모리 카드 리스트.
  - `pages/MemoryDetailPage.tsx`: 단건 본문(monospace 원본). 마크다운 렌더는 step 2.
  - `pages/StubPage.tsx`: `/archive`, `/keys` 자리 표시.
  - React Router: `/`, `/folder/:folderExtId`, `/memory/:extId`, `/archive`, `/keys`.
  - smoke test: AuthGate "Mneme 대시보드" 입력 화면 렌더 확인. jsdom localStorage stub.
  - 라이브 2026-06-28: dev 서버 5173 정상, 백엔드 REST `/api/folders`·`/api/memories` Bearer 인증 정상 ✅. 브라우저 UI 시각 검증은 사용자 게이트.
- 이전 작업(phase 10 mcp-oauth-dcr):
  - V2 Flyway: `oauth_clients.user_id` NULL 허용(DCR 익명 등록 지원).
  - `OAuthClient`/`OAuthToken` 엔티티 + 리포지토리 + `OAuthProperties`(access 30분/refresh 30일/code 10분).
  - `OAuthService`: `registerClient`/`issueCode`/`exchangeCode`/`refresh`/`authenticateAccessToken`. PKCE S256 강제, code는 Caffeine 10분 TTL, secret/token 모두 sha256만 저장.
  - `OAuthController` `/oauth/{register,authorize,token}` — RFC 7591/6749 호환.
  - `OAuthAccessTokenAuthenticationFilter` — Bearer non-`mn_` prefix를 sha256으로 `oauth_tokens` lookup → SecurityContext에 `ApiKeyAuthenticationToken(principal=userId)` 주입. ApiKey 필터 뒤에 체이닝.
  - SecurityConfig: `/oauth/register`, `/oauth/token` CSRF 면제 + `/oauth2/**`, `/login/**` 공개.
  - `OAuthServiceTest` 6건 통과(DCR + PKCE + refresh + 잘못된 verifier 거부 + 다른 client 거부 + access auth).
  - 라이브 검증(2026-06-28): DCR(`oac_pkTWbIiYyo_...`) + refresh_token grant → 새 access/refresh + 새 access token으로 `/sse` + `mn_whoami` → `sdsd1008@gmail.com` 정상 ✅
  - **M5 마일스톤(MCP 라이브) 도달**. authorize 세션 인증 종단 라이브는 phase 15 client-validation에서 실제 Claude.ai 연결로 검증.
- 이전 작업(phase 09 mcp-server):
  - `spring-ai-bom:1.0.0` + `spring-ai-starter-mcp-server-webmvc` 도입. application.yml에 `spring.ai.mcp.server.*`.
  - `MnemeTools`: 11개 `mn_*` 도구 — `mn_schema/mn_whoami/mn_list/mn_read/mn_search/mn_write/mn_update/mn_archive/mn_restore/mn_relations/mn_surface`. 외부 ID는 모두 base32 prefix.
  - `McpToolsConfig`: `MethodToolCallbackProvider` 빈 등록.
  - **`McpContextPropagationConfig`**: Reactor 비동기 파이프라인에서 SecurityContextHolder가 손실되는 문제를 해결 — Micrometer Context Propagation API에 SecurityContext `ThreadLocalAccessor` 등록 + `Hooks.enableAutomaticContextPropagation()`. boundedElastic 워커가 도구를 실행해도 원 서블릿 스레드의 인증이 그대로 보임.
  - `McpToolsIsolationTest` 6건 통과(read/archive/restore/relations 404, whoami 본인만).
  - 라이브 검증(2026-06-28): `/sse` GET → `data: /mcp/message?sessionId=...` endpoint event → `tools/list` 11개 inputSchema 정상 → `mn_whoami`가 `sdsd1008@gmail.com` 반환 + `mn_list`가 활성 폴더/메모리 노출 + `mn_search "코틀린"` → 코틀린 메모 score 0.367로 1위 ✅
- 이전 작업(phase 08 security-controls):
  - `RateLimitService` Caffeine 분/일/쓰기 분리 카운터 + `RateLimitFilter`(@Order 50) — userId 또는 IP 기반. 초과 시 429 ProblemDetail.
  - `TokenQuotaGuard` (@Transactional readOnly): `usage_daily` 조회 → 임베딩/채팅 호출 직전 한도 검사. 초과는 `OpenAiException.RateLimited`로 변환되어 메모리 저장은 계속(임베딩만 skip).
  - `PiiMaskingConverter` logback ClassicConverter — `mn_*`, `sk-*`, 이메일을 마스킹. `logback-spring.xml`에 `%maskedMsg` 패턴 토큰 등록.
  - `IsolationRegressionTest` 확장: api_key revoke/list, memory archive 케이스 추가. REST 전수 회귀는 Testcontainers 호환 이슈로 phase 15(client-validation)에 이관.
  - 라이브 검증(2026-06-28):
    - 쓰기 21번째 요청 → 429 차단 ✅
    - embed_tokens 100k 강제 후 메모리 작성 → `has_embed=false` + 본문 저장 정상 ✅
  - **M4 마일스톤(보안 완전) 도달**
- 이전 작업(phase 07 hybrid-search):
- 직전 작업(phase 07 hybrid-search):
  - `SearchService` 단일 네이티브 SQL — α·(1−cosine) + β·ts_rank + γ·similarity.
  - `SearchProperties` 가중치(α=0.6/β=0.3/γ=0.1) `mneme.search.*` 환경변수 노출.
  - `SearchController /api/search?q=&folderExtId=&tags=&from=&to=&limit=`. 본문은 응답에서 제외(상세는 `/api/memories/{id}`).
  - JPA 네이티브 결과 timestamp는 Instant로 매핑되는 점 보정 — `toOffsetDateTime` 헬퍼.
  - 라이브 검증(2026-06-28): 메모리 4건 작성 후 "벡터 검색" → pgvector 메모리 1위, "프론트엔드 라이브러리" → React 18 1위로 의미 기반 정렬 정상 ✅
- 이전 작업(phase 06 llm-adapter):
- 직전 작업(phase 06 llm-adapter):
  - OpenAI REST API 직접 호출 어댑터(ADR-020). Spring AI는 phase 09(MCP) 한정.
  - `LlmProperties`(`mneme.openai.*`) + `OpenAiClient`(RestClient + 401/429/4xx/5xx 분리) + `OpenAiException`
  - `EmbeddingService`: text-embedding-3-small 1536d + SHA-256 키 Caffeine 캐시(5000/30min). 캐시 히트 시 OpenAI 미호출.
  - `PromptGuard.fence`: 8KB 절단 + `<<<USER_CONTENT … END_USER_CONTENT>>>` 펜스 + 마커 이스케이프(프롬프트 인젝션 1차 방어).
  - `ChatService`: summarize/classifyFolder/suggestTags. 시스템 프롬프트 리소스 파일 분리. 실패는 swallow.
  - `MemoryWriteFacade`(non-`@Transactional`): 외부 호출 → MemoryService.create/update(tx1) → MemoryEmbeddingDao 네이티브 UPDATE(tx2). CLAUDE.md "외부 호출은 트랜잭션 밖" 규칙 준수.
  - `PgUsageRecorder` REQUIRES_NEW: `usage_daily` INSERT … ON CONFLICT 일일 토큰 집계. NoOp 빈은 `@ConditionalOnMissingBean`으로 비활성화.
  - SecurityConfig 보정: Authorization Bearer 헤더 보유 요청은 CSRF 면제(phase 04 후속 보안 보정).
  - 라이브 검증(2026-06-28): 폴더+메모리 생성 → `embedding` 1536d 정상 + `summary` 자동 생성("코틀린은 JVM에서 동작하며…") + `usage_daily(embed_tokens=73, llm_in=144, llm_out=22)` 정상 ✅
- 이전 작업(phase 03 라이브 OAuth): sdsd1008@gmail.com 정상 로그인. version 컬럼·kotlin-jpa 플러그인·예외 매핑 3건 보정 commit ed0faa2.
- **사용자 액션 필요**:
  - 없음(phase 07 hybrid-search는 자동 진행 가능, 라이브 검증도 OpenAI 키 재사용)
- 작성자 노트: phase 07(hybrid-search)은 pgvector + tsvector + pg_trgm 결합. 자동 진행 후 라이브 검증.

## 한 줄 컨텍스트

Mneme: 여러 AI 클라이언트(Claude/ChatGPT/Codex/Grok)가 공유하는 영구 메모리 인프라. Heirmos 클론 + 위키적 확장. Kotlin + Spring Boot + Postgres+pgvector + React. 셀프호스팅 가능, ~10명 규모 비상업.

## 새 세션 즉시 진입 가이드

1. 작업 디렉토리: `/Users/lyw/Documents/self/workspace/mneme`
2. 반드시 읽기:
   - `docs/HANDOFF.md`
   - `docs/ROADMAP.md`
   - `docs/PRD.md`
   - `docs/ARCHITECTURE.md`
   - `docs/ADR.md`
   - `docs/DEVELOPMENT.md` (로컬 개발 환경 + env 변수)
   - `docs/SECURITY.md` (보안 정책)
   - 현재 구현 phase의 `phases/{phase}/index.json`과 `stepN.md`
3. 현재 작업 위치: 기존 Phase JSON 기준 01~14·16~17·21~23·31~32의 Step은 completed. phase 15는 step 1 완료, step 2~4 사용자 검증 대기이며 phase 30은 호스팅 결정 대기(deferred).
4. 작업 종료 시:
   - 해당 step에 `"status": "completed"`와 `"summary"` 기록
   - 본 파일의 "마지막 업데이트"와 "Phase 진행 상태" 갱신
   - `CHANGELOG.md`에 마일스톤 도달 시 항목 추가
   - conventional commit 작성

## 핵심 의사결정 (요약)

- 백엔드: Kotlin + Spring Boot 3.x (패키지 `com.mneme`, JDK 21)
- DB: PostgreSQL 16 + pgvector + pg_trgm 단일 DB
- LLM: OpenAI 단일 (text-embedding-3-small + gpt-4o-mini), Spring AI 추상화
- 인증: Google OAuth + `mn_` API 키(sha256), MCP는 OAuth DCR
- MCP: Spring AI MCP Server starter, 11개 도구 `mn_*` prefix
- 프론트엔드: React + Vite + shadcn/ui + TanStack Query + react-i18next
- 개발/배포: Docker Compose
- ID: UUID v7 + base32 외부 노출(prefix `mem_`/`fld_`/...)
- 폴더 1:N, 태그 N:M
- 마이그레이션: Flyway forward-only, 3단계 컬럼 변경
- 동시 편집: 낙관적 락 + 충돌 시 사용자 병합
- 보안 5종: 데이터 격리(테스트로 강제) / rate limit / 토큰 사용량 한도 / 보안 헤더 / PII 로그 마스킹
- 포터빌리티: export + import(Mneme zip / 일반 마크다운 zip)
- 시간: UTC 저장, 사용자 로컬 표시
- CI: GitHub Actions, 배포는 manual approve

자세한 결정 근거는 `docs/ADR.md` (ADR-001 ~ ADR-025).

## Phase 진행 상태

| Phase | 상태 | 메모 |
|-------|------|------|
| 00 docs-bootstrap | completed | 전체 문서 본문 + 보안·사용성·도메인 모델 + 추가 문서(DEVELOPMENT/SECURITY/CONTRIBUTING/LICENSE/CHANGELOG/.env.example) |
| 00.5 docs-llm-wiki-pivot | completed | Heirmos UI 검토 + LLM Wiki 패턴 채택. 본문 [[link]] MVP 핵심 승격, /map·/archive·키 빌더 추가. ADR-018/019 신규, ADR-003 개정 |
| 01 project-skeleton | completed | compose 4서비스 헬스 통과 + CI 통과. M1 마일스톤 달성 |
| 02 persistence-base | completed | Flyway V1(13 테이블+pgvector+pg_trgm), id 모듈(UUID v7+base32), 엔티티 7개, 리포지토리 7개. Testcontainers는 호환 이슈로 phase 05/08 보류 |
| 03 auth-google-oauth | completed (code + live ✅) | Spring Security + Google OAuth2 + 세션/CSRF/CORS/보안 헤더 + i18n 에러. 2026-06-28 라이브 검증 통과: sdsd1008@gmail.com → users row 정상 upsert. M2 마일스톤 도달 |
| 04 api-keys | completed | mn_ 키 발급/폐기/회전/이름수정 + Bearer 인증 필터 + AuditPublisher(key.created/revoked) |
| 05 memory-domain | completed | folder/memory/tag REST CRUD + 낙관적 락 + archive/restore + IsolationRegressionTest 베이스 |
| 06 llm-adapter | completed (code + live ✅) | OpenAI REST 어댑터 + Caffeine + PromptGuard + MemoryWriteFacade. 2026-06-28 라이브: embedding 1536d 저장 + 요약 + usage_daily 집계 정상 |
| 07 hybrid-search | completed (code + live ✅) | pgvector + tsvector + pg_trgm 결합 점수 + /api/search REST. 2026-06-28 라이브: 벡터/텍스트 의미 기반 정렬 정상 |
| 08 security-controls | completed (code + live ✅) | rate limit + token quota guard + PII 로그 마스킹 + 격리 회귀 확장. **M4 달성** |
| 09 mcp-server | completed (code + live ✅) | Spring AI MCP server starter(WebMVC) + 11개 mn_* @Tool + Reactor SecurityContext 자동 전파 + 도구 격리 테스트. 라이브에서 tools/list 11개, mn_whoami/mn_list/mn_search 정상 |
| 10 mcp-oauth-dcr | completed (code + live ✅) | RFC 7591 DCR + Authorization Code(PKCE S256) + refresh + OAuth access token Bearer 인증 필터. 라이브 DCR/refresh/whoami 정상. **M5 달성** |
| 11 dashboard-ui | completed (code + live ✅) | React Router + TanStack Query + 모노크롬. 폴더 트리·메모리 리스트·상세·마크다운 편집(낙관적 락)·검색·아카이브·키 빌더·Mod+K. ApiKeyController를 Bearer 인증 통합. audit_events.ip INET→TEXT(V3) |
| 12 onboarding-guide | completed (code) | 첫 로그인 4단계 OnboardingTour + /connect 클라이언트 가이드(Claude/Codex/ChatGPT). 스크린샷 자리만 미리. **M6 달성** |
| 13 export-import | completed (code + live ✅) | ExportService zip 스트리밍(manifest.json + memories/*.md frontmatter) + ImportService 2단계(preview/apply Caffeine 30분 TTL) + 프론트 /data 페이지 충돌 해결 UI |
| 14 observability | completed (code + live ✅) | micrometer-prometheus + /actuator/prometheus 노출 + /api/audit·/api/usage REST + 프론트 /audit·/usage 페이지 |
| 15 client-validation | blocked (사용자) | Claude.ai/ChatGPT/Codex 실제 연결 검증 — 사용자 직접 |
| 16 wiki-link-parser | completed (code + live ✅) | WikiLinkParser + WikiLinkIndexer + BacklinkRenameService + 시스템 프롬프트. 본문 [[link]] 자동 인덱스 + 제목 변경 시 backlink 본문 일괄 치환 |
| 17 memory-map-ui | completed (code + live ✅) | GraphController /api/graph + BacklinksController /api/memories/{}/backlinks + react-force-graph-2d /map + BacklinkPanel. **M6.5 달성** |
| 21~23 | completed | Wiki 확장 (folder index, lint, review feedback). **M8 달성** |
| 30 | deferred | 호스팅 제공자·도메인 결정 필요 |
| 31~32 | completed | 셀프호스팅 가이드 + 백업·복원 |
| 33~38 | deferred | 사용량 알림·암호화·첨부·공유·추가 OAuth·PWA |

## 외부 의존성 / 키 상태

| 항목 | 상태 | 메모 |
|------|------|------|
| OpenAI API 키 | 과거 라이브 검증 완료 | 현재 로컬 키 존재 여부는 환경별 확인 필요 |
| Google OAuth 클라이언트 | 과거 라이브 검증 완료 | 현재 로컬 클라이언트 설정 존재 여부는 환경별 확인 필요 |
| 도메인 | 미정 | `mneme.app`/`mneme.dev` 등 후보 |
| 호스팅 | 미정 | 로컬 docker compose 우선 |
| 백업 객체 스토리지 | 미정 | Backblaze B2 또는 S3 호환 |
| 이메일 발송 제공자 | 미정 | SendGrid/SES/Resend 중 |

## 다음 세션이 즉시 이어갈 작업

1. 사용자 선택에 따라 phase 15 step 2~4(Claude Desktop·ChatGPT·스크린샷) 또는 phase 30(호스팅 결정)을 재개한다.
2. 승인된 로드맵 범위 안의 진행 상태·Step 분할·테스트·버그 수정은 추가 승인 없이 수행한다.
3. 새 제품 목표·아키텍처·DB/API·인증·보안·배포 범위 변경은 먼저 상태를 `planning`으로 되돌리고 docs와 전체 로드맵을 갱신해 재승인받는다.
