# daily-wallpaper

하루 두 번(낮/밤), 정선풍 진경산수화 스타일의 명승지 풍경을 AI로 생성해 GitHub Pages에 올리고,
아이폰 단축어가 그 이미지를 받아 잠금화면과 홈 화면 배경으로 바꿉니다.
이미지는 아이폰에 저장되지 않고 매번 내려받아 바로 적용됩니다.

```
GitHub Actions (Home Assistant 호출: 04:10 / 16:10 KST)
  명승지 선택 → 날씨(기상청 weather.ics) → 프롬프트 조립
  → Cloudflare Workers AI 로 생성 (실패 시 최대 3회) → 1179x2556 JPEG → GitHub Pages(latest.jpg)
아이폰 단축어 자동화 (05:00 / 17:00) → latest.jpg 다운로드 → 배경화면 설정
```

- 화면은 항상 **회색조 수묵화**입니다(프롬프트에서 흑백 수묵을 요구하고, 후처리에서 한 번 더 회색조로 변환). 한지 테두리는 프롬프트로 막고, 그래도 생기는 가장자리는 사방 7%를 잘라 제거합니다(`EDGE_TRIM_RATIO`). 구도는 멀리서 내려다본 **원경 조망도**이며, 그림 **전체(하늘 포함)를 모델이 한 장으로** 그려 위아래 화풍이 같습니다(`GEN_WIDTH`/`GEN_HEIGHT`, 폰 화면 비율). 잠금화면은 위쪽을 시계가, 아래쪽을 위젯이, 홈화면은 위쪽을 아이콘이, 맨 아래를 독이 덮으므로 프롬프트로 **위쪽 약 1/3은 먹 번짐 구름·안개 하늘, 주요 대상은 세로 35~70%, 아래쪽 1/4은 조용한 안개·물**로 요구합니다. 모델이 이를 어기면 걸러 냅니다(`composition.py`): 화면에 실제로 보이는 부분(가장자리를 자른 뒤)의 위쪽(0~25%)과 아래쪽(78~100%) 띠의 윤곽선 밀도를 가운데(35~70%) 띠의 밀도로 나눈 **불균형 점수**가 `MAX_IMBALANCE` 를 넘으면 다른 시드로 다시 생성하고(최대 `COMPOSITION_ATTEMPTS` 번), 끝까지 어긋나면 점수가 가장 낮은 그림을 씁니다(배경화면이 갱신 안 되는 일은 없음). 점수는 실행 로그에 `composition imbalance=` 로 남습니다. 시계·아이콘 글씨가 잘 보이도록 맨 위 `TOP_DIM_BAND_RATIO` 구간은 위로 갈수록 어둡게 합니다(`TOP_DIM_RATIO`). **낮**에는 해도 달도 그리지 않습니다. 해·달은 모델에 맡기지 않고(모델이 달 모양을 잘 못 그립니다) 프롬프트에서 제외한 뒤, **밤**에만 후처리에서 생성 날짜의 **달 모양**(그믐·초승·상현·보름 등 8단계, `latest.json` 의 `moon_phase`)을 직접 그려 넣습니다. 차오르는 달은 오른쪽, 기우는 달은 왼쪽이 밝고, 실행마다 왼쪽 또는 오른쪽 중 한쪽을 무작위로 고르고(`sky_side`) 가운데는 피합니다. 위치는 고정이 아니라 모델이 그린 하늘에서 찾습니다(`moon_spot.py`): 위쪽 후보 8곳(`MOON_SPOT_X_RATIOS`/`MOON_SPOT_Y_RATIOS`) 둘레의 윤곽선 밀도를 재서 가장 조용한 자리에 그립니다(밝기 보정 전 그림 기준, 무늬 없는 어두운 덩어리는 하늘이 아니므로 `MOON_MIN_BRIGHTNESS_RATIO` 로 거릅니다). 고른 쪽에 없으면 반대쪽에서 찾고, 양쪽 모두 절벽·짙은 구름으로 `MOON_MAX_DETAIL` 을 넘으면 그날은 달을 그리지 않습니다. 고른 자리나 건너뛴 사실은 실행 로그에 `moon spot=`/`no calm spot for the moon` 으로 남습니다. 달 자리에 하늘보다 밝은 구름이 걸쳐 있으면 그 부분은 구름이 달을 가립니다(`moon_painter.py`; 밝기 보정 전 그림을 살짝 흐려 종이 결을 구름으로 오인하지 않고, 달무리도 구름 위로는 번지지 않음. 달 자리 창의 약 75% 이상을 구름이 고르게 덮으면 밝은 하늘과 구분되지 않아 가리지 못하고, 반대로 창의 25% 넘게 훨씬 어두운 덩어리(산자락 등)가 걸치면 그 옆 맑은 하늘이 구름으로 읽혀 달이 옅어질 수 있습니다: `MOON_SKY_PERCENTILE`/`MOON_CLOUD_TOLERANCE`/`MOON_CLOUD_RANGE`). 구름·안개·비·눈·뇌우 날씨이거나 그믐이면 달을 그리지 않습니다. **비·뇌우**일 때는 가는 빗줄기를, **눈**일 때는 눈송이를 후처리로 화면 전체에 옅게 얹어 내리는 하늘로 보이게 합니다(`RAIN_STREAKS`/`RAIN_LEVEL`, `SNOW_FLAKES`/`SNOW_LEVEL`, 톤 압축 뒤에 그리므로 평균 밝기가 몇 포인트 올라갈 수 있음). 달 모양은 평균 삭망월로 계산해 실제와 하루 안팎의 오차가 있을 수 있습니다. iOS 는 배경이 어두우면 글씨를 흰색으로 표시하므로, 그림 평균 밝기가 상한(`MAX_MEAN_BRIGHTNESS`, 기본 120/255)을 넘으면 톤을 선형으로 압축해 어둡게 합니다. 검정은 최소 밝기(`MIN_BLACK_LEVEL`, 24)로 들어 올려 먹의 결이 새까맣게 뭉개지지 않게 합니다(달은 보정 뒤에 그리므로 밝게 유지). **낮**: 짙은 먹색. **밤**: 더 짙은 먹빛. weather-calendar 의 weather.ics(기상청 시간별 예보)에서 읽은 지금 시각의 날씨(맑음·구름많음·흐림·안개·비·눈·뇌우)와 계절이 프롬프트에 반영됩니다.
- **명승지**: 아래 목록 중 실행할 때마다 무작위로 고릅니다(자동·수동 모두). 직전 실행들이 쓴 명승지 최근 20곳(목록의 절반)은 피하므로, 낮/밤이나 수동 재실행에서도 겹치지 않습니다. 기록은 배포된 `latest.json` 의 `recent_spot_ids` 에 담겨 다음 실행이 읽어 갑니다(저장소 커밋 없음). 조회가 잠깐 실패하면(연결 오류, 서버 오류, 깨진 응답) 2초, 5초 뒤에 다시 시도합니다. 그래도 읽지 못하면 그 회차는 완전 무작위이고 기록은 그 회차의 명승지부터 새로 쌓입니다. 생성 시드도 실행마다 무작위이고 `latest.json` 의 `seed` 에 남습니다.
- 날씨 조회가 실패해도 날씨 없이 생성합니다. 생성이 끝내 실패하거나 명승지 파일(`data/spots.json`)을 읽지 못하면 이전 이미지를 그대로 두고, 디스코드 웹훅이 있으면 알립니다.

