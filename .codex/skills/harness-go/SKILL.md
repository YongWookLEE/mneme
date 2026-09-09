---
name: harness-go
description: Use when the user wants to execute or resume approved Harness work.
---

# Harness Go

프로젝트 루트의 `.harness/workflows/go.md`를 읽고 사용자 요청에 적용한다. 필요한 다른 workflow만 추가로 읽는다.

메인 조정자는 native agent 도구로 별도 작업 스레드에 위임한다. 지원되면 전체 대화 상속 없이 필요한 작업 문맥만 전달한다. 작업 결과가 도착한 뒤 리뷰와 상태 확정을 이어간다.
