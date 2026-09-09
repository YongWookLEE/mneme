---
name: harness
description: Use when the user invokes Harness or asks to prepare, execute, or resume Harness work.
---

# Harness

사용자 요청과 `.harness/state.json`, `docs/HANDOFF.md`를 확인하고 필요한 workflow 하나로 진입한다.

| 사용자 의도와 상태 | 진입 |
|---|---|
| 준비·계획만 요청 (이미 approved여도) | `.harness/workflows/ready.md` |
| 구현·재개 요청, approved이며 대상이 명확함 | `.harness/workflows/go.md` |
| 구현 요청, planning/complete/상태 없음 | `.harness/workflows/ready.md`에서 문서와 승인 준비 |
| 방금 제시한 계획을 승인하고 실행 요청 | 승인 기록 후 `.harness/workflows/go.md` |
| 리뷰만 요청 | `.harness/workflows/review.md` |

대상이 모호하면 대상만 확인한다. 이미 승인된 범위에는 재승인을 요구하지 않는다. 단순 실행 명령은 최초 계획 승인이 아니다. 선택한 지침을 프로젝트 루트 기준으로 읽고 수행한다.
