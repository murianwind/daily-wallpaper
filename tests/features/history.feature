Feature: 명승지 사용 기록
  직전 실행들이 쓴 명승지 id 는 배포된 latest.json 에서 읽는다.
  읽지 못하면 기록 없이 진행해서 이미지 생성을 막지 않는다.

  Scenario: 배포된 latest.json 에서 최근 명승지 목록을 읽는다
    Given 배포된 latest.json 의 최근 명승지가 "a, b, c" 이다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 "a, b, c" 이다
    And 요청은 설정한 주소로 갔고 캐시를 피하는 값이 붙어 있다

  Scenario: 연결 오류가 나면 빈 기록으로 처리한다
    Given 기록 주소가 연결 오류로 실패한다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다

  Scenario: 아직 배포 전이라 404 이면 빈 기록으로 처리한다
    Given 기록 주소가 HTTP 404 를 돌려준다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다

  Scenario: JSON 이 아닌 응답이면 빈 기록으로 처리한다
    Given 기록 주소가 JSON 이 아닌 응답을 돌려준다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다

  Scenario: 기록 항목이 없는 예전 형식이면 빈 기록으로 처리한다
    Given 기록 항목이 없는 예전 형식의 latest.json 이 배포되어 있다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다

  Scenario: 기록 항목이 문자열 목록이 아니면 빈 기록으로 처리한다
    Given 기록 항목이 숫자 목록인 latest.json 이 배포되어 있다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다

  Scenario: 한 번 실패해도 다시 시도해 기록을 읽는다
    Given 기록 주소가 처음 한 번은 연결 오류이고 그다음에는 최근 명승지 "a, b" 를 준다
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 "a, b" 이다
    And 요청은 2번 갔고 그 사이에 1번 기다렸다

  Scenario Outline: 일시 오류가 이어지면 세 번까지 시도하고 빈 기록으로 처리한다
    Given 기록 주소가 <failure>
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다
    And 요청은 3번 갔고 그 사이에 2번 기다렸다
    And 기다린 시간은 차례로 2초와 5초다

    Examples:
      | failure                        |
      | 연결 오류로 실패한다           |
      | HTTP 503 을 돌려준다           |
      | JSON 이 아닌 응답을 돌려준다   |

  Scenario Outline: 다시 시도해도 달라지지 않는 응답은 한 번만 요청한다
    Given <deployed>
    When 최근 명승지 기록을 읽는다
    Then 읽은 기록은 비어 있다
    And 요청은 1번 갔고 그 사이에 0번 기다렸다

    Examples:
      | deployed                                            |
      | 기록 주소가 HTTP 404 를 돌려준다                    |
      | 기록 항목이 없는 예전 형식의 latest.json 이 배포되어 있다 |
      | 기록 항목이 숫자 목록인 latest.json 이 배포되어 있다      |

  Scenario: 새 명승지를 맨 앞에 넣고 한도까지만 남긴다
    When 기록 "a, b, c" 에 "d" 를 한도 3 으로 더한다
    Then 새 기록은 "d, a, b" 이다

  Scenario: 이미 있는 명승지는 중복 없이 맨 앞으로 옮긴다
    When 기록 "a, b, c" 에 "b" 를 한도 3 으로 더한다
    Then 새 기록은 "b, a, c" 이다
