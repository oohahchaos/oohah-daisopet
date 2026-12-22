# oohah-daisopet — 다이소 멍냥템 품번 (주간 자동 빌드)

> 공개 사이트: **https://oohah-daisopet.pages.dev**
> Cloudflare Pages 프로젝트 `oohah-daisopet` · 주 1회 자동 빌드 · 자동 배포 · 서버 비용 0원(GitHub Actions 공개 저장소 무료 + Cloudflare Pages 무료)

아기 있는 집 기준으로 고른 다이소 강아지·고양이 장난감·용품(멍냥템) 280여 종을 골라 주는 카탈로그입니다.
품번·가격·매장 재고·진열 위치는 `site/_worker.js`(Cloudflare Pages advanced mode)가 다이소몰 공식 API를 중계해 실시간으로 보여 줍니다.

## 화면 구성 (2026-12-22 필터 개편)

1. **첫 화면 상시 고지 1줄** — `상품 설명에 적힌 표시만 옮긴 큐레이터 태그예요. 안전을 보증하지 않으니 실물 표기와 반려동물 상태를 확인하세요.`
2. **숏컷 3칩** — `보관 분리 권장만 보기` / `별도 주의 표시 없는 것만` / `⭐ 리뷰 많은 인기템 TOP 20`
3. **강아지 / 고양이 토글**
4. **행동 3단계 라벨** — ① `상품 설명상 별도 주의 표시 없음` · ② `보호자 감독하에 사용` · ③ `보관 분리 권장`
5. **목적 필터** — `전체` · `혼자 놀기(노즈워크)` · `이갈이` · `사냥놀이` · `털·위생 케어`. 강아지/고양이 토글별로 해당 종에 있는 목적만 보이고, 칩마다 현재 조건 기준 개수를 표시합니다(예: 강아지 이갈이 40 · 고양이 사냥놀이 30).
6. **가격대 필터** — 데이터에 있는 가격 그대로 `전체` · `1,000원` · `1,500원` · `2,000원` · `3,000원` · `5,000원`. 칩마다 현재 조건 기준 개수를 표시하고, 목적·종·검색과 교차로 실제 목록을 걸러냅니다.
7. **상품 카드** — 라벨 · 근거 한 줄 · 품번 복사 · 매장 재고(진열 위치) · 장바구니

- `⭐ 리뷰 많은 인기템 TOP 20`: `리뷰 100+ & 평점 4.5+` 게이트 후 현재 종·목적·가격 필터 안에서 리뷰순 상위 20개. 각 카드에 `대상: 종 · 목적` 표시.
- 2026-12-22: 의미 없던 `생애주기` 참고 안내 모드(칩·배지·상세 박스)는 화면에서 제거했습니다. `data/catalog.json`의 `life`·`classify_pet.py`의 생애주기 신호는 행동 3단계 라벨 계산에만 남아 있고 화면에는 나오지 않습니다.

## 자동 업데이트

| 항목 | 값 |
| --- | --- |
| 워크플로 | `.github/workflows/weekly-update.yml` (`weekly-update`) |
| 정기 실행 | 매주 일요일 07:00 KST · `cron: '0 22 * * 6'` (UTC 토요일 22:00) |
| 수동 실행 | GitHub Actions 탭 → weekly-update → Run workflow (`workflow_dispatch`) |
| 데이터 갱신 | `scripts/weekly_update.py` |
| 사이트 빌드 | `scripts/build_site.py` |
| 배포 | `npx wrangler pages deploy site --project-name=oohah-daisopet --branch=main` |
| Repo Secrets | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` |

### 주간 작업이 하는 일

1. 다이소몰 공식 검색 API(`www.daisomall.co.kr/ssn/search/SearchGoods`)를 반려동물 용품·완구 키워드로 조회합니다.
2. 아래 조건을 모두 만족하는 **신상품**만 새로 추가합니다.
   - `newPdYn = Y` (신상), 판매중(`soldOutYn != Y`), 대분류 `반려동물`
   - 소분류 `완구·미용케어·액세서리·배변위생·리빙용품·식기/급수기·야외용품` (의류는 기존 281종의 대표 26종만 선별해 둔 카테고리라 자동 추가에서 제외)
   - 가격 500~5,000원, 숫자 품번(대용량 박스 품번 `B…` 제외)
   - 기존 카탈로그에 없는 품번·이름, 사료·간식·영양제 등 식품 제외
3. 새 품목마다 다이소 CDN 사진을 받아 **140×140 WebP(q=50)** Base64 썸네일을 만들어 `data/thumbs.json`에 넣습니다.
4. 분류 규칙(`scripts/classify_pet.py`)으로 종·목적 태그·행동 3단계 라벨·팁을 붙입니다.
5. `data/catalog.json`을 갱신하고 `site/index.html`을 다시 빌드합니다(썸네일 Base64 내장, `_worker.js`는 그대로).
6. 변경이 있으면 커밋·푸시하고, 항상 Cloudflare Pages로 배포합니다.

## 파일 구조

```
.github/workflows/weekly-update.yml   주간 실행 워크플로
scripts/weekly_update.py              신상 수집·필터·썸네일·카탈로그 갱신
scripts/build_site.py                 data/catalog.json → site/index.html
scripts/classify_pet.py               종·목적·3단계 라벨 분류 규칙
data/catalog.json                     품목 데이터 (id·name·price·sp·tags·label·life·note·tip·rev·rate)
data/thumbs.json                      140×140 WebP Base64 썸네일 ({품번: base64})
templates/index.template.html         앱 HTML 템플릿 (__CATALOG_JSON__ 자리)
site/index.html                       빌드 결과 (배포 대상)
site/_worker.js                       다이소몰 공식 API 중계 worker (변경하지 않음)
site/ads.txt                          광고주 확인 파일
```

## 로컬 실행

```bash
pip install requests pillow
python3 scripts/weekly_update.py --dry-run   # 수집만 확인 (파일 변경 없음)
python3 scripts/weekly_update.py             # 갱신 + site/index.html 빌드
python3 scripts/build_site.py                # 카탈로그 JSON → HTML만 다시 빌드
```

## 참고

- `site/_worker.js`의 `/api/*` 경로는 다이소몰 공식 API(`SearchGoods`, `selStr`, `selStrPkupStck`, `selIntPdStDispInfo`)를 같은 도메인에서 중계합니다.
- `ads.txt`의 AdSense 게시자 ID는 아직 플레이스홀더입니다(광고 미설정).
- 라벨 규칙은 2026-12-19 피클·뮤즈(방글이)·메타 AI 3자 합의안 §6을 따르고, 화면 필터는 2026-12-22부터 목적·가격대만 씁니다(생애주기 참고 안내 모드 제거).
