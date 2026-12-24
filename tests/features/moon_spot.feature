Feature: 달 자리 찾기
  달은 모델이 그린 하늘의 빈자리에 놓는다. 후보 자리는 화면 위쪽의 왼쪽과 오른쪽에 있고(가운데는 피한다),
  후보 자리 둘레의 윤곽선 밀도가 가장 낮은 자리를 고른다. 고른 쪽에 조용한 자리가 없으면 반대쪽에서 찾고,
  양쪽 모두 없으면 달을 그리지 않는다.

  Scenario Outline: 하늘이 모두 비어 있으면 고른 쪽의 후보 자리 중 하나를 고른다
    Given 디테일이 전혀 없는 캔버스
    When <side> 쪽 달 자리를 찾는다
    Then 달 자리는 <side> 쪽에 있다
    And 달 자리는 화면 가운데를 피한다
    And 달 자리는 화면 높이의 38% 보다 위에 있다

    Examples:
      | side  |
      | left  |
      | right |

  Scenario Outline: 하늘이 모두 비어 있으면 설정에 먼저 적힌 후보 자리를 고른다
    Given 디테일이 전혀 없는 캔버스
    When <side> 쪽 달 자리를 찾는다
    Then 달 자리는 설정의 <side> 쪽 첫 번째 후보 자리이다

    Examples:
      | side  |
      | left  |
      | right |

  Scenario: 고른 쪽 하늘에 절벽이 있으면 반대쪽의 빈 하늘을 고른다
    Given 오른쪽 위쪽에 디테일이 가득한 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 left 쪽에 있다

  Scenario: 고른 쪽에 조용한 자리가 하나뿐이면 그 자리를 고른다
    Given 위쪽 전체에 디테일이 가득하고 right 쪽 0.8 지점 0.18 높이만 비어 있는 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 화면 가로의 0.8 지점 세로의 0.18 지점이다

  Scenario: 무늬 없는 어두운 덩어리는 조용해 보여도 하늘이 아니므로 피한다
    Given 오른쪽 위쪽에 무늬 없는 어두운 덩어리가 있는 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 left 쪽에 있다

  Scenario: 위쪽 전체가 무늬 없이 어두우면 하늘이 원래 어두운 것이므로 달 자리를 찾는다
    Given 위쪽 전체가 무늬 없이 어두운 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 right 쪽에 있다

  Scenario: 밝은 안개가 한 자리만 덮어도 어두운 하늘의 빈자리를 찾는다
    Given 어두운 하늘의 오른쪽 첫 번째 후보 자리만 밝은 안개가 덮은 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 right 쪽에 있다

  Scenario: 밝기 때문에 제외된 자리가 있으면 기준 밝기와 제외한 수를 로그로 남긴다
    Given 오른쪽 위쪽에 무늬 없는 어두운 덩어리가 있는 캔버스
    When right 쪽 달 자리를 찾는다
    Then 로그에 "brightness floor=" 와 "dark spots=8" 가 들어 있다

  Scenario: 달 원 안은 비어 있어도 원 둘레에 디테일이 있으면 그 자리를 피한다
    Given 오른쪽 후보 자리마다 달 원 안만 비어 있고 둘레에 디테일이 있는 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 left 쪽에 있다

  Scenario: 고른 쪽이 조용하면 반대쪽이 더 조용해도 고른 쪽을 쓴다
    Given 왼쪽 위쪽에 약한 디테일이 있고 오른쪽은 비어 있는 캔버스
    When left 쪽 달 자리를 찾는다
    Then 달 자리는 left 쪽에 있다

  Scenario: 양쪽 하늘에 디테일이 가득하면 달 자리가 없다
    Given 위쪽 전체에 디테일이 가득한 캔버스
    When right 쪽 달 자리를 찾는다
    Then 달 자리는 없다

  Scenario: 고른 자리와 그 둘레의 윤곽선 밀도를 로그로 남긴다
    Given 디테일이 전혀 없는 캔버스
    When right 쪽 달 자리를 찾는다
    Then 로그에 "moon spot=" 와 "side=right" 와 "detail=0.00" 가 들어 있다

  Scenario: 반대쪽으로 옮겼으면 옮긴 쪽을 로그로 남긴다
    Given 오른쪽 위쪽에 디테일이 가득한 캔버스
    When right 쪽 달 자리를 찾는다
    Then 로그에 "side=left" 가 들어 있다

  Scenario: 달 자리가 없으면 그 사실과 가장 낮은 윤곽선 밀도를 로그로 남긴다
    Given 위쪽 전체에 디테일이 가득한 캔버스
    When right 쪽 달 자리를 찾는다
    Then 로그에 "no calm spot for the moon" 와 "least detail=" 가 들어 있다

  Scenario: 알 수 없는 쪽은 거부된다
    Given 디테일이 전혀 없는 캔버스
    When center 쪽 달 자리를 찾으려 한다
    Then 달 입력 오류가 발생한다
