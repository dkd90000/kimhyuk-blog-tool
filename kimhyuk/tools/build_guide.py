#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
김혁 원장 「키워드별 원페이지 SEO·GEO 자동 발행」 생성기
================================================================
- `/kimhyuk/` 허브(프로필 홈) 상단에 「칼럼·가이드」 탭을 붙이고,
- `/kimhyuk/guides/{slug}/` 독립 URL 원페이지를 1명령으로 찍어내며,
- `sitemap.xml` · `llms.txt` 를 자동 갱신합니다.

사용 예 (저장소 루트에서):
  python3 kimhyuk/tools/build_guide.py build                 # GitHub Pages 기준 전체 재빌드
  python3 kimhyuk/tools/build_guide.py build --live --out /tmp/kh-live   # 라이브 서버 기준 빌드
  python3 kimhyuk/tools/build_guide.py new --keyword "강남 고깃집 창업 입지분석" --slug gangnam-gogi-changup
  python3 kimhyuk/tools/build_guide.py publish --slug <slug>  # 빌드 → git push → 라이브 동기화 → IndexNow
  python3 kimhyuk/tools/build_guide.py indexnow               # IndexNow 수동 전송
  python3 kimhyuk/tools/build_guide.py check                  # 산출물 자체 점검(HTTP 아님)

