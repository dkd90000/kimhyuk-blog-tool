# AI 서치넷 (AI Search Net) — 키워드별 원페이지 자동발행 생성기

> AI 검색 그물망 시스템 · 서브도메인 원페이지 SEO·GEO 팩토리 엔진
> `/kimhyuk/` 허브(프로필 홈) + `/kimhyuk/guides/{slug}/` 독립 원페이지 + `sitemap.xml`·`llms.txt` 를 한 명령으로 찍어냅니다.

- 라이브(서버): https://3.35.184.209.sslip.io/kimhyuk/ · https://3.35.184.209.sslip.io/kimhyuk/guides/
- GitHub Pages: https://dkd90000.github.io/kimhyuk-blog-tool/kimhyuk/ · .../kimhyuk/guides/

## 폴더 구조

```
kimhyuk/
  index.html                 허브(프로필 홈) — 칼럼·가이드 탭 + 가이드 카드 (생성물)
  guides/index.html          칼럼·가이드 목록 — 카테고리 필터 (생성물)
  guides/{slug}/index.html   키워드별 원페이지 (생성물)
  assets/                    프로필 사진·OG·QR
  sitemap.xml · llms.txt     사이트 단위 사본 (생성물)
  tools/
    build_guide.py           ⚙️ 생성기 (build / new / publish / indexnow / check)
    deploy_live.py           라이브 서버(3.35.184.209.sslip.io) 동기화 + 검증 + IndexNow
    verify_pages.py          Playwright 검증(390×844 · 1440×900, 콘솔오류 0·가로넘침 0)
    hub_base.html            허브 원본 템플릿(프로필 홈) — {{BASE}} 치환됨
    content/{slug}.py        ✍️ 가이드 원고 (GUIDE = {...})
(저장소 루트)
  sitemap.xml · llms.txt     GitHub Pages 루트 사이트맵·LLM 요약 (생성물, 자동 갱신)
  e1d36e3c1443b1f4f1341ea77bd1f0f4.txt   IndexNow 키 파일 (GitHub Pages 호스트용)
```

## 하루 1개 원페이지 발행 — 3명령 루틴

```bash
# 1) 새 키워드 골격 생성 (핵심 키워드형: --type guide / VS 비교형: --type vs)
python3 kimhyuk/tools/build_guide.py new --keyword "강남 고깃집 창업 입지분석" --slug gangnam-gogi-changip --type guide

# 2) content/{slug}.py 안의 … 를 실제 데이터·표·체크리스트·FAQ 로 채운다

# 3) 검사 → 발행 (빌드 → git pull --rebase → commit/push → 라이브 동기화 → IndexNow)
python3 kimhyuk/tools/build_guide.py check
python3 kimhyuk/tools/build_guide.py publish --slug gangnam-gogi-changip
```

개별 명령:

| 명령 | 하는 일 |
|---|---|
| `build` | GitHub Pages 기준 전체 재빌드 (`/kimhyuk/` + guides + 루트 `sitemap.xml`·`llms.txt`·IndexNow 키 파일) |
| `build --live --out /tmp/kh` | 라이브 서버 기준(`https://3.35.184.209.sslip.io/kimhyuk/…`)으로 빌드 |
| `new --keyword … --slug … [--type guide\|vs]` | 새 가이드 원고 템플릿 생성 |
| `publish --slug …` | 빌드 → git push → 라이브 동기화 → IndexNow (옵션: `--no-git` `--no-live` `--no-indexnow`) |
| `indexnow [--base URL]` | IndexNow 수동 전송 (라이브 기본) |
| `check` | 콘텐츠 자체 점검 (title·description 길이, FAQ 3+, VS는 compare 블록 등) |
| `python3 kimhyuk/tools/deploy_live.py` | 서버 `/opt/lk-web/kimhyuk/` 교체 + 루트 `sitemap.xml`·`llms.txt` 병합 + HTTP 200 검증 + IndexNow |
| `python3 kimhyuk/tools/verify_pages.py <URL> --shots` | Playwright 검증(콘솔오류 0·실패요청 0·가로넘침 0·JSON-LD·UTM·체크박스) |

## 원고(`content/{slug}.py`) 가이드

```python
GUIDE = {
  "slug": "ai-sangkwon-bunseok",       # URL: /kimhyuk/guides/ai-sangkwon-bunseok/
  "type": "guide",                      # guide(핵심 키워드형) | vs(VS 비교형)
  "category": "AI 상권분석", "series": "상권분석 실전 가이드 ①",
  "keyword": "AI 상권분석",
  "title": "… | 김혁 원장",             # 고유 <title>
  "h1": "AI 상권분석, 무엇을 어떻게 봐야 할까",
  "description": "…",                    # meta description (150자 내외)
  "published": "2026-12-19", "modified": "2026-12-19", "read_min": 9, "order": 1,
  "tags": [...],
  "lead": "…",                          # 리드문
  "summary": ["…", "…"],               # 30초 요약(스니펫·AI 답변용, **굵게** 가능)
  "facts": [{"value": "1,683곳", "label": "…"}],   # 실측 팩트 카드 4개
  "blocks": [ {…} ],                    # 본문 블록
  "faq": [{"q": "…", "a": "…"}],        # FAQPage JSON-LD 와 화면 동일
  "sources": ["… — 출처·기준일"],
  "related": ["다른-slug"],
}
```

