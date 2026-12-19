/* 열문집 고객용 홈페이지 — 헤더·전체화면 드로어·히어로 슬라이드·문의 폼 (ARCA 스타일, 2026-12-19) */
(function () {
  "use strict";

  /* 로컬 검증(127.0.0.1)일 때만 로컬 API로, 실서비스는 같은 오리진의 /yeolmunjip-api 로 */
  var API_BASE = (location.protocol === "file:" || /^(127\.0\.0\.1|localhost)$/.test(location.hostname))
    ? location.protocol + "//" + location.hostname + ":8797"
    : "/yeolmunjip-api";

  var hdr = document.getElementById("hdr");
  function onScroll() {
    var y = window.scrollY || window.pageYOffset || 0;
    if (hdr) hdr.classList.toggle("is-scrolled", y > 24);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ── 전체화면 드로어 ── */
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
    drawer.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () { setDrawer(false); });
    });
    if (scrim) scrim.addEventListener("click", function () { setDrawer(false); });
    var closeBtn = document.getElementById("menuClose");
    if (closeBtn) closeBtn.addEventListener("click", function () { setDrawer(false); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) setDrawer(false);
    });
  }

  /* ── 히어로 슬라이드 (5초 자동 · 호버/포커스 정지 · reduced-motion 정지) ── */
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
        if (on) s.removeAttribute("tabindex"); else s.setAttribute("tabindex", "-1");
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
      if (user) restart();
    }
    function start() {
      if (reduce) return;
      stop();
      timer = setInterval(function () { if (!paused) show(cur + 1, false); }, 5000);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    function restart() { stop(); start(); }

    dots.forEach(function (d) {
      d.addEventListener("click", function () { show(Number(d.getAttribute("data-hero-dot")), true); });
    });
    slides.forEach(function (s) {
      // 이미지(슬라이드) 클릭 시 해당 상세로 이동 — 활성 슬라이드만 탭 가능
      s.setAttribute("tabindex", s.classList.contains("is-active") ? "0" : "-1");
      s.addEventListener("focus", function () { paused = true; });
      s.addEventListener("blur", function () { paused = false; });
    });
    slider.addEventListener("mouseenter", function () { paused = true; });
    slider.addEventListener("mouseleave", function () { paused = false; });
    // 키보드 좌우
    document.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(cur - 1, true);
      if (e.key === "ArrowRight") show(cur + 1, true);
    });
    show(0, false);
    start();
  }

  /* ── 스크롤 등장 ── */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (reveals.length && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.12 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
  }

  /* ── FAQ 한 번에 하나만 열림 ── */
  var faq = document.getElementById("faq");
  if (faq) {
    faq.querySelectorAll("details").forEach(function (d) {
      d.addEventListener("toggle", function () {
        if (d.open) faq.querySelectorAll("details").forEach(function (o) { if (o !== d) o.open = false; });
      });
    });
  }

  /* ── 문의 폼 ── */
  function utmParams() {
    var q = new URLSearchParams(location.search || "");
    var out = {};
    ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"].forEach(function (k) {
      if (q.get(k)) out[k] = q.get(k).slice(0, 120);
    });
    return out;
  }
  function formatPhone(v) {
    var d = String(v || "").replace(/\D/g, "").slice(0, 11);
    if (d.length < 4) return d;
    if (d.length < 8) return d.slice(0, 3) + "-" + d.slice(3);
    if (d.length < 11) return d.slice(0, 3) + "-" + d.slice(3, d.length - 4) + "-" + d.slice(d.length - 4);
    return d.slice(0, 3) + "-" + d.slice(3, 7) + "-" + d.slice(7);
  }
  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  var custForm = document.getElementById("custForm");
  if (custForm) {
    var msg = document.getElementById("cMsg");
    var submit = custForm.querySelector('button[type="submit"]');
    var phoneInput = custForm.querySelector('input[type="tel"]');
    if (phoneInput) phoneInput.addEventListener("input", function () { phoneInput.value = formatPhone(phoneInput.value); });

    custForm.addEventListener("submit", function (e) {
      e.preventDefault();
      if (msg) { msg.textContent = ""; msg.classList.remove("err"); }
      var fd = new FormData(custForm);
      if ((fd.get("hp_field") || "").toString().trim() !== "") { if (msg) msg.textContent = "잠시 후 다시 시도해 주세요."; return; }
      var data = {
        name: (fd.get("name") || "").toString().trim(),
        phone: (fd.get("phone") || "").toString().trim(),
        visit_date: (fd.get("visit_date") || "").toString(),
        party: (fd.get("party") || "").toString(),
        message: (fd.get("message") || "").toString().trim(),
        consent_privacy: !!fd.get("consent_privacy")
      };
      var miss = [];
      if (!data.name || data.name.length < 2) miss.push("name");
      if (!data.phone || data.phone.replace(/\D/g, "").length < 9) miss.push("phone");
      if (!data.message || data.message.length < 2) miss.push("message");
      if (!data.consent_privacy) miss.push("consent_privacy");
      if (miss.length) {
        if (msg) { msg.textContent = "성함·연락처·문의 내용·개인정보 동의를 확인해 주세요."; msg.classList.add("err"); }
        var first = custForm.querySelector('[name="' + miss[0] + '"]');
        if (first) first.focus();
        return;
      }
      var payload = Object.assign({ kind: "customer", page_variant: "A" }, data, utmParams(), {
        referrer: (document.referrer || "").slice(0, 300),
        landing: (location.pathname + location.search + "#inquiry").slice(0, 300)
      });
      if (submit) { submit.disabled = true; submit.dataset.label = submit.textContent; submit.textContent = "접수 중…"; }
      fetch(API_BASE + "/leads", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (res) {
        return res.json().catch(function () { return { ok: false }; }).then(function (j) { return { status: res.status, body: j }; });
      }).then(function (r) {
        if ((r.status === 200 || r.status === 201) && r.body && r.body.ok && r.body.receipt_no) {
          var wrap = document.createElement("div");
          wrap.className = "form-done";
          wrap.innerHTML = '<p class="no">접수번호 ' + escapeHtml(r.body.receipt_no) + '</p>' +
            '<h4>문의가 접수되었습니다.</h4>' +
            '<p>서현점에서 확인 후 남겨 주신 연락처로 연락드립니다. 급하신 문의는 0507-1390-5402로 연락 주세요.</p>' +
            '<button type="button" class="again">새 문의 작성</button>';
          custForm.hidden = true;
          custForm.parentNode.appendChild(wrap);
          wrap.querySelector(".again").addEventListener("click", function () {
            custForm.reset();
            custForm.hidden = false;
            wrap.remove();
            if (msg) msg.textContent = "";
          });
        } else if (r.status === 422) {
          if (msg) { msg.textContent = "성함·연락처·문의 내용·개인정보 동의를 확인해 주세요."; msg.classList.add("err"); }
        } else if (r.status === 429) {
          if (msg) { msg.textContent = "잠시 후 다시 시도해 주세요."; msg.classList.add("err"); }
        } else {
          throw new Error("http_" + r.status);
        }
      }).catch(function () {
        if (msg) { msg.textContent = "접속이 원활하지 않습니다. 잠시 후 다시 시도하시거나 전화 0507-1390-5402로 문의해 주세요."; msg.classList.add("err"); }
      }).then(function () {
        if (submit) { submit.disabled = false; submit.textContent = submit.dataset.label || "문의 남기기"; }
      });
    });
  }
  /* ── 개인정보처리방침 모달 (privacy.html 없이도 열림 · 미니앱 호환) ── */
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
})();
