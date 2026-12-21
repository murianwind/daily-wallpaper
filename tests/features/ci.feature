Feature: PR 검사(CI) 설정
  PR 과 main 푸시마다 린트와 테스트를 돌리고, 결과가 도구 버전이나 다른 실행에 흔들리지 않게 한다.

  Scenario: PR 은 새 커밋이 오면 이전 실행을 취소하고 main 푸시는 커밋마다 따로 돈다
    Given CI 워크플로 파일
    Then 실행 묶음은 PR 이면 PR 번호, 아니면 커밋으로 나뉜다
    And 이전 실행 취소는 PR 에서만 한다

  Scenario: 린트 도구 ruff 는 버전을 고정해 갱신이 Dependabot PR 로 들어오게 한다
    Given 개발 의존성 파일
    Then ruff 는 한 버전으로 고정되어 있다