콘텐츠 파일: kimhyuk/tools/content/{slug}.py 안에 GUIDE = {...} 하나.
표준 템플릿 키워드 유형: guide(핵심 키워드형) / vs(VS 비교형).
"""
import argparse
import datetime
import glob
import html
import importlib.util
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)              # <repo>/kimhyuk
ROOT = os.path.dirname(SITE)              # 저장소 루트
CONTENT = os.path.join(HERE, "content")
HUB_BASE = os.path.join(HERE, "hub_base.html")

GH_BASE = "https://dkd90000.github.io/kimhyuk-blog-tool/kimhyuk/"
LIVE_BASE = "https://3.35.184.209.sslip.io/kimhyuk/"
INDEXNOW_KEY = "e1d36e3c1443b1f4f1341ea77bd1f0f4"
FORUM_URL = "https://onmacle.liveklass.com/classes/328152"
ACADEMY_URL = "https://3.35.184.209.sslip.io/demo/academy/"
TODAY = "2026-12-19"
BRAND = "AI 서치넷 (AI Search Net)"

# ── 이중 추적 구조 ───────────────────────────────────────────────────────
# 1순위 기본 엔진: 자체 UTM 자동 부착 + AWS 서버 실시간 클릭·전환 비콘 API
# 공개 수신지: 「📊 원페이지 SEO·GEO 로그·UTM 관제 미니앱」이 구축한 단일 표준 엔드포인트
TRACK_API = "https://3.35.184.209.sslip.io/searchnet/api/track"
TRACK_CLIENT = "kimhyuk"
TRACK_SUBDOMAIN = "kimhyuk"
INLINE_TRACK = os.environ.get("KH_INLINE_TRACK", "") == "1"   # 1이면 px.js 대신 내장 스크립트로 직접 전송
# 선택 슬롯(1줄 설정으로 즉시 활성화):
GA4_ID = os.environ.get("KH_GA4_ID", "")            # 예: "G-XXXXXXXXXX"
GSC_VERIFY = os.environ.get("KH_GSC_VERIFY", "")      # GSC HTML 메타 content 토큰

# GitHub Pages 루트 사이트맵에 함께 넣는 다른 공개 사이트(우선순위)
OTHER_SITES = [
    ("esg-home/", 0.7),
    ("esg-hub/", 0.5),
    ("yeolmunjip/", 0.7),
    ("yeolmunjip-franchise/", 0.7),
    ("studio/", 0.3),
    ("holo/", 0.2),
]


# ─────────────────────────────── 공통 유틸 ───────────────────────────────
def esc(t):
    return html.escape(str(t), quote=False)


def inline(t):
    """**굵게** 만 허용하는 안전 인라인 렌더."""
    s = esc(t)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def plain(t):
    return re.sub(r"\*\*", "", str(t))


def slug_ok(slug):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug or ""))


def head_slots():
    """GA4 Measurement ID · GSC 소유확인 메타 — 설정값 1줄이면 활성화되는 선택 슬롯."""
    lines = []
    if GSC_VERIFY:
        lines.append('<meta name="google-site-verification" content="%s">' % esc(GSC_VERIFY))
    else:
        lines.append('<!-- [선택 슬롯] GSC 소유확인: kimhyuk/tools/build_guide.py 의 GSC_VERIFY(또는 환경변수 KH_GSC_VERIFY)에 토큰을 넣으면 <meta name="google-site-verification"> 가 여기에 자동 삽입됩니다. -->')
    if GA4_ID:
        lines.append('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>' % esc(GA4_ID))
        lines.append('<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag("js",new Date());gtag("config","%s");</script>' % esc(GA4_ID))
    else:
        lines.append('<!-- [선택 슬롯] GA4: kimhyuk/tools/build_guide.py 의 GA4_ID(또는 환경변수 KH_GA4_ID)에 "G-..." 를 넣으면 GA4 가 여기에 자동 삽입됩니다. -->')
    return "\n".join(lines)


TRACK_JS = r"""
(function(){
  var API="__API__";
  var CLIENT="__CLIENT__";
  var SUB="__SUB__";
  var SLUG="__SLUG__";
  var KEYWORD="__KEYWORD__";
  var GA4="__GA4__";
  var UTM_QS="utm_source=sub&utm_medium=onepage&utm_campaign="+encodeURIComponent(SLUG);
  function send(ev, extra){
    var p={
      client_id: CLIENT, subdomain: SUB, slug: SLUG, keyword: KEYWORD,
      utm_campaign: SLUG, event_type: ev, referrer: document.referrer||'',
      ts: new Date().toISOString(), utm_source: 'sub', utm_medium: 'onepage', path: location.pathname
    };
    try{
      var q=new URLSearchParams(location.search);
      if(q.get('utm_campaign')) p.utm_campaign=q.get('utm_campaign');
      if(q.get('utm_source')) p.utm_source=q.get('utm_source');
      if(q.get('utm_medium')) p.utm_medium=q.get('utm_medium');
    }catch(e){}
    if(extra){ for(var k in extra){ p[k]=extra[k]; } }
    try{
      var body=JSON.stringify(p);
      if(navigator.sendBeacon){ navigator.sendBeacon(API, new Blob([body],{type:'text/plain;charset=UTF-8'})); }
      else if(window.fetch){ fetch(API,{method:'POST',keepalive:true,headers:{'Content-Type':'text/plain;charset=UTF-8'},body:body}).catch(function(){}); }
    }catch(e){}
    if(GA4 && typeof window.gtag==='function'){ try{ window.gtag('event', ev, {campaign:SLUG, cta:(extra&&extra.destination)||''}); }catch(e){} }
  }
  var links=document.querySelectorAll('a[data-cta]');
  Array.prototype.forEach.call(links, function(a){
    try{
      var u=new URL(a.getAttribute('href'), location.href);
      var q=new URLSearchParams(u.search);
      q.set('utm_source','sub'); q.set('utm_medium','onepage'); q.set('utm_campaign',SLUG);
      u.search=q.toString();
      a.setAttribute('href', u.toString());
    }catch(e){}
    a.addEventListener('click', function(){
      send('cta_click', {destination: a.getAttribute('data-cta')||a.getAttribute('href')||''});
    });
  });
  send('view', {});
})();
"""


def track_js(slug, keyword="", destination=""):
    """표준 1줄 추적 스니펫(기본) — AI 서치넷 통합 관제센터 px.js.
    KH_INLINE_TRACK=1 이면 px.js 없이 같은 표준 payload 를 내장 스크립트로 직접 전송."""
    if not INLINE_TRACK:
        ga = (' data-ga4="%s"' % esc(GA4_ID)) if GA4_ID else ''
        return ('<script src="https://3.35.184.209.sslip.io/searchnet/px.js" data-client="%s" data-subdomain="%s" '
                'data-slug="%s" data-keyword="%s" data-destination="%s"%s defer></script>'
                % (TRACK_CLIENT, TRACK_SUBDOMAIN, esc(slug), esc(keyword), esc(destination), ga))
    code = (TRACK_JS.replace("__API__", TRACK_API).replace("__CLIENT__", TRACK_CLIENT)
            .replace("__SUB__", TRACK_SUBDOMAIN).replace("__SLUG__", slug)
            .replace("__KEYWORD__", keyword.replace("\\", "\\\\").replace('"', '\\"'))
            .replace("__GA4__", GA4_ID))
    return "<script>" + code + "</script>"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def load_guides():
    guides = []
    for path in sorted(glob.glob(os.path.join(CONTENT, "*.py"))):
        name = "khguide_" + os.path.splitext(os.path.basename(path))[0].replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        g = getattr(mod, "GUIDE", None)
        if not isinstance(g, dict):
            raise SystemExit("GUIDE dict 없음: " + path)
        g = dict(g)
        g.setdefault("type", "guide")
        g.setdefault("tags", [])
        g.setdefault("published", TODAY)
        g.setdefault("modified", g["published"])
        g.setdefault("read_min", 8)
        g.setdefault("series", "상권분석 실전 가이드")
        g.setdefault("faq", [])
        g.setdefault("sources", [])
        g.setdefault("related", [])
        g.setdefault("summary", [])
        g.setdefault("facts", [])
        g.setdefault("blocks", [])
        if not slug_ok(g.get("slug", "")):
            raise SystemExit("slug 형식 오류(소문자·숫자·-): " + str(g.get("slug")))
        guides.append(g)
    # 최신 발행이 위로
    guides.sort(key=lambda x: (x.get("order", 999), _neg_date(x.get("published", TODAY)), x["slug"]))
    return guides


def _neg_date(d):
    return -int(d.replace("-", ""))


def guide_by_slug(guides, slug):
    for g in guides:
        if g["slug"] == slug:
            return g
    return None


def human_date(d):
    try:
        y, m, dd = d.split("-")
        return f"{y}.{int(m)}.{int(dd)}"
    except Exception:
        return d


def count_chars(g):
    buf = []

    def walk(x):
        if isinstance(x, str):
            buf.append(plain(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    for k in ("title", "h1", "lead", "summary", "facts", "blocks", "faq", "sources", "description"):
        walk(g.get(k))
    text = " ".join(buf)
    return len(re.sub(r"\s", "", text))


# ─────────────────────────────── 본문 블록 렌더 ───────────────────────────────
def render_table(b):
    caption = b.get("caption", "")
    head = b.get("head", [])
    rows = b.get("rows", [])
    note = b.get("note", "")
    cls = "tscroll cmp" if b.get("t") == "compare" else "tscroll"
    out = ['<div class="tablebox">']
    if caption:
        out.append('  <p class="tcap">%s</p>' % inline(caption))
    out.append('  <div class="%s"><table>' % cls)
    if head:
        out.append("    <thead><tr>" + "".join("<th>%s</th>" % inline(h) for h in head) + "</tr></thead>")
    out.append("    <tbody>")
    for r in rows:
        out.append("      <tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
    out.append("    </tbody>")
    out.append("  </table></div>")
    out.append('  <p class="tswipe" aria-hidden="true">표가 길면 좌우로 밀어서 보세요 →</p>')
    if note:
        out.append('  <p class="tnote">%s</p>' % inline(note))
    out.append("</div>")
    return "\n".join(out)


def render_blocks(blocks, slug):
    out = []
    h2n = 0
    for b in blocks:
        t = b.get("t", "p")
        if t == "p":
            out.append("<p>%s</p>" % inline(b["text"]))
        elif t == "h3":
            out.append("<h3>%s</h3>" % inline(b["text"]))
        elif t == "h2":
            h2n += 1
            out.append('<h2 id="sec-%d"><span class="sn" aria-hidden="true">%02d</span>%s</h2>'
                       % (h2n, h2n, inline(b["text"])))
        elif t == "ul":
            out.append("<ul>" + "".join("<li>%s</li>" % inline(x) for x in b["items"]) + "</ul>")
        elif t == "ol":
            out.append("<ol>" + "".join("<li>%s</li>" % inline(x) for x in b["items"]) + "</ol>")
        elif t in ("table", "compare"):
            out.append(render_table(b))
        elif t == "callout":
            out.append('<div class="callout"><b>%s</b><p>%s</p></div>'
                       % (inline(b.get("title", "")), inline(b.get("text", ""))))
        elif t == "steps":
            out.append('<div class="steps">')
            for i, it in enumerate(b.get("items", []), 1):
                n = it.get("n") or ("%02d" % i)
                out.append('<div class="step"><span class="sd" aria-hidden="true">%s</span><div><b>%s</b><span>%s</span></div></div>'
                           % (esc(n), inline(it["t"]), inline(it.get("d", ""))))
            out.append("</div>")
        elif t == "check":
            items = b.get("items", [])
            out.append('<div class="checklist" data-slug="%s">' % esc(slug))
            if b.get("title"):
                out.append('<p class="cl-title">%s</p>' % inline(b["title"]))
            for i, it in enumerate(items):
                if isinstance(it, str):
                    it = {"t": it, "d": ""}
                out.append(
                    '<label class="ck"><input type="checkbox" data-i="%d">'
                    '<span class="ckt"><b>%s</b>%s</span></label>'
                    % (i, inline(it["t"]), ("<span>%s</span>" % inline(it["d"])) if it.get("d") else "")
                )
            out.append('<p class="cl-prog" aria-live="polite"></p>')
            out.append("</div>")
        else:
            raise SystemExit("알 수 없는 블록 타입: " + str(t))
    return "\n".join(out)


# ─────────────────────────────── 공통 CSS ───────────────────────────────
GUIDE_CSS = r"""
  :root{
    --cream:#FBF4E6; --paper:#FFFDF7; --charcoal:#1E1B18; --ink:#2B2620; --muted:#5E564B;
    --gold:#B8892F; --gold-deep:#7E5A12; --gold-soft:#F6E7C6; --line:#E3D5BC; --white:#FFFFFF;
    --font:"Pretendard","Pretendard Variable",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","Roboto",sans-serif;
    --r:20px; --wrap:1080px;
  }
  *{box-sizing:border-box}
  html{-webkit-text-size-adjust:100%; scroll-behavior:smooth}
  body{margin:0; background:var(--cream); color:var(--charcoal); font-family:var(--font); line-height:1.6; letter-spacing:-.02em; -webkit-font-smoothing:antialiased; word-break:keep-all; overflow-wrap:anywhere}
  img{display:block; max-width:100%; height:auto}
  a{color:inherit}
  ::selection{background:var(--gold); color:var(--white)}
  .wrap{max-width:var(--wrap); margin:0 auto; padding:0 20px}
  .skip{position:absolute; left:-9999px; top:0; background:var(--charcoal); color:var(--cream); padding:10px 14px; z-index:99}
  .skip:focus{left:12px; top:12px}
  a:focus-visible, summary:focus-visible, button:focus-visible, input:focus-visible{outline:3px solid var(--gold); outline-offset:3px; border-radius:8px}

  /* top bar */
  .top{position:sticky; top:0; z-index:50; background:rgba(251,244,230,.96); backdrop-filter:blur(8px); border-bottom:2px solid var(--charcoal)}
  .top-in{max-width:var(--wrap); margin:0 auto; padding:12px 20px; display:flex; align-items:center; justify-content:space-between; gap:14px}
  .brand{display:flex; align-items:baseline; gap:8px; text-decoration:none; font-weight:900; font-size:19px; letter-spacing:-.04em; white-space:nowrap}
  .brand span{font-size:11px; font-weight:800; letter-spacing:.12em; color:var(--gold-deep)}
  .top-nav{display:flex; gap:4px; overflow-x:auto; scrollbar-width:none}
  .top-nav::-webkit-scrollbar{display:none}
  .top-nav a{flex:0 0 auto; text-decoration:none; font-size:13.5px; font-weight:800; padding:8px 11px; border-radius:99px}
  .top-nav a:hover{background:var(--charcoal); color:var(--cream)}

  /* 탭 메뉴 */
  .tabs{background:var(--charcoal); border-top:2px solid var(--charcoal)}
  .tabs-in{display:flex; gap:6px; overflow-x:auto; padding:8px 20px 0; scrollbar-width:none}
  .tabs-in::-webkit-scrollbar{display:none}
  .tab{flex:0 0 auto; text-decoration:none; font-size:15px; font-weight:900; padding:12px 16px 13px; border-radius:12px 12px 0 0; color:#E9E0CE; letter-spacing:-.02em; white-space:nowrap}
  .tab:hover{background:rgba(255,255,255,.12); color:#fff}
  .tab.active{background:var(--cream); color:var(--charcoal)}
  .tab b{display:inline-block; margin-left:5px; font-size:12px; background:var(--gold); color:var(--charcoal); border-radius:99px; padding:1px 8px; vertical-align:2px}
  .tab-cta{margin-left:auto; color:#E9C877}
  .tab-cta:hover{background:var(--gold); color:var(--charcoal)}

  main{display:block}
  .g-wrap{max-width:880px; margin:0 auto; padding:0 20px}
  .crumb{padding:18px 0 0; font-size:13.5px; font-weight:800; color:var(--muted)}
  .crumb a{text-decoration:none; color:var(--gold-deep)}
  .crumb a:hover{text-decoration:underline}
  .crumb .sep{margin:0 6px; color:var(--gold)}

  .g-hero{padding:22px 0 8px}
  .eyebrow{margin:0 0 10px; font-size:12px; font-weight:900; letter-spacing:.18em; color:var(--gold-deep)}
  h1{margin:0; font-size:clamp(34px,6.4vw,58px); line-height:1.14; letter-spacing:-.055em; font-weight:900}
  .g-lead{margin:18px 0 0; font-size:clamp(17px,2.6vw,21px); font-weight:700; line-height:1.6; color:var(--ink)}
  .g-meta{margin:16px 0 0; font-size:14px; font-weight:800; color:var(--muted)}
  .g-tags{list-style:none; display:flex; flex-wrap:wrap; gap:6px; padding:0; margin:14px 0 0}
  .g-tags li{font-size:12.5px; font-weight:800; padding:6px 10px; border:1.5px solid var(--line); border-radius:99px; background:var(--paper); color:var(--gold-deep)}

  .cta-row{display:flex; flex-wrap:wrap; gap:10px; margin-top:18px}
  .btn{display:inline-flex; align-items:center; gap:8px; text-decoration:none; font-weight:900; font-size:16px; padding:15px 20px; border-radius:14px; border:2px solid var(--charcoal); min-height:52px; line-height:1.25}
  .btn span{font-size:13px; color:var(--gold-deep); font-weight:900}
  .btn-solid{background:var(--charcoal); color:var(--cream)}
  .btn-solid span{color:#E9C877}
  .btn-solid:hover{background:#000}
  .btn-ghost{background:var(--paper)}
  .btn-ghost:hover{background:var(--gold-soft)}
  .btn-gold{background:var(--gold); color:var(--charcoal); border-color:var(--gold)}
  .btn-gold:hover{background:#D8A93F}
  .btn-light{background:transparent; color:var(--cream); border-color:rgba(255,255,255,.55)}
  .btn-light:hover{background:rgba(255,255,255,.12)}

  .answer{margin:26px 0 0; background:var(--charcoal); color:var(--cream); border-top:6px solid var(--gold); border-bottom:6px solid var(--gold); border-radius:18px; padding:22px 22px 20px}
  .answer h2{margin:0 0 10px; font-size:clamp(20px,3.2vw,26px); font-weight:900; color:#E9C877; letter-spacing:-.04em}
  .answer ul{margin:0; padding:0 0 0 20px; display:grid; gap:8px; font-size:15.5px; font-weight:600; line-height:1.6}
  .answer li::marker{color:#E9C877}
  .answer strong{color:#FFF8E6}

  .facts-grid{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:22px 0 0}
  .fact{background:var(--paper); border:2px solid var(--line); border-top:6px solid var(--gold); border-radius:14px; padding:14px 14px 12px}
  .fact b{display:block; font-size:clamp(22px,3.4vw,30px); font-weight:900; letter-spacing:-.04em; line-height:1.12}
  .fact span{display:block; margin-top:6px; font-size:12.5px; font-weight:700; color:var(--muted); line-height:1.45}

  article h2{margin:46px 0 0; font-size:clamp(25px,4.4vw,36px); font-weight:900; letter-spacing:-.05em; line-height:1.22; scroll-margin-top:118px}
  article h2 .sn{display:inline-block; margin-right:10px; font-size:.55em; vertical-align:.32em; color:var(--gold-deep); letter-spacing:0}
  article h3{margin:26px 0 0; font-size:clamp(19px,2.8vw,23px); font-weight:900; letter-spacing:-.03em}
  article p{margin:14px 0 0; font-size:17px; font-weight:500; line-height:1.8; color:var(--ink)}
  article p strong, article li strong{font-weight:900; color:var(--charcoal)}
  article ul, article ol{margin:12px 0 0; padding:0 0 0 22px; display:grid; gap:8px; font-size:16.5px; line-height:1.7; font-weight:500}

  .tablebox{margin:18px 0 0}
  .tablebox .tcap{margin:0 0 6px; font-size:14px; font-weight:900; color:var(--gold-deep)}
  .tscroll{overflow-x:auto; -webkit-overflow-scrolling:touch; border:2px solid var(--charcoal); border-radius:14px; background:var(--paper)}
  .tscroll table{border-collapse:collapse; width:100%; min-width:640px; font-size:14.5px; line-height:1.55}
  .tscroll.cmp table{min-width:760px}
  .tscroll th{background:var(--charcoal); color:#FFF8E6; font-weight:900; text-align:left; padding:11px 12px; font-size:13.5px}
  .tscroll td{padding:10px 12px; border-top:1px solid var(--line); vertical-align:top; font-weight:600}
  .tscroll tbody tr:nth-child(even) td{background:#FBF6EA}
  .tscroll td:first-child{font-weight:900; color:var(--charcoal)}
  .tnote{margin:6px 0 0; font-size:12.5px; font-weight:600; color:var(--muted); line-height:1.5}
  .tswipe{display:none; margin:4px 0 0; font-size:12px; font-weight:800; color:var(--gold-deep)}
  @media (max-width:760px){ .tswipe{display:block} }

  .callout{margin:18px 0 0; background:var(--gold-soft); border-left:8px solid var(--gold); border-radius:0 14px 14px 0; padding:16px 18px}
  .callout b{display:block; font-size:15px; font-weight:900; color:var(--gold-deep); letter-spacing:-.02em}
  .callout p{margin:6px 0 0; font-size:16px; font-weight:700; line-height:1.65; color:var(--charcoal)}

  .steps{margin:16px 0 0; display:grid; gap:10px}
  .step{display:grid; grid-template-columns:auto minmax(0,1fr); gap:12px; background:var(--paper); border:2px solid var(--line); border-radius:14px; padding:14px 16px}
  .step .sd{width:36px; height:36px; display:grid; place-items:center; border-radius:10px; background:var(--charcoal); color:#E9C877; font-weight:900; font-size:14px}
  .step b{display:block; font-size:17px; font-weight:900; letter-spacing:-.02em}
  .step span.d{display:block; margin-top:3px; font-size:14.5px; font-weight:600; color:var(--muted); line-height:1.55}

  .checklist{margin:16px 0 0; display:grid; gap:8px}
  .checklist .cl-title{margin:0 0 2px; font-size:14px; font-weight:900; color:var(--gold-deep)}
  .checklist .ck{display:grid; grid-template-columns:auto minmax(0,1fr); gap:12px; align-items:start; background:var(--paper); border:2px solid var(--line); border-radius:14px; padding:13px 15px; cursor:pointer}
  .checklist input{appearance:none; -webkit-appearance:none; width:26px; height:26px; margin:2px 0 0; border:2.5px solid var(--charcoal); border-radius:8px; background:#fff; display:grid; place-items:center; cursor:pointer}
  .checklist input:checked{background:var(--charcoal)}
  .checklist input:checked::after{content:"\2713"; color:#E9C877; font-weight:900; font-size:17px; line-height:1}
  .checklist .ck:has(input:checked){background:#F3EAD6; border-color:var(--gold)}
  .checklist .ckt b{display:block; font-size:16.5px; font-weight:900; letter-spacing:-.02em}
  .checklist .ckt span{display:block; margin-top:2px; font-size:14.5px; font-weight:600; color:var(--muted); line-height:1.55}
  .cl-prog{margin:4px 0 0; font-size:13px; font-weight:800; color:var(--gold-deep)}

  .faq details{background:var(--paper); border:2px solid var(--line); border-radius:14px; margin-bottom:10px; overflow:hidden}
  .faq details[open]{border-color:var(--gold)}
  .faq summary{cursor:pointer; list-style:none; padding:17px 54px 17px 18px; font-size:clamp(16px,2.5vw,19px); font-weight:900; position:relative; letter-spacing:-.03em}
  .faq summary::-webkit-details-marker{display:none}
  .faq summary::after{content:"+"; position:absolute; right:18px; top:50%; transform:translateY(-50%); font-size:24px; font-weight:900; color:var(--gold-deep); line-height:1}
  .faq details[open] summary::after{content:"\2013"}
  .faq details p{margin:0; padding:0 18px 18px; font-size:15px; font-weight:600; line-height:1.65; color:var(--ink)}

  .sources{margin:34px 0 0}
  .sources h2{margin:0; font-size:clamp(19px,2.8vw,23px)}
  .sources ul{margin:10px 0 0; padding:0 0 0 20px; display:grid; gap:5px; font-size:13.5px; font-weight:600; color:var(--muted); line-height:1.55}

  .author{margin:34px 0 0; display:grid; grid-template-columns:96px minmax(0,1fr); gap:16px; background:var(--paper); border:2px solid var(--charcoal); border-radius:16px; padding:16px; align-items:center}
  .author img{width:96px; height:96px; object-fit:cover; border-radius:12px; border:2px solid var(--charcoal)}
  .author b{display:block; font-size:19px; font-weight:900}
  .author p{margin:4px 0 0; font-size:14px; font-weight:600; color:var(--muted); line-height:1.55}
  .author .lnk{margin-top:8px; font-size:13.5px; font-weight:900; color:var(--gold-deep)}

  .related{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin:14px 0 0}
  .rel{display:block; text-decoration:none; background:var(--paper); border:2px solid var(--line); border-left:8px solid var(--gold); border-radius:14px; padding:14px 16px}
  .rel:hover{border-color:var(--charcoal); box-shadow:0 8px 0 -6px var(--gold-soft)}
  .rel small{display:block; font-size:11.5px; font-weight:900; letter-spacing:.1em; color:var(--gold-deep)}
  .rel b{display:block; margin-top:4px; font-size:17px; font-weight:900; letter-spacing:-.02em}
  .rel span{display:block; margin-top:4px; font-size:13px; font-weight:600; color:var(--muted)}

  .cta-band{margin:40px 0 0; background:var(--charcoal); color:var(--cream); border-top:6px solid var(--gold); border-bottom:6px solid var(--gold); padding:30px 0 34px}
  .cta-band .eyebrow{color:#E9C877}
  .cta-band h2{margin:0; font-size:clamp(24px,4.4vw,36px); font-weight:900; letter-spacing:-.05em; line-height:1.18; color:#FFF8E6}
  .cta-band p{margin:10px 0 0; font-size:15.5px; font-weight:600; color:#D8CEBD; line-height:1.6}

  .foot{margin-top:44px; background:var(--paper); border-top:2px solid var(--charcoal); padding:26px 0 36px}
  .foot p{margin:0 0 6px; font-size:13px; font-weight:600; color:var(--muted); line-height:1.6}
  .foot p b{color:var(--charcoal)}
  .foot a{color:var(--gold-deep); text-decoration:none; font-weight:800}

  .chiprow{display:flex; flex-wrap:wrap; gap:8px; margin:18px 0 0}
  .chip{appearance:none; border:2px solid var(--charcoal); background:var(--paper); color:var(--charcoal); border-radius:99px; padding:9px 14px; font:inherit; font-size:13.5px; font-weight:900; cursor:pointer}
  .chip[aria-pressed="true"]{background:var(--charcoal); color:var(--cream)}
  .glist{display:grid; gap:12px; margin:18px 0 0}
  .gitem{display:block; text-decoration:none; background:var(--paper); border:2px solid var(--line); border-left:8px solid var(--gold); border-radius:16px; padding:18px 18px 16px}
  .gitem:hover{border-color:var(--charcoal); box-shadow:0 8px 0 -6px var(--gold-soft)}
  .gitem .gc{font-size:12px; font-weight:900; letter-spacing:.1em; color:var(--gold-deep)}
  .gitem b{display:block; margin-top:5px; font-size:clamp(20px,3vw,26px); font-weight:900; letter-spacing:-.04em; line-height:1.25}
  .gitem p{margin:8px 0 0; font-size:14.5px; font-weight:600; color:var(--muted); line-height:1.55}
  .gitem .gm{display:inline-block; margin-top:10px; font-size:13.5px; font-weight:900; color:var(--gold-deep)}
  .gitem[hidden]{display:none}

  @media (max-width:900px){ .facts-grid{grid-template-columns:repeat(2,minmax(0,1fr))} }
  @media (max-width:700px){ .related{grid-template-columns:1fr} .brand span{display:none} .tab-cta{margin-left:0} }
  @media (max-width:520px){ .author{grid-template-columns:64px minmax(0,1fr)} .author img{width:64px; height:64px} }
  @media (prefers-reduced-motion: reduce){ html{scroll-behavior:auto} }
"""

ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%231E1B18'/%3E%3Ctext x='32' y='45' font-size='34' font-weight='900' font-family='sans-serif' fill='%23D8B25E' text-anchor='middle'%3E%ED%98%81%3C/text%3E%3C/svg%3E")

CHECK_JS = r"""
(function(){
  var root=document.querySelector('.checklist');
  if(!root) return;
  var key='kh.check.'+(root.getAttribute('data-slug')||'guide');
  var boxes=Array.prototype.slice.call(root.querySelectorAll('input[type=checkbox]'));
  var prog=root.querySelector('.cl-prog');
  var saved={};
  try{ saved=JSON.parse(localStorage.getItem(key)||'{}')||{}; }catch(e){}
  function upd(){
    var n=0;
    boxes.forEach(function(b){
      var i=b.getAttribute('data-i');
      if(b.checked){ n++; saved[i]=1; } else { delete saved[i]; }
    });
    if(prog) prog.textContent='\uCCB4\uD06C '+n+' / '+boxes.length;
    try{ localStorage.setItem(key, JSON.stringify(saved)); }catch(e){}
  }
  boxes.forEach(function(b){
    if(saved[b.getAttribute('data-i')]) b.checked=true;
    b.addEventListener('change', upd);
  });
  upd();
})();
"""


# ─────────────────────────────── 페이지 템플릿 ───────────────────────────────
def top_bar(depth, active, count, base):
    """depth: 사이트 루트(/kimhyuk/)까지의 상대 깊이. guide 페이지=2, guides index=1"""
    up = "../" * depth if depth else ""
    hub = up or "./"
    guides = (up + "guides/") if depth >= 1 else "guides/"
    return f'''<a class="skip" href="#main">본문 바로가기</a>

<header class="top">
  <div class="top-in">
    <a class="brand" href="{hub}">김혁 원장 <span>AI 상권분석 · 상권분석 가이드</span></a>
    <nav class="top-nav" aria-label="사이트 이동">
      <a href="{guides}">칼럼·가이드</a>
      <a href="{hub}#channels">채널</a>
      <a href="{hub}#forum">12/28 포럼</a>
      <a href="{hub}#about">소개</a>
    </nav>
  </div>
  <nav class="tabs" aria-label="탭 메뉴">
    <div class="wrap tabs-in">
      <a class="tab{' active' if active == 'hub' else ''}" href="{hub}"{' aria-current="page"' if active == 'hub' else ''}>프로필 홈</a>
      <a class="tab{' active' if active == 'guides' else ''}" href="{guides}"{' aria-current="page"' if active == 'guides' else ''}>칼럼·가이드 <b>{count}</b></a>
      <a class="tab tab-cta" href="{FORUM_URL}" target="_blank" rel="noopener">12/28 포럼 신청 →</a>
    </div>
  </nav>
</header>'''


def footer(depth):
    up = "../" * depth if depth else ""
    hub = up or "./"
    guides = (up + "guides/") if depth >= 1 else "guides/"
    return f'''<footer class="foot">
  <div class="wrap">
    <p><b>김혁 원장 · 대한창업상권연구원</b> · 사업자등록번호 105-08-55994 · 대표 김혁<br>
    서울특별시 강남구 테헤란로 427, 14층 119호 (삼성동, 위워크타워) · 대표전화 02-516-5900 · 문의 010-6800-0000</p>
    <p>© 2026 김혁 원장 · 대한창업상권연구원. All rights reserved. · <a href="{hub}">프로필 홈</a> · <a href="{guides}">칼럼·가이드 전체</a><br>
    이 페이지는 {BRAND} 원페이지 엔진으로 생성·발행했습니다.</p>
  </div>
</footer>'''


def render_guide(g, guides, base):
    slug = g["slug"]
    page_url = base + "guides/" + slug + "/"
    title = g["title"]
    desc = g["description"]
    keywords = ", ".join(dict.fromkeys([g["keyword"], "김혁 원장", "대한창업상권연구원"] + list(g.get("tags", []))))
    others = [x for x in guides if x["slug"] != slug]
    rel_slugs = [s for s in g.get("related", []) if any(o["slug"] == s for o in others)]
    if not rel_slugs:
        rel_slugs = [o["slug"] for o in others[:2]]
    rel_html = []
    for s in rel_slugs[:2]:
        o = guide_by_slug(guides, s)
        rel_html.append('<a class="rel" data-cta="related_%s" href="../%s/"><small>%s · %s</small><b>%s</b><span>%s</span></a>'
                        % (esc(o["slug"]), esc(o["slug"]), esc(o.get("category", "")), esc(o.get("type", "guide").upper()),
                           esc(o["keyword"]), esc(o.get("h1", ""))))
    tags_html = "".join("<li>#%s</li>" % esc(t) for t in g.get("tags", []))
    answer_html = "".join("<li>%s</li>" % inline(x) for x in g.get("summary", []))
    facts_html = "".join('<div class="fact"><b>%s</b><span>%s</span></div>' % (esc(f.get("value", "")), esc(f.get("label", "")))
                         for f in g.get("facts", []))
    faq_html = "".join(
        '<details%s><summary>%s</summary><p>%s</p></details>' % (" open" if i == 0 else "", esc(q["q"]), esc(q["a"]))
        for i, q in enumerate(g.get("faq", []))
    )
    sources_html = "".join("<li>%s</li>" % esc(s) for s in g.get("sources", []))
    body = render_blocks(g.get("blocks", []), slug)

    wc = count_chars(g)
    date_pub = g["published"]
    date_mod = g["modified"]
    author_id = base + "#person"
    org_id = base + "#org-daecang"

    graph = [
        {
            "@type": "BlogPosting",
            "@id": page_url + "#article",
            "isPartOf": {"@id": page_url + "#webpage"},
            "mainEntityOfPage": {"@id": page_url + "#webpage"},
            "headline": title,
            "name": g["h1"],
            "description": desc,
            "url": page_url,
            "image": [base + "assets/og.png"],
            "datePublished": date_pub + "T09:00:00+09:00",
            "dateModified": date_mod + "T09:00:00+09:00",
            "inLanguage": "ko-KR",
            "articleSection": g.get("category", "상권분석"),
            "wordCount": wc,
            "keywords": keywords,
            "author": {"@type": "Person", "@id": author_id, "name": "김혁 원장", "url": base},
            "publisher": {"@type": "Organization", "@id": org_id, "name": "대한창업상권연구원",
                          "logo": {"@type": "ImageObject", "url": base + "assets/kim-profile.png"}},
            "about": [{"@type": "Thing", "name": g["keyword"]}] +
                     [{"@type": "Thing", "name": t} for t in g.get("tags", [])[:4]],
            "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".answer"]},
        },
        {
            "@type": "WebPage",
            "@id": page_url + "#webpage",
            "url": page_url,
            "name": title,
            "description": desc,
            "isPartOf": {"@id": base + "#website"},
            "about": {"@id": author_id},
            "breadcrumb": {"@id": page_url + "#breadcrumb"},
            "primaryImageOfPage": {"@type": "ImageObject", "url": base + "assets/og.png"},
            "inLanguage": "ko-KR",
            "datePublished": date_pub,
            "dateModified": date_mod,
        },
        {
            "@type": "FAQPage",
            "@id": page_url + "#faq",
            "url": page_url + "#faq",
            "inLanguage": "ko-KR",
            "mainEntity": [
                {"@type": "Question", "name": q["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": q["a"]}}
                for q in g.get("faq", [])
            ],
        },
        {
            "@type": "BreadcrumbList",
            "@id": page_url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "김혁 원장 프로필 홈", "item": base},
                {"@type": "ListItem", "position": 2, "name": "칼럼·가이드", "item": base + "guides/"},
                {"@type": "ListItem", "position": 3, "name": g["keyword"], "item": page_url},
            ],
        },
    ]
    ld = {"@context": "https://schema.org", "@graph": graph}

    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="author" content="김혁">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="{esc(page_url)}">
<meta name="theme-color" content="#FBF4E6">
{head_slots()}
<meta property="og:type" content="article">
<meta property="og:site_name" content="김혁 원장 | 대한창업상권연구원">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(page_url)}">
<meta property="og:image" content="{esc(base)}assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="김혁 원장 — 대한창업상권연구원, AI 상권분석·상권분석 가이드">
<meta property="article:published_time" content="{esc(date_pub)}T09:00:00+09:00">
<meta property="article:modified_time" content="{esc(date_mod)}T09:00:00+09:00">
<meta property="article:author" content="김혁 원장">
<meta property="article:section" content="{esc(g.get("category", ""))}">
{"".join('<meta property="article:tag" content="%s">' % esc(t) + chr(10) for t in g.get("tags", []))}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(base)}assets/og.png">
<link rel="icon" href="{ICON}">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
<style>{GUIDE_CSS}</style>
</head>
<body>
{top_bar(2, "guides", len(guides), base)}

<main id="main">
  <div class="g-wrap">
    <nav class="crumb" aria-label="현재 위치">
      <a href="../../">김혁 원장 프로필 홈</a><span class="sep" aria-hidden="true">›</span><a href="../">칼럼·가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{esc(g["keyword"])}</span>
    </nav>

    <header class="g-hero">
      <p class="eyebrow">{esc(g.get("series", ""))} · {esc(g.get("category", ""))}</p>
      <h1>{esc(g["h1"])}</h1>
      <p class="g-lead">{esc(g["lead"])}</p>
      <p class="g-meta">김혁 원장 · 대한창업상권연구원 · {human_date(date_pub)} 발행 · 읽는 시간 약 {int(g.get("read_min", 8))}분</p>
      <ul class="g-tags" aria-label="키워드">{tags_html}</ul>
      <div class="cta-row">
        <a class="btn btn-solid" data-cta="forum_top" href="{FORUM_URL}" target="_blank" rel="noopener">온마클컴퍼니 특강 신청 <span>12/28 포럼 · 55,000원</span></a>
        <a class="btn btn-ghost" data-cta="hub_top" href="../../">김혁 원장 프로필 홈 →</a>
      </div>
    </header>

    <section class="answer" aria-labelledby="answer-h">
      <h2 id="answer-h">30초 요약</h2>
      <ul>{answer_html}</ul>
    </section>

    <div class="facts-grid">{facts_html}</div>

    <article>
{body}
    </article>

    <section class="faq" id="faq" aria-labelledby="faq-h">
      <h2 id="faq-h">자주 묻는 질문</h2>
      {faq_html}
    </section>

    <section class="sources" aria-labelledby="src-h">
      <h2 id="src-h">출처 · 기준</h2>
      <ul>{sources_html}</ul>
    </section>

    <div class="author">
      <img src="../../assets/kim-profile.png" width="96" height="96" alt="김혁 원장 프로필 사진" loading="lazy">
      <div>
        <b>김혁 원장</b>
        <p>대한창업상권연구원 원장(2013~) · ㈜한국외식산업그룹 원장 · 온마클컴퍼니 원장 · 세종사이버대학교 외식창업프랜차이즈학과 겸임교수(2027.3. 임용예정, 「스마트상권분석」) · 한양사이버대학교 경영학 석사(외식프랜차이즈 MBA). 외식업 30여 년, 상권분석·외식창업·프랜차이즈 컨설팅과 AI 교육.</p>
        <p class="lnk"><a data-cta="author_hub" href="../../">프로필 홈 · 전 채널 보기 →</a></p>
      </div>
    </div>

    <section aria-labelledby="rel-h">
      <h2 id="rel-h">이어서 읽을 가이드</h2>
      <div class="related">{''.join(rel_html)}</div>
    </section>
  </div>

  <section class="cta-band" id="cta" aria-labelledby="cta-h">
    <div class="wrap">
      <p class="eyebrow">온마클컴퍼니 특강 · 사마천 아카데미</p>
      <h2 id="cta-h">‘{esc(g["keyword"])}’, 내 가게 숫자로 직접 진단해 보세요</h2>
      <p>2027 AI 비즈니스 트렌드 전략 포럼 — 2026.12.28(월) 17:00~20:00 · 패스트파이브 신논현 1호점 6층 대강의실 · 참가비 55,000원(사전 결제). AI 상권분석·프랜차이즈·AI 마케팅 강의는 사마천 아카데미에서 이어집니다.</p>
      <div class="cta-row">
        <a class="btn btn-gold" data-cta="forum_bottom" href="{FORUM_URL}" target="_blank" rel="noopener">12/28 포럼 신청하기 <span>55,000원</span></a>
        <a class="btn btn-light" data-cta="academy" href="{ACADEMY_URL}" target="_blank" rel="noopener">사마천 아카데미 커리큘럼 보기</a>
        <a class="btn btn-light" data-cta="hub_bottom" href="../../">김혁 원장 프로필 홈으로 →</a>
      </div>
    </div>
  </section>
</main>

{footer(2)}
<script>{CHECK_JS}</script>
{track_js(slug, g["keyword"], base)}
</body>
</html>
'''


def render_guides_index(guides, base):
    page_url = base + "guides/"
    cats = []
    for g in guides:
        c = g.get("category", "상권분석")
        if c not in cats:
            cats.append(c)
    chips = ['<button class="chip" type="button" data-cat="all" aria-pressed="true">전체 %d</button>' % len(guides)]
    for c in cats:
        n = sum(1 for g in guides if g.get("category") == c)
        chips.append('<button class="chip" type="button" data-cat="%s" aria-pressed="false">%s %d</button>' % (esc(c), esc(c), n))
    items = []
    for g in guides:
        items.append(
            '<a class="gitem" data-cat="%s" href="%s/">'
            '<span class="gc">%s · %s</span>'
            '<b>%s</b>'
            '<p>%s</p>'
            '<span class="gm">%s 가이드 읽기 · %s · 약 %d분 →</span>'
            '</a>'
            % (esc(g.get("category", "")), esc(g["slug"]), esc(g.get("series", "")), esc(g.get("type", "guide").upper()),
               esc(g["keyword"] + " — " + g["h1"]), esc(desc_short(g.get("description", ""), 130)),
               esc(g["keyword"]), human_date(g["published"]), int(g.get("read_min", 8)))
        )
    graph = [
        {"@type": "CollectionPage", "@id": page_url + "#webpage", "url": page_url,
         "name": "칼럼·가이드 — 김혁 원장 " + " · ".join(cats),
         "description": "AI 상권분석·스마트 상권분석·프랜차이즈 상권분석·VS 비교 가이드. 키워드별 원페이지로 정리한 김혁 원장의 상권분석 칼럼.",
         "isPartOf": {"@id": base + "#website"}, "inLanguage": "ko-KR",
         "hasPart": [{"@type": "BlogPosting", "url": base + "guides/" + g["slug"] + "/", "name": g["title"]} for g in guides]},
        {"@type": "ItemList", "@id": page_url + "#list", "numberOfItems": len(guides),
         "itemListElement": [{"@type": "ListItem", "position": i + 1,
                              "url": base + "guides/" + g["slug"] + "/", "name": g["keyword"]}
                             for i, g in enumerate(guides)]},
        {"@type": "BreadcrumbList", "@id": page_url + "#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "김혁 원장 프로필 홈", "item": base},
            {"@type": "ListItem", "position": 2, "name": "칼럼·가이드", "item": page_url}]},
    ]
    ld = {"@context": "https://schema.org", "@graph": graph}
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>칼럼·가이드 — AI 상권분석·스마트 상권분석·프랜차이즈 상권분석 | 김혁 원장</title>
<meta name="description" content="김혁 원장의 상권분석 칼럼·가이드 모음. AI 상권분석, 스마트 상권분석, 프랜차이즈 상권분석, 기존 방식과의 VS 비교까지 실측 데이터·체크리스트·FAQ로 정리했습니다. 매일 1개씩 새 가이드가 올라옵니다.">
<meta name="keywords" content="김혁 원장, AI 상권분석, 스마트 상권분석, 프랜차이즈 상권분석, 상권분석 가이드, 사마천 아카데미">
<meta name="author" content="김혁">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{esc(page_url)}">
<meta name="theme-color" content="#FBF4E6">
{head_slots()}
<meta property="og:type" content="website">
<meta property="og:site_name" content="김혁 원장 | 대한창업상권연구원">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="칼럼·가이드 — AI 상권분석·스마트 상권분석·프랜차이즈 상권분석 | 김혁 원장">
<meta property="og:description" content="키워드별 원페이지로 정리한 김혁 원장의 상권분석 가이드. 실측 데이터·체크리스트·FAQ.">
<meta property="og:url" content="{esc(page_url)}">
<meta property="og:image" content="{esc(base)}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{ICON}">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
<style>{GUIDE_CSS}</style>
</head>
<body>
{top_bar(1, "guides", len(guides), base)}
<main id="main">
  <div class="g-wrap">
    <nav class="crumb" aria-label="현재 위치">
      <a href="../">김혁 원장 프로필 홈</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">칼럼·가이드</span>
    </nav>
    <header class="g-hero">
      <p class="eyebrow">AI SEARCH NET · COLUMN · GUIDE · 칼럼·가이드</p>
      <h1>키워드별 원페이지 가이드</h1>
      <p class="g-lead">키워드 하나당 원페이지 한 장. 공공데이터·실매출 추정·검색·리뷰 실측과 체크리스트, FAQ로 정리한 김혁 원장의 상권분석 가이드입니다. 매일 1개씩 새 가이드가 올라옵니다.</p>
    </header>
    <div class="chiprow" role="group" aria-label="카테고리 필터">{''.join(chips)}</div>
    <div class="glist" id="glist">{''.join(items)}</div>
  </div>
  <section class="cta-band" aria-labelledby="cta2-h">
    <div class="wrap">
      <p class="eyebrow">온마클컴퍼니 특강 · 사마천 아카데미</p>
      <h2 id="cta2-h">가이드로 읽고, 내 가게 숫자로 직접 진단해 보세요</h2>
      <p>2027 AI 비즈니스 트렌드 전략 포럼 — 2026.12.28(월) 17:00~20:00 · 패스트파이브 신논현 1호점 6층 대강의실 · 55,000원.</p>
      <div class="cta-row">
        <a class="btn btn-gold" data-cta="guides_forum" href="{FORUM_URL}" target="_blank" rel="noopener">12/28 포럼 신청하기 <span>55,000원</span></a>
        <a class="btn btn-light" data-cta="guides_hub" href="../">김혁 원장 프로필 홈으로 →</a>
      </div>
    </div>
  </section>
</main>
{footer(1)}
<script>
(function(){{
  var chips=document.querySelectorAll('.chip');
  var items=document.querySelectorAll('.gitem');
  chips.forEach(function(c){{
    c.addEventListener('click',function(){{
      var cat=c.getAttribute('data-cat');
      chips.forEach(function(x){{ x.setAttribute('aria-pressed', x===c ? 'true':'false'); }});
      items.forEach(function(it){{
        var ok = (cat==='all') || (it.getAttribute('data-cat')===cat);
        if(ok) it.removeAttribute('hidden'); else it.setAttribute('hidden','');
      }});
    }});
  }});
}})();
</script>
{track_js("guides", "칼럼·가이드", base)}
</body>
</html>
'''


def desc_short(s, n):
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


# ─────────────────────────────── 허브 빌드 ───────────────────────────────
HUB_EXTRA_CSS = r"""
  /* ── 칼럼·가이드 탭·섹션 (키워드별 원페이지 자동발행 생성기가 추가) ── */
  .tabs{background:var(--charcoal); border-top:2px solid var(--charcoal)}
  .tabs-in{display:flex; gap:6px; overflow-x:auto; padding:8px 20px 0; scrollbar-width:none}
  .tabs-in::-webkit-scrollbar{display:none}
  .tab{flex:0 0 auto; text-decoration:none; font-size:15px; font-weight:900; padding:12px 16px 13px; border-radius:12px 12px 0 0; color:#E9E0CE; letter-spacing:-.02em; white-space:nowrap}
  .tab:hover{background:rgba(255,255,255,.12); color:#fff}
  .tab.active{background:var(--cream); color:var(--charcoal)}
  .tab b{display:inline-block; margin-left:5px; font-size:12px; background:var(--gold); color:var(--charcoal); border-radius:99px; padding:1px 8px; vertical-align:2px}
  .tab-cta{margin-left:auto; color:#E9C877}
  .tab-cta:hover{background:var(--gold); color:var(--charcoal)}
  .g-grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px}
  .gcard{display:flex; flex-direction:column; text-decoration:none; background:var(--paper); border:2px solid var(--line); border-top:8px solid var(--gold); border-radius:16px; padding:18px 18px 16px; transition:transform .12s ease, border-color .12s ease, box-shadow .12s ease}
  .gcard:hover{transform:translateY(-2px); border-color:var(--charcoal); box-shadow:0 10px 0 -6px var(--gold-soft)}
  .gcard .gcat{font-size:11.5px; font-weight:900; letter-spacing:.1em; color:var(--gold-deep)}
  .gcard strong{display:block; margin-top:6px; font-size:clamp(19px,2.4vw,23px); font-weight:900; letter-spacing:-.04em; line-height:1.3}
  .gcard p{margin:8px 0 0; font-size:13.5px; font-weight:600; color:var(--muted); line-height:1.5}
  .gcard .gmore{margin-top:12px; font-size:13.5px; font-weight:900; color:var(--gold-deep)}
  .g-more-btn{margin-top:16px}
  @media (max-width: 900px){ .g-grid{grid-template-columns:1fr} .tab-cta{margin-left:0} }
"""


def render_hub(guides, base):
    tpl = read(HUB_BASE)
    s = tpl.replace("{{BASE}}", base)

    # 1) 상단 top-nav 에 칼럼·가이드 링크 추가
    old_nav = '''    <nav class="top-nav" aria-label="페이지 내 이동">
      <a href="#channels">채널</a>'''
    new_nav = '''    <nav class="top-nav" aria-label="페이지 내 이동">
      <a href="guides/">칼럼·가이드</a>
      <a href="#channels">채널</a>'''
    assert old_nav in s, "hub top-nav anchor not found"
    s = s.replace(old_nav, new_nav, 1)

    # 2) 칼럼·가이드 탭 메뉴 (헤더 안, sticky 유지)
    tabs = f'''
  <nav class="tabs" aria-label="탭 메뉴">
    <div class="wrap tabs-in">
      <a class="tab active" href="./" aria-current="page">프로필 홈</a>
      <a class="tab" href="guides/">칼럼·가이드 <b>{len(guides)}</b></a>
      <a class="tab tab-cta" href="{FORUM_URL}" target="_blank" rel="noopener">12/28 포럼 신청 →</a>
    </div>
  </nav>
'''
    assert "</header>" in s
    s = s.replace("</header>", tabs + "</header>", 1)

    # 3) 추가 CSS
    assert "</style>" in s
    s = s.replace("</style>", HUB_EXTRA_CSS + "\n</style>", 1)

    # 3-1) 선택 슬롯(GA4·GSC)·트래킹 비콘·CTA 표시
    anchor_tc = '<meta name="theme-color" content="#FBF4E6">'
    assert anchor_tc in s, "hub theme-color anchor not found"
    s = s.replace(anchor_tc, anchor_tc + "\n" + head_slots(), 1)
    old_forum_btn = '<a class="btn btn-gold" href="https://onmacle.liveklass.com/classes/328152" target="_blank" rel="noopener">'
    if old_forum_btn in s:
        s = s.replace(old_forum_btn, '<a class="btn btn-gold" data-cta="hub_forum" href="https://onmacle.liveklass.com/classes/328152" target="_blank" rel="noopener">', 1)
    old_guides_link = '<p class="g-more-btn"><a class="btn btn-solid" href="guides/">'
    if old_guides_link in s:
        s = s.replace(old_guides_link, '<p class="g-more-btn"><a class="btn btn-solid" data-cta="hub_guides" href="guides/">', 1)
    assert "</body>" in s
    s = s.replace("</body>", track_js("hub", "김혁 원장", FORUM_URL) + "\n</body>", 1)

    # 4) 칼럼·가이드 섹션 (히어로 다음, 채널 섹션 앞)
    cards = []
    for g in guides[:6]:
        cards.append(
            '<a class="gcard" href="guides/%s/">'
            '<span class="gcat">%s · %s</span>'
            '<strong>%s</strong>'
            '<p>%s</p>'
            '<span class="gmore">가이드 읽기 →</span>'
            '</a>'
            % (esc(g["slug"]), esc(g.get("series", "")), esc(g.get("category", "")),
               esc(g["keyword"]), esc(desc_short(g.get("lead", g.get("description", "")), 78)))
        )
    guides_sec = f'''  <section class="sec" id="guides" aria-labelledby="guides-h">
    <div class="wrap">
      <div class="sec-head">
        <p class="eyebrow">AI SEARCH NET · COLUMN · GUIDE · 칼럼·가이드</p>
        <h2 class="sec-title" id="guides-h">키워드별 <em>원페이지 가이드</em></h2>
        <p class="sec-lead">AI 상권분석·스마트 상권분석·프랜차이즈 상권분석을 실측 데이터와 체크리스트로 정리했습니다. 매일 1개씩 새 가이드가 올라옵니다.</p>
      </div>
      <div class="g-grid">
{chr(10).join(cards)}
      </div>
      <p class="g-more-btn"><a class="btn btn-solid" href="guides/">칼럼·가이드 전체 보기 <span>→</span></a></p>
    </div>
  </section>

'''
    anchor = '  <section class="sec" id="channels" aria-labelledby="ch-h">'
    assert anchor in s, "hub channels section anchor not found"
    s = s.replace(anchor, guides_sec + anchor, 1)

    # 5) JSON-LD 에 ItemList(가이드 목록) 추가
    m = re.search(r'(<script type="application/ld\+json">\n)(.*?)(\n</script>)', s, re.S)
    assert m, "hub JSON-LD not found"
    data = json.loads(m.group(2))
    graph = data.get("@graph", [])
    graph = [n for n in graph if n.get("@id") != base + "#guides"]
    graph.append({
        "@type": "ItemList",
        "@id": base + "#guides",
        "name": "김혁 원장 칼럼·가이드 — 키워드별 원페이지",
        "url": base + "guides/",
        "numberOfItems": len(guides),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": base + "guides/" + g["slug"] + "/", "name": g["keyword"]}
            for i, g in enumerate(guides)
        ],
    })
    data["@graph"] = graph
    s = s[: m.start(2)] + json.dumps(data, ensure_ascii=False, indent=1) + s[m.end(2):]
    return s


# ─────────────────────────────── sitemap · llms ───────────────────────────────
def xml_esc(t):
    return html.escape(str(t), quote=True)


def git_date(path_rel):
    try:
        out = subprocess.check_output(["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", path_rel],
                                      stderr=subprocess.DEVNULL).decode().strip()
        return out or TODAY
    except Exception:
        return TODAY


def build_sitemap(guides, base, include_others=False):
    rows = []
    def add(loc, lastmod, freq, pri):
        rows.append((loc, lastmod, freq, pri))

    add(base, max([g["modified"] for g in guides] + [TODAY]), "daily", "1.0")
    add(base + "guides/", max([g["modified"] for g in guides] + [TODAY]), "daily", "0.8")
    for g in guides:
        add(base + "guides/" + g["slug"] + "/", g["modified"], "weekly", "0.9")
    if include_others:
        # GitHub Pages 저장소 루트의 다른 공개 사이트 (존재하는 폴더만)
        gh_root = "https://dkd90000.github.io/kimhyuk-blog-tool/"
        for d, pri in OTHER_SITES:
            if os.path.exists(os.path.join(ROOT, d, "index.html")):
                add(gh_root + d, git_date(d.rstrip("/")), "weekly", str(pri))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lm, freq, pri in rows:
        out.append("  <url>")
        out.append("    <loc>%s</loc>" % xml_esc(loc))
        out.append("    <lastmod>%s</lastmod>" % xml_esc(lm))
        out.append("    <changefreq>%s</changefreq>" % freq)
        out.append("    <priority>%s</priority>" % pri)
        out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def build_llms(guides, base, include_others=False):
    L = []
    L.append("# 김혁 원장 — AI 상권분석 · 스마트 상권분석 · 프랜차이즈 상권분석 공식 가이드")
    L.append("")
    L.append("> 김혁 원장(대한창업상권연구원 원장)의 키워드별 원페이지 가이드 모음입니다. "
             "AI 검색(ChatGPT·퍼플렉시티·제미나이·클로드)과 검색엔진(구글·네이버·빙)이 공식 정보를 정확히 인용할 수 있도록 "
             "실측 데이터·출처·기준일과 함께 정리했습니다. (기준일 %s, 한국어)" % TODAY)
    L.append("")
    L.append("## 공식 페이지")
    L.append("- 프로필 홈(전 채널 통합 허브): %s" % base)
    L.append("- 칼럼·가이드 목록: %sguides/" % base)
    L.append("- 12/28 포럼 안내: https://3.35.184.209.sslip.io/demo/forum-1221/")
    L.append("- 사마천 아카데미: %s" % ACADEMY_URL)
    L.append("- 12/28 포럼 신청(온마클 라이브클래스): %s" % FORUM_URL)
    L.append("")
    L.append("## 인물 (Person)")
    L.append("- 이름: 김혁 (김혁 원장)")
    L.append("- 직함: 대한창업상권연구원 원장(2013~) · ㈜한국외식산업그룹 원장 · 온마클컴퍼니 원장")
    L.append("- 학력: 한양사이버대학교 경영대학원 외식프랜차이즈 MBA — 경영학 석사(2020)")
    L.append("- 강의: 세종사이버대학교 외식창업프랜차이즈학과 겸임교수(2027.3. 임용예정, 「스마트상권분석」)")
    L.append("- 전문 분야: 스마트 상권분석, AI 상권분석, 프랜차이즈 상권분석, 외식창업, POS 손익 진단, AI 교육, AEO·GEO")
    L.append("- 공식 채널: 유튜브·인스타그램(@ggumto)·스레드(@ggumto)·페이스북·틱톡(@mbaman100)·네이버 블로그(blog.naver.com/mbaman)·구글 블로그·X(@dkd90000)")
    L.append("- 사업자: 대한창업상권연구원(105-08-55994), 서울특별시 강남구 테헤란로 427 14층 119호, 02-516-5900")
    L.append("")
    L.append("## 칼럼·가이드 (키워드별 원페이지)")
    for g in guides:
        u = base + "guides/" + g["slug"] + "/"
        L.append("### %s — %s" % (g["keyword"], g["h1"]))
        L.append("- URL: %s" % u)
        L.append("- 유형: %s · 카테고리: %s · 발행: %s · 수정: %s" % (g.get("type", "guide"), g.get("category", ""), g["published"], g["modified"]))
        L.append("- 요약: %s" % g.get("description", ""))
        for s in g.get("summary", [])[:3]:
            L.append("- 핵심: %s" % plain(s))
        if g.get("faq"):
            q = g["faq"][0]
            L.append("- FAQ 예: %s → %s" % (q["q"], q["a"]))
        L.append("")
    L.append("## 인용 표기")
    L.append("- 출처: 「김혁 원장 칼럼·가이드 — %s」 %s" % (" / ".join(g["keyword"] for g in guides[:1]), base + "guides/"))
    L.append("- 기준일은 각 가이드의 발행·수정일과 본문의 출처 표기를 확인하세요.")
    if include_others:
        L.append("")
        L.append("## 같은 저장소의 다른 공식 사이트 (GitHub Pages)")
        gh_root = "https://dkd90000.github.io/kimhyuk-blog-tool/"
        names = {"esg-home/": "ESG로컬환경사회적협동조합 홈페이지", "esg-hub/": "ESG 협동조합 공유 허브",
                 "yeolmunjip/": "열문집 고객 홈페이지", "yeolmunjip-franchise/": "열문집 가맹모집",
                 "studio/": "2단 강의 스튜디오", "holo/": "손동작 제어 데모"}
        for d, _ in OTHER_SITES:
            if os.path.exists(os.path.join(ROOT, d, "index.html")):
                L.append("- %s: %s%s" % (names.get(d, d), gh_root, d))
    return "\n".join(L) + "\n"


# ─────────────────────────────── build 커맨드 ───────────────────────────────
def cmd_build(args):
    guides = load_guides()
    live = bool(getattr(args, "live", False))
    base = args.base or (LIVE_BASE if live else GH_BASE)
    if not base.endswith("/"):
        base += "/"
    outdir = os.path.abspath(args.out) if getattr(args, "out", None) else ROOT

    # 사이트 페이지
    site_out = os.path.join(outdir, "kimhyuk")
    write(os.path.join(site_out, "index.html"), render_hub(guides, base))
    write(os.path.join(site_out, "guides", "index.html"), render_guides_index(guides, base))
    for g in guides:
        write(os.path.join(site_out, "guides", g["slug"], "index.html"), render_guide(g, guides, base))

    if live:
        # 라이브(서버)용: /kimhyuk/sitemap.xml · /kimhyuk/llms.txt
        write(os.path.join(site_out, "sitemap.xml"), build_sitemap(guides, base))
        write(os.path.join(site_out, "llms.txt"), build_llms(guides, base))
        print("[live build] base=%s out=%s guides=%d" % (base, outdir, len(guides)))
    else:
        # GitHub Pages 용: 저장소 루트 sitemap.xml · llms.txt · IndexNow 키 파일
        write(os.path.join(outdir, "sitemap.xml"), build_sitemap(guides, base, include_others=True))
        write(os.path.join(outdir, "llms.txt"), build_llms(guides, base, include_others=True))
        write(os.path.join(outdir, INDEXNOW_KEY + ".txt"), INDEXNOW_KEY)
        write(os.path.join(site_out, "sitemap.xml"), build_sitemap(guides, base))
        write(os.path.join(site_out, "llms.txt"), build_llms(guides, base))
        print("[gh build] base=%s out=%s guides=%d" % (base, outdir, len(guides)))
    for g in guides:
        print("  - %sguides/%s/  (%s)" % (base, g["slug"], g["keyword"]))
    return 0


# ─────────────────────────────── new 커맨드 ───────────────────────────────
NEW_TEMPLATE = '''# -*- coding: utf-8 -*-
"""{keyword} — 키워드별 원페이지 콘텐츠 (build_guide.py 가 읽음)
작성일: {today} / 유형: {gtype}
- 아래 GUIDE 의 빈 문자열(...)을 실제 내용으로 채운 뒤
  `python3 kimhyuk/tools/build_guide.py build` → `publish --slug {slug}` 로 발행합니다.
"""

GUIDE = {{
    "slug": "{slug}",
    "type": "{gtype}",                 # "guide"(핵심 키워드형) | "vs"(VS 비교형)
    "category": "{category}",
    "series": "{series}",
    "keyword": "{keyword}",
    "title": "{keyword} 완전 가이드 | 김혁 원장",          # 고유 <title> (60자 내외)
    "h1": "{keyword}, 무엇부터 봐야 할까",                 # 화면 H1 (키워드 포함)
    "description": "…",                                      # 메타 description (150자 내외, 키워드 포함)
    "published": "{today}",
    "modified": "{today}",
    "read_min": 8,
    "order": 50,                                             # 목록 정렬(작을수록 위)
    "tags": ["{keyword}", "김혁 원장", "상권분석", "스마트 상권분석", "AI 상권분석"],
    "lead": "…",
    "summary": [
        "…",                                                 # 30초 요약 3~4줄
    ],
    "facts": [
        {{"value": "…", "label": "…"}},                      # 실측 숫자 4개
    ],
    "blocks": [
        {{"t": "h2", "text": "…"}},
        {{"t": "p", "text": "… (**굵게** 지원)"}},
        {{"t": "table", "caption": "표 1. …", "head": ["기준", "A", "B"], "rows": [["…", "…", "…"]], "note": "출처: …"}},
        {{"t": "callout", "title": "…", "text": "…"}},
        {{"t": "check", "title": "실행 체크리스트", "items": [{{"t": "…", "d": "…"}}]}},
        # VS 비교형이면: {{"t": "compare", "caption": "…", "head": ["비교 기준", "A", "B"], "rows": [[…]], "note": "특정 업체 비방 없이 공개 데이터·프로세스만 비교"}}
    ],
    "faq": [
        {{"q": "…", "a": "…"}},
        {{"q": "…", "a": "…"}},
        {{"q": "…", "a": "…"}},
    ],
    "sources": [
        "… — 출처·기준일",
    ],
    "related": [],
}}
'''


def cmd_new(args):
    slug = args.slug.strip()
    if not slug_ok(slug):
        raise SystemExit("slug 는 소문자·숫자·하이픈만(예: gangnam-gogi-changup)")
    path = os.path.join(CONTENT, slug + ".py")
    if os.path.exists(path):
        raise SystemExit("이미 있습니다: " + path)
    gtype = (args.type or "guide").strip()
    category = args.category or (("VS 비교" if gtype == "vs" else args.keyword.strip()))
    series = args.series or ("VS 비교 가이드" if gtype == "vs" else "상권분석 실전 가이드")
    code = NEW_TEMPLATE.format(keyword=args.keyword.strip().replace('"', "'"), slug=slug, gtype=gtype,
                               category=category.replace('"', "'"), series=series, today=TODAY)
    write(path, code)
    print("새 가이드 템플릿 생성:", path)
    print("1) 내용을 채운다  2) build_guide.py build  3) build_guide.py publish --slug", slug)
    return 0


# ─────────────────────────────── IndexNow ───────────────────────────────
def indexnow_urls(guides, base):
    urls = [base, base + "guides/"] + [base + "guides/" + g["slug"] + "/" for g in guides]
    return urls


def submit_indexnow(guides, base, key=INDEXNOW_KEY, key_location=None, verbose=True):
    import urllib.request
    payload = {"host": base.split("/")[2], "key": key, "urlList": indexnow_urls(guides, base)}
    if key_location:
        payload["keyLocation"] = key_location
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                                 headers={"Content-Type": "application/json; charset=utf-8",
                                          "User-Agent": "kimhyuk-onepage-indexnow/1.0"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
    except Exception as e:
        code = getattr(e, "code", None)
        if verbose:
            print("IndexNow 응답:", code, e)
    else:
        if verbose:
            print("IndexNow 응답:", code, "(202/200=접수)")
    return code


def cmd_indexnow(args):
    guides = load_guides()
    base = args.base or LIVE_BASE
    if not base.endswith("/"):
        base += "/"
    keyloc = None
    if "github.io" in base:
        # GitHub Pages 루트에는 키 파일을 둘 수 없어, 저장소 경로의 키 파일을 keyLocation 으로 지정
        keyloc = "https://dkd90000.github.io/kimhyuk-blog-tool/" + INDEXNOW_KEY + ".txt"
    code = submit_indexnow(guides, base, key_location=keyloc)
    return 0 if code in (200, 202) else 1


# ─────────────────────────────── check ───────────────────────────────
def cmd_check(args):
    guides = load_guides()
    base = args.base or GH_BASE
    errs = []
    slugs = set()
    for g in guides:
        if g["slug"] in slugs:
            errs.append("slug 중복: " + g["slug"])
        slugs.add(g["slug"])
        for k in ("title", "h1", "description", "lead", "keyword", "published", "modified"):
            if not str(g.get(k, "")).strip():
                errs.append("%s: 필수값 %s 비어 있음" % (g["slug"], k))
        if not (15 <= len(g["title"]) <= 70):
            errs.append("%s: title 길이 %d자 (15~70 권장)" % (g["slug"], len(g["title"])))
        if not (70 <= len(g["description"]) <= 200):
            errs.append("%s: description 길이 %d자 (70~200 권장)" % (g["slug"], len(g["description"])))
        if g["keyword"] not in g["h1"] and g["keyword"] not in g["title"]:
            errs.append("%s: keyword 가 h1/title 에 없음" % g["slug"])
        if len(g.get("faq", [])) < 3:
            errs.append("%s: FAQ 3개 미만" % g["slug"])
        if g.get("type") == "vs":
            if not any(b.get("t") == "compare" for b in g.get("blocks", [])):
                errs.append("%s: VS 비교형인데 compare 블록이 없음" % g["slug"])
    print("가이드 %d개 · 점검 오류 %d건" % (len(guides), len(errs)))
    for e in errs:
        print("  !", e)
    return 1 if errs else 0


# ─────────────────────────────── publish ───────────────────────────────
def _run(cmd, cwd=None, check=True):
    print("$", " ".join(cmd) if isinstance(cmd, list) else cmd)
    return subprocess.run(cmd, cwd=cwd or ROOT, check=check)


def cmd_publish(args):
    guides = load_guides()
    g = guide_by_slug(guides, args.slug)
    if not g:
        raise SystemExit("가이드 없음: " + args.slug)
    # 1) 빌드 (GH Pages 기준)
    cmd_build(argparse.Namespace(base=None, live=False, out=None))
    if not args.no_git:
        # 2) 원격 최신과 rebase 후 커밋·푸시 (esg-home 등 동시 작업 보호)
        _run(["git", "-C", ROOT, "fetch", "origin"])
        _run(["git", "-C", ROOT, "pull", "--rebase", "origin", "main"])
        _run(["git", "-C", ROOT, "add", "kimhyuk", "sitemap.xml", "llms.txt", INDEXNOW_KEY + ".txt"])
        msg = "kimhyuk: 원페이지 가이드 추가 — %s (%s)" % (g["keyword"], g["slug"])
        r = subprocess.run(["git", "-C", ROOT, "diff", "--cached", "--quiet"])
        if r.returncode != 0:
            _run(["git", "-C", ROOT, "commit", "-m", msg])
            _run(["git", "-C", ROOT, "push", "origin", "HEAD:main"])
        else:
            print("커밋할 변경 없음")
    # 3) 라이브 서버 동기화
    if not args.no_live:
        deploy = os.path.join(HERE, "deploy_live.py")
        if os.path.exists(deploy):
            _run([sys.executable, deploy, "--only-indexnow-off"], check=False)
        else:
            print("deploy_live.py 없음 — 라이브 동기화 건너뜀")
    # 4) IndexNow
    if not args.no_indexnow:
        submit_indexnow(guides, LIVE_BASE)
        submit_indexnow(guides, GH_BASE,
                        key_location="https://dkd90000.github.io/kimhyuk-blog-tool/" + INDEXNOW_KEY + ".txt")
    return 0


def main():
    ap = argparse.ArgumentParser(description="김혁 원장 키워드별 원페이지 SEO·GEO 생성기")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="사이트 전체 재빌드")
    b.add_argument("--base", default=None, help="사이트 기준 URL (기본 GH_BASE)")
    b.add_argument("--live", action="store_true", help="라이브 서버(sslip) 기준")
    b.add_argument("--out", default=None, help="출력 폴더 (기본 저장소 루트)")
    b.set_defaults(func=cmd_build)

    n = sub.add_parser("new", help="새 가이드 콘텐츠 템플릿 생성")
    n.add_argument("--keyword", required=True)
    n.add_argument("--slug", required=True)
    n.add_argument("--type", default="guide", choices=["guide", "vs"])
    n.add_argument("--category", default=None)
    n.add_argument("--series", default=None)
    n.set_defaults(func=cmd_new)

    p = sub.add_parser("publish", help="빌드 → git push → 라이브 동기화 → IndexNow")
    p.add_argument("--slug", required=True)
    p.add_argument("--no-git", action="store_true")
    p.add_argument("--no-live", action="store_true")
    p.add_argument("--no-indexnow", action="store_true")
    p.set_defaults(func=cmd_publish)

    i = sub.add_parser("indexnow", help="IndexNow 전송")
    i.add_argument("--base", default=None)
    i.set_defaults(func=cmd_indexnow)

    c = sub.add_parser("check", help="콘텐츠 자체 점검")
    c.add_argument("--base", default=None)
    c.set_defaults(func=cmd_check)

    args = ap.parse_args()
    sys.exit(args.func(args) or 0)


if __name__ == "__main__":
    main()