본문 블록 `"t"` 종류:

| t | 필드 | 용도 |
|---|---|---|
| `h2` / `h3` | `text` | 섹션 제목 (h2는 01·02… 번호 자동) |
| `p` | `text` | 문단 (`**굵게**` 지원) |
| `ul` / `ol` | `items` | 목록 |
| `table` | `caption`, `head`, `rows`, `note` | 데이터·실측 표 |
| `compare` | `caption`, `head`, `rows`, `note` | **VS 비교표** (VS형 필수 블록, 좌우 스크롤) |
| `callout` | `title`, `text` | 강조 박스 |
| `steps` | `items: [{t,d}]` | 단계 카드 (01·02…) |
| `check` | `title`, `items: [{t,d}]` | 인터랙티브 체크리스트(localStorage 저장) |

## 페이지에 자동으로 심기는 것

- `<title>`·`meta description`·keywords·author·robots·**canonical**·OG/Twitter 카드·favicon
- JSON-LD `@graph`: **`BlogPosting`(Article) + `WebPage` + `FAQPage` + `BreadcrumbList`**
  (허브: `WebSite`·`ProfilePage`·`Person`·`Organization`·`Event`·`FAQPage`·`ItemList`, 목록: `CollectionPage`·`ItemList`·`BreadcrumbList`)
- 상단 **탭 메뉴**(프로필 홈 / 칼럼·가이드 / 12/28 포럼 신청) + 브레드크럼 + 상·하단 **본진 CTA**
- 상단 CTA(온마클컴퍼니 특강·프로필 홈) + 하단 CTA 밴드(12/28 포럼·사마천 아카데미·프로필 홈) + 관련 가이드

## 이중 추적 (1순위 자체 UTM·비콘 + 선택 슬롯 GA4/GSC)

1. **기본 엔진 — 자체 UTM + AWS 서버 실시간 클릭·전환 비콘**
   - 모든 `a[data-cta]` 링크에 `?utm_source=sub&utm_medium=onepage&utm_campaign={slug}` 자동 부착
   - 페이지 로드(`view`)·CTA 클릭(`cta_click`)을 표준 비콘 엔드포인트로 전송:
     `POST https://3.35.184.209.sslip.io/searchnet/api/track`
     payload: `client_id="kimhyuk"`, `subdomain="kimhyuk"`, `slug`, `keyword`, `utm_campaign`, `event_type`(`view`|`cta_click`), `referrer`, `ts`, `utm_source`, `utm_medium`, `path`, `destination`
   - 이 엔드포인트는 「📊 원페이지 SEO·GEO 로그·UTM 관제 미니앱」이 운영하는 단일 공개 수신지입니다(이 저장소는 별도 서버를 두지 않습니다).
   - 관제 미니앱의 `px.js` 1줄 스니펫으로 전환하려면 실행 시 `KH_PX_SNIPPET=1` 을 주고 빌드하세요.
2. **선택 슬롯 — 설정값 1줄이면 즉시 활성화**
   - GA4: `KH_GA4_ID=G-XXXXXXXXXX python3 kimhyuk/tools/build_guide.py build` (또는 `build_guide.py` 상단 `GA4_ID` 상수)
   - GSC 소유확인: `KH_GSC_VERIFY=<토큰> … build` (또는 `GSC_VERIFY` 상수)
   - 값이 비어 있으면 HTML 주석 슬롯만 남습니다(콘솔 오류 0).

## 배포 메모

- GitHub Pages: `main` 브랜치 루트 → `https://dkd90000.github.io/kimhyuk-blog-tool/kimhyuk/`.
  같은 저장소의 `esg-home/` 등을 다른 작업이 동시에 푸시할 수 있으므로 **항상 `git pull --rebase` 후** 커밋·푸시합니다(`publish`가 자동 수행).
- 라이브 서버: `/opt/lk-web/kimhyuk/` (Caddy `handle_path /kimhyuk/*`), 루트 `/opt/lk-web/sitemap.xml`·`llms.txt`에 `/kimhyuk/` 항목을 병합(백업은 `/tmp/*.bak-kh-*`).
- IndexNow: 라이브 호스트 키 파일 `/opt/lk-web/e1d36e3c1443b1f4f1341ea77bd1f0f4.txt`, GitHub Pages 호스트 키 파일은 저장소 루트 `e1d36e3c1443b1f4f1341ea77bd1f0f4.txt`(`keyLocation` 지정).
