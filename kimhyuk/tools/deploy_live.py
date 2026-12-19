#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 서치넷(AI Search Net) — 라이브 서버(3.35.184.209.sslip.io) 동기화 스크립트
============================================================================
1) `build_guide.py build --live --out <tmp>` 로 라이브 기준(/kimhyuk/ 절대 URL) 빌드
2) /opt/lk-web/kimhyuk/ 교체 (기존 폴더는 /tmp 에 tar 백업)
3) 호스트 루트 `/opt/lk-web/sitemap.xml` · `llms.txt` 에 /kimhyuk/ 가이드 항목 병합(백업)
4) HTTP 200 검증, IndexNow 전송

※ 트래킹 비콘은 「📊 원페이지 SEO·GEO 로그·UTM 관제 미니앱」이 구축한 단일 공개 수신지
   https://3.35.184.209.sslip.io/searchnet/api/track 를 그대로 사용합니다(별도 서비스 없음).

usage:
  python3 kimhyuk/tools/deploy_live.py                 # 사이트 동기화 + 검증 + IndexNow
  python3 kimhyuk/tools/deploy_live.py --no-indexnow
"""
import argparse
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HOST = "3.35.184.209"
KEY = os.path.expanduser("~/.ssh/lightsail-seoul.pem")
LIVE_ORIGIN = "https://3.35.184.209.sslip.io"
LIVE_BASE = LIVE_ORIGIN + "/kimhyuk/"
GH_BASE = "https://dkd90000.github.io/kimhyuk-blog-tool/kimhyuk/"
INDEXNOW_KEY = "e1d36e3c1443b1f4f1341ea77bd1f0f4"

BEGIN = "<!-- KH-GUIDES:BEGIN -->"
END = "<!-- KH-GUIDES:END -->"


def connect():
    import paramiko
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="ubuntu", pkey=paramiko.RSAKey.from_private_key_file(KEY), timeout=25)
    return c


def run(c, cmd, quiet=False, timeout=180):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    out = o.read().decode("utf-8", "ignore")
    err = e.read().decode("utf-8", "ignore")
    rc = o.channel.recv_exit_status()
    if not quiet:
        print("$", cmd[:160], "->", rc)
        if out.strip():
            print(out.strip()[:1500])
        if err.strip():
            print("ERR:", err.strip()[:600])
    return rc, out, err


def sftp_put_text(c, text, remote_tmp):
    s = c.open_sftp()
    with s.open(remote_tmp, "wb") as f:
        f.write(text.encode("utf-8"))
    s.close()


def local_build_live():
    import shutil
    tmp = tempfile.mkdtemp(prefix="kh-live-")
    subprocess.run([sys.executable, os.path.join(HERE, "build_guide.py"), "build", "--live", "--out", tmp],
                   check=True)
    # 정적 자산(assets/)은 리포지토리 원본에서 함께 복사 (빌드 산출물에는 페이지·sitemap·llms 만 있음)
    shutil.copytree(os.path.join(ROOT, "kimhyuk", "assets"), os.path.join(tmp, "kimhyuk", "assets"),
                    dirs_exist_ok=True)
    return tmp


def sync_site(c, tmp):
    src = os.path.join(tmp, "kimhyuk")
    ts = time.strftime("%Y%m%d-%H%M%S")
    buf = io.BytesIO()
    def _skip_tools(ti):
        return None if "/tools" in ti.name else ti
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        tf.add(src, arcname="kimhyuk", filter=_skip_tools)
    buf.seek(0)
    s = c.open_sftp()
    s.putfo(buf, "/tmp/kh-live-%s.tgz" % ts)
    s.close()
    # 기존 백업
    run(c, "sudo tar -czf /tmp/kimhyuk-backup-%s.tgz -C /opt/lk-web kimhyuk 2>/dev/null || true" % ts, quiet=True)
    run(c, "rm -rf /tmp/kh-live-ext && mkdir -p /tmp/kh-live-ext && tar -xzf /tmp/kh-live-%s.tgz -C /tmp/kh-live-ext && find /tmp/kh-live-ext -maxdepth 3 -type f | head -30" % ts)
    run(c, "sudo rm -rf /opt/lk-web/kimhyuk && sudo mkdir -p /opt/lk-web/kimhyuk && "
           "sudo cp -r /tmp/kh-live-ext/kimhyuk/. /opt/lk-web/kimhyuk/ && sudo chown -R root:root /opt/lk-web/kimhyuk && "
           "sudo find /opt/lk-web/kimhyuk -type d -exec chmod 755 {} + && sudo find /opt/lk-web/kimhyuk -type f -exec chmod 644 {} + && "
           "sudo ls -la /opt/lk-web/kimhyuk /opt/lk-web/kimhyuk/guides")
    return ts


def merge_root_sitemap(c, tmp):
    """호스트 루트 sitemap.xml 에서 /kimhyuk/ 관련 <url> 만 새 것으로 교체."""
    rc, cur, _ = run(c, "cat /opt/lk-web/sitemap.xml", quiet=True)
    rc2, new_sm, _ = run(c, "cat /dev/null", quiet=True)  # placeholder
    new_sm = open(os.path.join(tmp, "kimhyuk", "sitemap.xml"), encoding="utf-8").read()
    blocks = re.findall(r"  <url>\n.*?</url>\n", new_sm, flags=re.S)
    kh_blocks = [b for b in blocks if "/kimhyuk/" in b]
    # 기존에서 /kimhyuk/ 블록 제거
    cur_blocks = re.findall(r"\s*<url>.*?</url>", cur, flags=re.S)
    kept = [b for b in cur_blocks if "/kimhyuk/" not in b]
    head_m = re.search(r"^(.*?<urlset[^>]*>)", cur, flags=re.S)
    head = head_m.group(1) if head_m else '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    out = head.rstrip("\n") + "\n" + "".join(kh_blocks) + "".join(b if b.endswith("\n") else b + "\n" for b in kept) + "</urlset>\n"
    ts = time.strftime("%Y%m%d-%H%M%S")
    run(c, "sudo cp /opt/lk-web/sitemap.xml /tmp/sitemap.xml.bak-kh-%s" % ts, quiet=True)
    sftp_put_text(c, out, "/tmp/sitemap.xml.new")
    run(c, "sudo cp /tmp/sitemap.xml.new /opt/lk-web/sitemap.xml && sudo cp /tmp/sitemap.xml.new /opt/lk-web/sitemap_index.xml && "
           "sudo chmod 644 /opt/lk-web/sitemap.xml /opt/lk-web/sitemap_index.xml && echo sitemap-merged")
    print("루트 sitemap.xml 병합: /kimhyuk/ 블록 %d개 + 나머지 %d개" % (len(kh_blocks), len(kept)))


def merge_root_llms(c, tmp):
    rc, cur, _ = run(c, "cat /opt/lk-web/llms.txt", quiet=True)
    live_llms = open(os.path.join(tmp, "kimhyuk", "llms.txt"), encoding="utf-8").read()
    # 생성된 llms 에서 '## 칼럼·가이드' 이후 본문을 섹션으로
    m = re.search(r"(## 칼럼·가이드.*?)(\n## 인용 표기)", live_llms, flags=re.S)
    sec = m.group(1) if m else live_llms
    block = "\n" + BEGIN + "\n## AI 서치넷 — 키워드별 원페이지 가이드 (/kimhyuk/guides/)\n" + sec.strip() + "\n" + END + "\n"
    cur2 = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", cur, flags=re.S).rstrip() + "\n"
    out = cur2 + block
    ts = time.strftime("%Y%m%d-%H%M%S")
    run(c, "sudo cp /opt/lk-web/llms.txt /tmp/llms.txt.bak-kh-%s" % ts, quiet=True)
    sftp_put_text(c, out, "/tmp/llms.txt.new")
    run(c, "sudo cp /tmp/llms.txt.new /opt/lk-web/llms.txt && sudo chmod 644 /opt/lk-web/llms.txt && echo llms-merged")


def verify_live(tmp):
    paths = ["/kimhyuk/", "/kimhyuk/guides/"]
    gdir = os.path.join(tmp, "kimhyuk", "guides")
    for d in sorted(os.listdir(gdir)):
        if os.path.isdir(os.path.join(gdir, d)):
            paths.append("/kimhyuk/guides/%s/" % d)
    paths += ["/kimhyuk/llms.txt", "/kimhyuk/sitemap.xml", "/sitemap.xml", "/llms.txt"]
    ok = True
    for p in paths:
        url = LIVE_ORIGIN + p
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "kh-deploy-verify/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
                ln = len(r.read())
        except Exception as e:
            code, ln = getattr(e, "code", "ERR"), 0
        print("  %s %s (%s bytes)" % (code, url, ln))
        if code != 200:
            ok = False
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-indexnow", action="store_true")
    ap.add_argument("--skip-site", action="store_true")
    args = ap.parse_args()

    tmp = local_build_live()
    c = connect()
    try:
        if not args.skip_site:
            ts = sync_site(c, tmp)
            print("사이트 동기화 완료 (backup /tmp/kimhyuk-backup-%s.tgz)" % ts)
            merge_root_sitemap(c, tmp)
            merge_root_llms(c, tmp)
        ok = verify_live(tmp)
        print("verify:", "ALL 200" if ok else "FAIL 있음")
    finally:
        c.close()

    if not args.no_indexnow:
        sys.path.insert(0, HERE)
        import build_guide as bg
        guides = bg.load_guides()
        print("IndexNow(live):", bg.submit_indexnow(guides, bg.LIVE_BASE))
        print("IndexNow(gh):", bg.submit_indexnow(
            guides, bg.GH_BASE,
            key_location="https://dkd90000.github.io/kimhyuk-blog-tool/%s.txt" % INDEXNOW_KEY))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