## 처음 설정

1. **저장소**: 이 폴더를 공개(public) GitHub 저장소로 올립니다.
2. **Cloudflare**: 무료 계정(카드 불필요)을 만들고 *계정 ID*와, Workers AI 권한이 있는 *API 토큰*을 발급합니다.
3. **GitHub Secrets** (Settings → Secrets and variables → Actions)
   - `CF_ACCOUNT_ID`, `CF_API_TOKEN` (필수)
   - `DISCORD_WEBHOOK_URL` (선택, 최종 실패 알림)
   - Variables 에 `WALLPAPER_MODEL` (선택, 기본값 `@cf/black-forest-labs/flux-2-klein-4b`)
4. **Pages**: Settings → Pages → Source 를 *GitHub Actions* 로 지정합니다.
5. **첫 실행**: Actions 탭 → wallpaper → *Run workflow* (slot: day). 성공하면
   `https://<사용자명>.github.io/<저장소명>/latest.jpg` 에서 이미지를 볼 수 있습니다.

> 첫 실행에서 꼭 확인할 것: (a) 이미지가 정상으로 받아지는지, (b) Cloudflare 대시보드의 Workers AI 사용량에서
> 한 장당 소모량이 무료 한도(하루 10,000 neurons) 대비 얼마인지. 응답 형식과 소모량은 공식 문서의 일부만
> 확인된 상태라 이 단계가 실측입니다. 한도는 매일 UTC 00:00(한국 09:00)에 초기화됩니다.

