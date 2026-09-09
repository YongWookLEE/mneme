# Harness Go

프로젝트 루트의 `.harness/workflows/go.md`를 읽고 사용자 요청에 적용한다. 필요한 다른 workflow만 추가로 읽는다.

메인 조정자는 Agent 도구의 구현 가능한 하위 에이전트를 사용한다. 별도 문맥을 선택하고 Agent에 `run_in_background`가 있으면 `true`로 지정한다. 작업 결과가 도착한 뒤 리뷰와 상태 확정을 이어간다.
