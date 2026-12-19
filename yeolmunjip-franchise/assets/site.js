/* 열문집 가맹모집 홈페이지 — 글자 크기 슬라이더 · 헤더 · 드로어 · 히어로 슬라이드 · 2트랙 탭 · FAQ · 자가진단 · 상담 폼 (ARCA 스타일, 2026-12-19) */
(function () {
  "use strict";

  /* 로컬 검증(127.0.0.1)일 때만 로컬 API로, 실서비스는 같은 오리진의 /yeolmunjip-api 로 */
  var API_BASE = (location.protocol === "file:" || /^(127\.0\.0\.1|localhost)$/.test(location.hostname))
    ? location.protocol + "//" + location.hostname + ":8797"
    : "/yeolmunjip-api";

  /* ───────── 글자 크기 슬라이더 (상단) ───────── */
  var range = document.getElementById("fontRange");
  var pctEl = document.getElementById("fontPct");
  var minus = document.getElementById("fontMinus");
  var plus = document.getElementById("fontPlus");
  var FONT_KEY = "ymjFontPct";

  function applyFont(pct) {
    pct = Math.max(90, Math.min(130, Math.round(Number(pct) / 5) * 5));
    document.documentElement.style.fontSize = (16 * pct / 100).toFixed(2) + "px";
    if (range) {
      range.value = String(pct);
      range.style.setProperty("--pct", ((pct - 90) / 40 * 100) + "%");
      range.setAttribute("aria-valuetext", pct + "퍼센트");
    }
    if (pctEl) pctEl.textContent = pct + "%";
    try { localStorage.setItem(FONT_KEY, String(pct)); } catch (e) {}
  }
  if (range) {
    var saved = 100;
    try { saved = Number(localStorage.getItem(FONT_KEY)) || 100; } catch (e) {}
    applyFont(saved);
    range.addEventListener("input", function () { applyFont(range.value); });
    if (minus) minus.addEventListener("click", function () { applyFont(Number(range.value) - 5); });
    if (plus) plus.addEventListener("click", function () { applyFont(Number(range.value) + 5); });
  }

  /* ───────── 헤더 · KPI 띠 ───────── */
  var hdr = document.getElementById("hdr");
  var strip = document.getElementById("kpiStrip");
  var hero = document.querySelector(".hero");
  function onScroll() {
    var y = window.scrollY || window.pageYOffset || 0;
    if (hdr) hdr.classList.toggle("is-scrolled", y > 24 && y < 10);
    if (strip) {
      var limit = hero ? hero.offsetHeight * 0.86 : 520;
      var show = y > limit && window.innerWidth > 1100;
      strip.classList.toggle("show", show);
      strip.setAttribute("aria-hidden", show ? "false" : "true");
    }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  onScroll();

  /* ───────── 전체화면 드로어 ───────── */
  var btn = document.getElementById("menuBtn");
  var drawer = document.getElementById("drawer");
  var scrim = document.getElementById("menuScrim");
  function setDrawer(open) {
    if (!btn || !drawer) return;
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    btn.setAttribute("aria-label", open ? "메뉴 닫기" : "메뉴 열기");
    drawer.classList.toggle("is-open", open);
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (scrim) scrim.hidden = !open;
    document.documentElement.style.overflow = open ? "hidden" : "";
  }
  if (btn && drawer) {
    btn.addEventListener("click", function () { setDrawer(!drawer.classList.contains("is-open")); });
    drawer.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", function () { setDrawer(false); }); });
    if (scrim) scrim.addEventListener("click", function () { setDrawer(false); });
    var closeBtn = document.getElementById("menuClose");
    if (closeBtn) closeBtn.addEventListener("click", function () { setDrawer(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setDrawer(false); });
  }

  /* ───────── 히어로 슬라이드 (5초 자동 · 호버/포커스 정지) ───────── */
  var slider = document.getElementById("heroSlider");
  if (slider) {
    var slides = Array.prototype.slice.call(slider.querySelectorAll(".hero-slide"));
    var dots = Array.prototype.slice.call(document.querySelectorAll("[data-hero-dot]"));
    var enEl = document.querySelector("[data-hero-en]");
    var titleEl = document.querySelector("[data-hero-title]");
    var descEl = document.querySelector("[data-hero-desc]");
    var ctaEl = document.querySelector("[data-hero-cta]");
    var cur = 0, timer = null, paused = false;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function show(i, user) {
      cur = (i + slides.length) % slides.length;
      slides.forEach(function (s, k) {
        var on = k === cur;
        s.classList.toggle("is-active", on);
        s.setAttribute("aria-hidden", on ? "false" : "true");
        s.setAttribute("tabindex", on ? "0" : "-1");
      });
      dots.forEach(function (d, k) {
        d.classList.toggle("is-active", k === cur);
        d.setAttribute("aria-selected", k === cur ? "true" : "false");
      });
      var s = slides[cur];
      if (enEl) enEl.textContent = s.getAttribute("data-en") || "";
      if (titleEl) titleEl.innerHTML = s.getAttribute("data-title") || "";
      if (descEl) descEl.textContent = s.getAttribute("data-desc") || "";
      if (ctaEl) {
        ctaEl.setAttribute("href", s.getAttribute("href") || "#");
        ctaEl.innerHTML = (s.getAttribute("data-cta") || "자세히 보기") + ' <span class="arrow" aria-hidden="true">→</span>';
      }
      if (user) { stop(); start(); }
    }
    function start() { if (reduce) return; stop(); timer = setInterval(function () { if (!paused) show(cur + 1, false); }, 5000); }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    dots.forEach(function (d) { d.addEventListener("click", function () { show(Number(d.getAttribute("data-hero-dot")), true); }); });
    slides.forEach(function (s) {
      s.setAttribute("tabindex", s.classList.contains("is-active") ? "0" : "-1");
      s.addEventListener("focus", function () { paused = true; });
      s.addEventListener("blur", function () { paused = false; });
    });
    slider.addEventListener("mouseenter", function () { paused = true; });
    slider.addEventListener("mouseleave", function () { paused = false; });
    document.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(cur - 1, true);
      if (e.key === "ArrowRight") show(cur + 1, true);
    });
    show(0, false);
    start();
  }

  /* ───────── 스크롤 등장 ───────── */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (reveals.length && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.1 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
  }

  /* ───────── 2트랙 탭 ───────── */
  var tabA = document.getElementById("tabA"), tabB = document.getElementById("tabB");
  var panelA = document.getElementById("panelA"), panelB = document.getElementById("panelB");
  function selectTrackTab(k) {
    if (!tabA || !tabB) return;
    var isA = k === "A";
    tabA.setAttribute("aria-selected", isA ? "true" : "false");
    tabB.setAttribute("aria-selected", isA ? "false" : "true");
    panelA.hidden = !isA;
    panelB.hidden = isA;
  }
  if (tabA && tabB) {
    tabA.addEventListener("click", function () { selectTrackTab("A"); });
    tabB.addEventListener("click", function () { selectTrackTab("B"); });
  }

  /* ───────── FAQ: 한 번에 하나만 열림 ───────── */
  var faqList = document.getElementById("faqList");
  if (faqList) {
    faqList.querySelectorAll("details").forEach(function (d) {
      d.addEventListener("toggle", function () {
        if (d.open) faqList.querySelectorAll("details").forEach(function (o) { if (o !== d) o.open = false; });
      });
    });
  }

  /* ───────── 자가진단 7문항 ───────── */
  var QUESTIONS = [
    { q: "운영 방식 — 어느 쪽이 더 가깝나요?", a: "매장에 직접 서서 운영하고 싶다", b: "자금을 내고 운영은 본사에 맡기고 싶다" },
    { q: "준비 자금 — 어느 범위에 가깝나요?", a: "1.5억~2억 정도로 시작할 수 있다", b: "5억 이상을 검토할 수 있다" },
    { q: "점포 — 어떤 규모를 보고 있나요?", a: "15~30평 소형 점포를 찾고 있다", b: "100평 이상 대형 공간을 보고 있다" },
    { q: "매출 구조 — 어느 쪽이 끌리나요?", a: "회전 — 객단가 × 회전수", b: "체류 — 객단가 × 체류" },
    { q: "역할 — 어떤 자리인가요?", a: "점주로서 직접 근무하고 관리한다", b: "경영 파트너로 자금·역할을 분담한다" },
    { q: "공간의 중심 — 어느 쪽인가요?", a: "홀 회전형, 룸이 없어도 된다", b: "프라이빗 룸과 코스가 중심이다" },
    { q: "상권 — 어디에 가깝나요?", a: "오피스 배후·주거 밀집 상권", b: "접대·가족 모임이 반복되는 코어 상권" }
  ];
  var diag = { i: 0, ans: [], done: false };
  var dq = document.getElementById("diagQ"), dOpts = document.getElementById("diagOpts"), dQText = document.getElementById("diagQText");
  var dProg = document.getElementById("diagProgress"), dBack = document.getElementById("diagBack"), dReset = document.getElementById("diagReset");
  function renderDiag() {
    if (!dq) return;
    if (diag.done) {
      var a = diag.ans.filter(function (x) { return x === "A"; }).length;
      var b = diag.ans.length - a;
      var track = a >= b ? "A" : "B";
      dProg.textContent = "결과";
      dQText.textContent = "";
      dOpts.style.gridTemplateColumns = "1fr";
      dOpts.innerHTML = "";
      var res = document.createElement("div");
      res.className = "diag-result";
      res.innerHTML = '<span class="badge">' + (track === "A" ? "점주형 · Track A" : "투자형 · Track B") + '</span>' +
        "<h4>" + (track === "A" ? "소형 회전형(가맹 창업) 문의가 맞습니다." : "대형 직영·지분형 문의가 맞습니다.") + "</h4>" +
        "<p>" + (track === "A"
          ? "점주가 직접 서는 15~30평 모델입니다. 이 결과는 두 트랙 중 어느 쪽 문의가 맞는지만 안내하며, 점수나 적합도를 평가하지 않습니다."
          : "100평 이상, 본사가 운영하고 자금은 함께 들어오는 모델입니다. 가맹 계약이 아닌 별도 구조이며 조건은 검토 절차에서 문서로 안내합니다.") + "</p>" +
        '<div class="row"><a class="btn btn-amber" href="#inquiry" data-track-link="' + track + '">' + (track === "A" ? "Track A로 상담 신청" : "Track B로 문의하기") + '</a>' +
        '<button type="button" class="diag-back" id="diagAgain">다시 진단하기</button></div>';
      dOpts.appendChild(res);
      dBack.hidden = true;
      dReset.hidden = true;
      bindTrackLinks(res);
      var again = document.getElementById("diagAgain");
      if (again) again.addEventListener("click", function () { diag = { i: 0, ans: [], done: false }; dOpts.style.gridTemplateColumns = ""; dReset.hidden = true; renderDiag(); });
      return;
    }
    var q = QUESTIONS[diag.i];
    dProg.textContent = (diag.i + 1) + " / " + QUESTIONS.length;
    dQText.textContent = q.q;
    dOpts.style.gridTemplateColumns = "";
    dOpts.innerHTML = "";
    [["A", q.a], ["B", q.b]].forEach(function (pair) {
      var b2 = document.createElement("button");
      b2.type = "button";
      b2.className = "diag-opt";
      b2.textContent = pair[1];
      b2.addEventListener("click", function () {
        diag.ans[diag.i] = pair[0];
        if (diag.i === QUESTIONS.length - 1) { diag.done = true; } else { diag.i += 1; }
        renderDiag();
      });
      dOpts.appendChild(b2);
    });
    dBack.hidden = diag.i === 0;
    dReset.hidden = true;
  }
  if (dBack) dBack.addEventListener("click", function () { if (diag.i > 0) { diag.i -= 1; diag.ans.length = diag.i; renderDiag(); } });
  if (dReset) dReset.addEventListener("click", function () { diag = { i: 0, ans: [], done: false }; renderDiag(); });
  renderDiag();

  /* ───────── 상담 폼 ───────── */
  var form = document.getElementById("leadForm");
  var msg = document.getElementById("leadMsg");
  var submit = document.getElementById("leadSubmit");
  var trackNote = document.getElementById("trackNote");
  var NOTE = {
    A: "상담 시 등록된 정보공개서와 인근 가맹점 현황문서를 교부합니다. 교부일로부터 14일 이상 숙려하실 수 있습니다.",
    B: "대형 직영·지분형은 가맹 계약이 아닙니다. 검토 절차와 조건은 별도 문서로 안내합니다."
  };
  var BTN = { A: "가맹 창업 상담 신청", B: "투자 문의하기" };

  function currentTrack() {
    var el = form && form.querySelector('input[name="track"]:checked');
    return el ? el.value : "A";
  }
  function syncTrack() {
    if (!form) return;
    var t = currentTrack();
    if (trackNote) trackNote.textContent = NOTE[t];
    if (submit && !submit.disabled) submit.textContent = BTN[t];
    form.querySelectorAll("[data-for]").forEach(function (el) {
      el.hidden = el.getAttribute("data-for") !== t;
    });
  }
  if (form) {
    form.querySelectorAll('input[name="track"]').forEach(function (r) { r.addEventListener("change", syncTrack); });
    syncTrack();
  }

  function bindTrackLinks(scope) {
    (scope || document).querySelectorAll("[data-track-link]").forEach(function (a) {
      if (a.dataset.trackBound) return;
      a.dataset.trackBound = "1";
      a.addEventListener("click", function () {
        var t = a.getAttribute("data-track-link");
        if (form) {
          var r = form.querySelector('input[name="track"][value="' + t + '"]');
          if (r) { r.checked = true; syncTrack(); }
        }
        if (a.getAttribute("href") === "#inquiry") {
          var target = document.getElementById("inquiry");
          if (target) setTimeout(function () { target.scrollIntoView({ behavior: "smooth", block: "start" }); }, 30);
        }
        setDrawer(false);
      });
    });
  }
  bindTrackLinks(document);

  function formatPhone(v) {
    var d = String(v || "").replace(/\D/g, "").slice(0, 11);
    if (d.length < 4) return d;
    if (d.length < 8) return d.slice(0, 3) + "-" + d.slice(3);
    if (d.length < 11) return d.slice(0, 3) + "-" + d.slice(3, d.length - 4) + "-" + d.slice(d.length - 4);
    return d.slice(0, 3) + "-" + d.slice(3, 7) + "-" + d.slice(7);
  }
  function utmParams() {
    var q = new URLSearchParams(location.search || "");
    var out = {};
    ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"].forEach(function (k) { if (q.get(k)) out[k] = q.get(k).slice(0, 120); });
    return out;
  }

  if (form) {
    var phone = document.getElementById("f-phone");
    if (phone) phone.addEventListener("input", function () { phone.value = formatPhone(phone.value); });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (msg) { msg.textContent = ""; msg.classList.remove("err"); }
      var fd = new FormData(form);
      if ((fd.get("hp_field") || "").toString().trim() !== "") { if (msg) msg.textContent = "잠시 후 다시 시도해 주세요."; return; }

      var track = fd.get("track") || "A";
      var data = {
        kind: "franchise",
        track: track,
        name: (fd.get("name") || "").toString().trim(),
        phone: (fd.get("phone") || "").toString().trim(),
        email: (fd.get("email") || "").toString().trim(),
        region: (fd.get("region") || "").toString().trim(),
        budget: track === "A" ? (fd.get("budget") || "").toString() : "",
        store: track === "A" ? (fd.get("store") || "").toString() : "",
        scale: track === "B" ? (fd.get("scale") || "").toString() : "",
        role: track === "B" ? (fd.get("role") || "").toString() : "",
        timing: (fd.get("timing") || "").toString(),
        source: (fd.get("source") || "").toString(),
        message: (fd.get("message") || "").toString().trim(),
        consent_privacy: !!fd.get("consent_privacy"),
        consent_marketing: !!fd.get("consent_marketing"),
        page_variant: "B",
        referrer: (document.referrer || "").slice(0, 300),
        landing: (location.pathname + location.search + "#inquiry").slice(0, 300)
      };
      Object.assign(data, utmParams());

      var miss = [];
      if (!data.name || data.name.length < 2) miss.push("name");
      if (!data.phone || data.phone.replace(/\D/g, "").length < 9) miss.push("phone");
      if (data.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) miss.push("email");
      if (!data.consent_privacy) miss.push("consent_privacy");
      if (miss.length) {
        if (msg) { msg.textContent = "성함·연락처·개인정보 동의를 확인해 주세요." + (miss.indexOf("email") >= 0 ? " (이메일 형식을 확인해 주세요.)" : ""); msg.classList.add("err"); }
        var first = form.querySelector('[name="' + miss[0] + '"]');
        if (first) first.focus();
        return;
      }

      submit.disabled = true;
      var orig = submit.textContent;
      submit.textContent = "접수 중…";
      fetch(API_BASE + "/leads", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(data)
      }).then(function (res) {
        return res.json().catch(function () { return { ok: false }; }).then(function (j) { return { status: res.status, body: j }; });
      }).then(function (r) {
        if ((r.status === 200 || r.status === 201) && r.body && r.body.ok && r.body.receipt_no) {
          var done = document.createElement("div");
          done.className = "form-done";
          done.id = "leadDone";
          done.innerHTML = '<p class="no">접수번호 ' + esc(r.body.receipt_no) + '</p>' +
            "<h4>상담 신청이 접수되었습니다.</h4>" +
            "<p>가맹사업팀이 1영업일 내에 연락드립니다 (평일 10:00~18:00).<br>급하시면 0507-1390-5402로 연락 주세요.</p>" +
            '<button type="button" class="again">새 상담 신청 작성</button>';
          form.hidden = true;
          form.parentNode.appendChild(done);
          done.querySelector(".again").addEventListener("click", function () {
            form.reset();
            syncTrack();
            form.hidden = false;
            done.remove();
            if (msg) msg.textContent = "";
          });
        } else if (r.status === 422) {
          if (msg) { msg.textContent = "필수 항목을 확인해 주세요."; msg.classList.add("err"); }
        } else if (r.status === 429) {
          if (msg) { msg.textContent = "잠시 후 다시 시도해 주세요."; msg.classList.add("err"); }
        } else {
          throw new Error("http_" + r.status);
        }
      }).catch(function () {
        if (msg) { msg.textContent = "접속이 원활하지 않습니다. 잠시 후 다시 시도하시거나 전화 0507-1390-5402로 연락 주세요."; msg.classList.add("err"); }
      }).then(function () {
        submit.disabled = false;
        submit.textContent = BTN[currentTrack()] || orig;
      });
    });
  }

  /* ───────── 개인정보처리방침 모달 (privacy.html 없이도 열림 · 미니앱 호환) ───────── */
  var pModal = document.getElementById("privacyModal");
  var pLast = null;
  function setPrivacy(open) {
    if (!pModal) return;
    if (open) {
      pLast = document.activeElement;
      pModal.hidden = false;
      document.documentElement.style.overflow = "hidden";
      var c = pModal.querySelector(".pmodal-close");
      if (c) c.focus();
    } else {
      pModal.hidden = true;
      document.documentElement.style.overflow = "";
      if (pLast && pLast.focus) pLast.focus();
    }
  }
  document.querySelectorAll("[data-privacy-open]").forEach(function (el) {
    el.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); setPrivacy(true); });
  });
  if (pModal) {
    pModal.querySelectorAll("[data-privacy-close]").forEach(function (el) { el.addEventListener("click", function () { setPrivacy(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !pModal.hidden) setPrivacy(false); });
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
})();
