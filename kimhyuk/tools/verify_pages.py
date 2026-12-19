# -*- coding: utf-8 -*-
"""Playwright 검증 — AI 서치넷 김혁 원장 원페이지(/kimhyuk/ 허브·가이드).
usage: python3 verify_pages.py <base_url> [outdir] [--shots]
  예) 로컬: python3 verify_pages.py http://127.0.0.1:8123/kimhyuk/
      라이브: python3 verify_pages.py https://3.35.184.209.sslip.io/kimhyuk/
"""
import asyncio
import os
import sys
from playwright.async_api import async_playwright

BASE = sys.argv[1].rstrip("/") + "/"
OUT = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else "/tmp/kh-shots"
SHOTS = "--shots" in sys.argv
os.makedirs(OUT, exist_ok=True)

PAGES = ["", "guides/", "guides/ai-sangkwon-bunseok/", "guides/smart-sangkwon-bunseok/",
         "guides/franchise-sangkwon-bunseok/", "guides/sangkwon-bunseok-vs-ai/"]


async def check(p, url, w, h, tag, shot=False):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
    pg = await ctx.new_page()
    errs, failed = [], []
    pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("requestfailed", lambda r: failed.append(r.url))
    resp = await pg.goto(url, wait_until="networkidle")
    await pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(200)
    res = await pg.evaluate("""() => {
      const de=document.documentElement;
      const over=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect(); return r.right>de.clientWidth+1 && getComputedStyle(e).position!=='fixed' && !e.closest('.tscroll') && !e.closest('.tabs-in') && !e.closest('.top-nav');}).map(e=>e.tagName+'.'+e.className).slice(0,6);
      const badImgs=[...document.images].filter(i=>!(i.complete && i.naturalWidth>0)).map(i=>i.src);
      const ld=[...document.querySelectorAll('script[type="application/ld+json"]')].map(s=>{try{const j=JSON.parse(s.textContent);return (j['@graph']?j['@graph']:[j]).map(n=>n['@type']);}catch(e){return 'ERR '+e;}});
      const ctas=[...document.querySelectorAll('a[data-cta]')].map(a=>({cta:a.getAttribute('data-cta'), href:a.getAttribute('href'), utm:a.getAttribute('href').includes('utm_source=sub')}));
      return {scrollW:de.scrollWidth, clientW:de.clientWidth, over, badImgs, ld, ctas,
              h1:document.querySelectorAll('h1').length, title:document.title,
              canonical:document.querySelector('link[rel=canonical]')?.href,
              details:document.querySelectorAll('details').length,
              checks:document.querySelectorAll('.checklist input').length,
              tables:document.querySelectorAll('table').length,
              tabs:document.querySelectorAll('.tab').length,
              tabsActive:document.querySelector('.tab.active')?.textContent.trim(),
              trackApi:document.documentElement.innerHTML.includes('/searchnet/api/track') || document.documentElement.innerHTML.includes('/searchnet/px.js')};
    }""")
    if shot:
        name = (url.replace(BASE, "").strip("/").replace("/", "-") or "hub")
        await pg.screenshot(path=os.path.join(OUT, "%s-%s-top.png" % (name, tag)))
        await pg.screenshot(path=os.path.join(OUT, "%s-%s-full.png" % (name, tag)), full_page=True)
    ok = (resp.status == 200 and res["h1"] == 1 and res["scrollW"] == res["clientW"]
          and not res["badImgs"] and not errs and not failed
          and all(c["utm"] for c in res["ctas"]))
    print("== %s [%s %dx%d] HTTP %s %s" % (url.replace(BASE, "/kimhyuk/"), tag, w, h, resp.status, "OK" if ok else "CHECK"))
    print("   title:", res["title"][:70], "| h1:", res["h1"], "| tabs:", res["tabs"], "active:", res["tabsActive"])
    print("   width:", res["scrollW"], "/", res["clientW"], "| overflow:", res["over"])
    print("   tables:", res["tables"], "| details:", res["details"], "| checkboxes:", res["checks"], "| ld:", res["ld"])
    print("   ctas:", len(res["ctas"]), "utm ok:", sum(1 for c in res["ctas"] if c["utm"]), "| track:", res["trackApi"])
    print("   badImgs:", res["badImgs"], "| console err:", errs[:3], "| failed:", failed[:3])
    await b.close()
    return ok


async def main():
    all_ok = True
    async with async_playwright() as p:
        for path in PAGES:
            for (w, h, tag) in ((390, 844, "m"), (1440, 900, "d")):
                all_ok &= await check(p, BASE + path, w, h, tag, shot=SHOTS)
    print("RESULT:", "ALL OK" if all_ok else "SOME CHECK FAILED")


asyncio.run(main())