## 아이폰 단축어

1. 단축어 앱 → 새 단축어 → 이름 `AI 배경화면`
2. 액션을 순서대로 추가
   1. **현재 날짜** → **날짜 형식 지정** (사용자 지정: `yyyyMMddHHmm`)
   2. **텍스트**: `https://<사용자명>.github.io/<저장소명>/latest.jpg?t=` 뒤에 위 형식 지정 결과를 붙입니다. (`?t=` 는 캐시 방지용)
   3. **URL 콘텐츠 가져오기** (Get Contents of URL), 입력은 위 텍스트
   4. **배경화면 설정** (Set Wallpaper): 입력은 가져온 콘텐츠, 대상은 *잠금 화면과 홈 화면*,
      *미리 보기 보기*(Show Preview)와 *피사체 기준으로 자르기*(Crop to Subject)는 끕니다.
3. 자동화 탭 → 개인용 자동화 → *시간* → 매일 05:00 → 단축어 실행 → `AI 배경화면` → **즉시 실행** 으로 설정
4. 같은 방식으로 매일 17:00 자동화를 하나 더 만듭니다.

먼저 단축어를 수동으로 한 번 실행해 두 화면에 모두 적용되는지 확인하세요.

## 운영 메모

- 공개 저장소의 Actions 로그는 누구나 볼 수 있습니다. 코드는 URL·토큰·계정 ID를 로그에 남기지 않도록 작성되어 있습니다.
- 정시 실행은 GitHub `schedule` 이 아니라 **Home Assistant 가 `repository_dispatch` 로 호출**합니다.
  GitHub `schedule` 은 이 계정에서 3~7시간씩 늦어지는 것이 관찰되어 쓰지 않습니다(그래서 60일 비활동 자동
  중지 문제도 없습니다). 호출은 04:10(낮 그림), 16:10(밤 그림)이고 단축어는 05:00, 17:00 에 받아갑니다.
- 낮/밤은 호출 시각(한국 12시 이전이면 낮)으로 정해집니다. 수동 실행은 Actions 탭의 *Run workflow* 를 쓰세요.
- 호출이 빠지면(Home Assistant 가 꺼져 있었던 경우 등) 그 회차의 이미지는 갱신되지 않고 이전 이미지가 유지됩니다.

### Home Assistant 호출 설정

`configuration.yaml` 의 `rest_command` (이 저장소 전용 fine-grained 토큰을 따로 발급해 `secrets.yaml` 의 `github_wallpaper_token` 에 `Bearer <토큰>` 형태로 넣습니다. 저장소는 daily-wallpaper 하나만, 저장소 권한은 Contents 읽기/쓰기):

```yaml
rest_command:
  trigger_wallpaper_update:
    url: "https://api.github.com/repos/murianwind/daily-wallpaper/dispatches"
    method: POST
    headers:
      Authorization: !secret github_wallpaper_token
      Accept: "application/vnd.github.v3+json"
    payload: '{"event_type": "wallpaper-update"}'
    content_type: "application/json"
```

자동화에는 `time` 트리거(`04:10:00`, `16:10:00`)와 `rest_command.trigger_wallpaper_update` 동작을 추가합니다.

