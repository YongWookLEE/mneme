---
name: plan-before-code
description: Use when a Basic Harness project receives implementation work, resumes a phase, or considers work outside an existing roadmap.
---

# Plan Before Code

구현 전에 `.harness/state.json`을 읽는다. 승인 단위는 로드맵 범위이며 각 Step이 아니다.

- `planning`, `complete`, 상태 없음: `docs/`만 준비한다. 구현·테스트·의존성·빌드 설정·`phases/`를 수정하지 않는다. `.harness/workflows/ready.md`를 따른다. 최초 구현 요청이나 단순 go 호출을 계획 승인으로 간주하지 않는다.
- `approved`: 준비만 요청했다면 준비만 한다. 실행·재개 요청이면 `.harness/workflows/go.md`로 승인된 범위를 추가 승인 없이 진행한다.
- 사용자가 제시된 문서·로드맵을 명시적으로 승인하면 기존 state 필드를 보존하면서 `approved`/`approved_at`을 기록한다. 실행까지 요청했으면 별도 명령 없이 go로 이어간다. placeholder·hash 같은 휴리스틱으로 승인하지 않는다.
- 승인 범위 밖 기능·아키텍처·DB·공개 API·인증·보안·외부 비용·배포·운영 데이터 또는 완료 기준 약화는 `planning`으로 돌아가 결정을 요청한다. Step 분할·검증·승인 조건을 만족시키는 버그 수정은 승인을 상속한다.

Superpowers 설치만으로 위임하지 않는다. 필요한 전문 스킬만 선택하고 하나의 Phase를 여러 조정자가 동시에 관리하지 않는다.