## 바꾸는 방법

| 바꾸고 싶은 것 | 위치 |
|---|---|
| 명승지 추가/삭제/묘사 수정 | `data/spots.json` (`id`는 중복 불가, `visual`은 영어 시각 묘사, 폭포가 주제인 장면은 `"waterfall": true` 를 추가하면 물줄기를 화면 가운데가 아닌 좌/우 3분의 1 지점(달의 반대쪽)에 두도록 프롬프트에 요청합니다). 최근 기록 반영 길이는 곳 수의 절반이라 자동으로 맞춰집니다 |
| 화풍, 계절·날씨·시간대 문구 | `src/wallpaper/prompt_builder.py` |
| 날씨 기준 지점(서울), 해상도, 모델, 재시도 횟수 | `src/wallpaper/config.py` |
| 생성 시각 | Home Assistant 자동화의 `time` 트리거 (워크플로에는 시각이 없음) |

FLUX 계열 모델은 "박연폭포" 같은 이름을 정확히 모를 수 있어서, 이름 대신 `visual` 의 영어 묘사로 장면을 그립니다.
결과는 실제 지형의 재현이 아니라 그 분위기의 산수화입니다. 묘사가 마음에 들지 않으면 `spots.json` 의 `visual` 만 고치면 됩니다.

## 개발

```
pip install -r requirements-dev.txt
python -m pytest          # BDD 시나리오 (tests/features/*.feature)
ruff check . && ruff format --check .
vulture src               # 데드코드 점검
```

PR 과 main 푸시마다 CI(`.github/workflows/ci.yml`)가 `lint`(ruff)와 `test`(pytest)를 돌리고, Dependabot 이 pip 의존성과 액션 버전을 주마다 확인합니다.

모듈은 각각 한 가지 책임만 가집니다: `spot_selector`(선택) · `weather`(날씨) · `prompt_builder`(프롬프트) ·
`cf_client`(생성·재시도) · `image_post`(후처리) · `composition`(구도 점수) · `notifier`(알림) · `main`(조립).

## 출처 표기

- 날씨 데이터: 기상청 단기예보(공공데이터포털)를 [weather-calendar](https://github.com/Murianwind/weather-calendar) 가 ics 로 만든 것을 읽어 옵니다. 읽지 못하면 날씨 없이 생성합니다.
- 이미지 생성: Cloudflare Workers AI, FLUX.2 [klein] (Black Forest Labs). 모델 약관은 Cloudflare 모델 페이지를 확인하세요.

## 명승지 목록

총 40곳 (낮/밤 하루 2곳씩 → 20일 주기)

| 명승지 | 지역 |
|---|---|
| 박연폭포 | 개성 |
| 총석정 | 통천 |
| 해금강 | 고성 |
| 만폭동 | 내금강 |
| 비로봉 | 금강산 |
| 삼부연 | 철원 |
| 구룡연 | 외금강 |
| 명경대 | 내금강 |
| 삼일포 | 고성 |
| 장안사 | 내금강 |
| 정양사 | 내금강 |
| 단발령 | 금강산 |
| 옥류동 | 외금강 |
| 만물상 | 외금강 |
| 상팔담 | 외금강 |
| 십이폭포 | 외금강 |
| 보덕암 | 내금강 |
| 시중대 | 통천 |
| 문암 | 고성 |
| 청간정 | 고성 |
| 낙산사 | 양양 |
| 경포대 | 강릉 |
| 죽서루 | 삼척 |
| 망양정 | 울진 |
| 월송정 | 울진 |
| 도담삼봉 | 단양 |
| 옥순봉 | 단양 |
| 구담봉 | 단양 |
| 사인암 | 단양 |
| 삼용추 | 포항 내연산 |
| 압구정 | 서울 한강변 |
| 인왕산 | 서울 |
| 북한산 | 서울 |
| 비선대 | 설악산 |
| 울산바위 | 설악산 |
| 마이산 | 진안 |
| 부용대 | 안동 |
| 월출산 | 영암 |
| 정방폭포 | 제주 |
| 성산일출봉 | 제주 |
