/* ESG 로컬환경 사회적협동조합 — 홈페이지 시안 인터랙션 (2026.12) */
(function () {
  'use strict';

  var doc = document;
  var root = doc.documentElement;

  /* ── Header state + scroll progress ─────────────────── */
  var header = doc.querySelector('.site-header');
  var progress = doc.querySelector('.scroll-progress');

  function onScroll() {
    var y = window.scrollY || window.pageYOffset;
    if (header) header.classList.toggle('is-scrolled', y > 8);
    if (progress) {
      var max = doc.documentElement.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? Math.min(1, Math.max(0, y / max)) : 0;
      progress.style.width = (ratio * 100).toFixed(2) + '%';
    }
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  onScroll();

  /* ── Reveal on scroll ───────────────────────────────── */
  var revealEls = Array.prototype.slice.call(doc.querySelectorAll('.reveal'));
  if ('IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var revealIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          revealIO.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -6% 0px' });
    revealEls.forEach(function (el) { revealIO.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add('is-visible'); });
  }

  /* ── Hero ESG 쇼케이스 (2.5초 자동 · 오버랩 겹침 전환 + 수동 전환) ── */
  var heroSlides = Array.prototype.slice.call(doc.querySelectorAll('[data-hero-slide]'));
  var heroDots = Array.prototype.slice.call(doc.querySelectorAll('[data-hero-dot]'));
  var heroKicker = doc.querySelector('[data-hero-kicker]');
  var heroLine = doc.querySelector('[data-hero-line]');
  var heroFigure = doc.querySelector('.hero-visual');
  var heroIndex = 0;
  var heroTimer = null;
  var heroLeaveTimers = {};
  var heroHover = false;
  var heroFocus = false;
  var HERO_INTERVAL = 2500;
  var HERO_LEAVE_MS = 880;
  var heroMotion = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };

  function clearHeroLeaveTimer(i) {
    if (heroLeaveTimers[i]) { window.clearTimeout(heroLeaveTimers[i]); heroLeaveTimers[i] = null; }
  }

  function showHeroSlide(next) {
    if (!heroSlides.length) return;
    var prevIndex = heroIndex;
    heroIndex = ((next % heroSlides.length) + heroSlides.length) % heroSlides.length;
    heroSlides.forEach(function (slide, i) {
      var on = i === heroIndex;
      if (on) {
        clearHeroLeaveTimer(i);
        slide.classList.remove('is-leaving');
        slide.classList.add('is-active');
        slide.removeAttribute('aria-hidden');
      } else {
        if (slide.classList.contains('is-active')) {
          /* 나가는 슬라이드는 z-index:1 로 아래에 그대로 남아, 새 슬라이드(z-index:2)가 그 위를 겹쳐 덮는다 */
          slide.classList.remove('is-active');
          slide.classList.add('is-leaving');
          clearHeroLeaveTimer(i);
          (function (idx) {
            heroLeaveTimers[idx] = window.setTimeout(function () {
              heroSlides[idx].classList.remove('is-leaving');
              heroLeaveTimers[idx] = null;
            }, HERO_LEAVE_MS);
          })(i);
        }
        slide.setAttribute('aria-hidden', 'true');
      }
    });
    heroDots.forEach(function (dot, i) {
      var on = i === heroIndex;
      dot.classList.toggle('is-active', on);
      dot.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var cur = heroSlides[heroIndex];
    if (heroKicker && cur.getAttribute('data-kicker')) heroKicker.textContent = cur.getAttribute('data-kicker');
    if (heroLine && cur.getAttribute('data-line')) heroLine.textContent = cur.getAttribute('data-line');
  }

  function stopHeroTimer() {
    if (heroTimer) { window.clearInterval(heroTimer); heroTimer = null; }
  }

  function startHeroTimer() {
    stopHeroTimer();
    if (heroMotion.matches || heroHover || heroFocus || doc.hidden || heroSlides.length < 2) return;
    heroTimer = window.setInterval(function () { showHeroSlide(heroIndex + 1); }, HERO_INTERVAL);
  }

  if (heroSlides.length) {
    heroDots.forEach(function (dot) {
      dot.addEventListener('click', function () {
        showHeroSlide(parseInt(dot.getAttribute('data-hero-dot'), 10) || 0);
        startHeroTimer();
      });
    });
    var heroPrev = doc.querySelector('[data-hero-prev]');
    var heroNext = doc.querySelector('[data-hero-next]');
    if (heroPrev) heroPrev.addEventListener('click', function () { showHeroSlide(heroIndex - 1); startHeroTimer(); });
    if (heroNext) heroNext.addEventListener('click', function () { showHeroSlide(heroIndex + 1); startHeroTimer(); });
    if (heroFigure) {
      heroFigure.addEventListener('mouseenter', function () { heroHover = true; stopHeroTimer(); });
      heroFigure.addEventListener('mouseleave', function () { heroHover = false; startHeroTimer(); });
      heroFigure.addEventListener('focusin', function () { heroFocus = true; stopHeroTimer(); });
      heroFigure.addEventListener('focusout', function () { heroFocus = false; startHeroTimer(); });
      heroFigure.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft') { e.preventDefault(); showHeroSlide(heroIndex - 1); startHeroTimer(); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); showHeroSlide(heroIndex + 1); startHeroTimer(); }
      });
    }
    doc.addEventListener('visibilitychange', function () { if (doc.hidden) stopHeroTimer(); else startHeroTimer(); });
    if (heroMotion.addEventListener) {
      heroMotion.addEventListener('change', function () { if (heroMotion.matches) stopHeroTimer(); else startHeroTimer(); });
    }
    showHeroSlide(0);
    startHeroTimer();
  }

  /* ── Scroll spy (nav + bottom quick tabs) ───────────── */
  var navLinks = Array.prototype.slice.call(doc.querySelectorAll('.main-nav a[data-nav]'));
  var quickLinks = Array.prototype.slice.call(doc.querySelectorAll('.quick-tabs a[data-quick]'));
  var spyIds = [];
  navLinks.forEach(function (a) { spyIds.push(a.getAttribute('data-nav')); });
  quickLinks.forEach(function (a) { if (spyIds.indexOf(a.getAttribute('data-quick')) === -1) spyIds.push(a.getAttribute('data-quick')); });
  var spySections = spyIds.map(function (id) { return doc.getElementById(id); }).filter(Boolean);

  function setActiveNav(id) {
    navLinks.forEach(function (a) {
      a.classList.toggle('is-active', a.getAttribute('data-nav') === id);
    });
    quickLinks.forEach(function (a) {
      var on = a.getAttribute('data-quick') === id;
      a.classList.toggle('is-active', on);
      if (on) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  }

  if ('IntersectionObserver' in window && spySections.length) {
    var spyIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) setActiveNav(entry.target.id);
      });
    }, { rootMargin: '-42% 0px -52% 0px', threshold: 0 });
    spySections.forEach(function (sec) { spyIO.observe(sec); });
  }

  /* ── Quick tabs: same-hash re-click scrolls again ───── */
  quickLinks.forEach(function (a) {
    a.addEventListener('click', function (e) {
      var id = a.getAttribute('data-quick');
      var target = id && doc.getElementById(id);
      if (!target) return;
      if (location.hash === '#' + id) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

  /* ── Mobile menu ────────────────────────────────────── */
  var menuToggle = doc.querySelector('.menu-toggle');
  var mobileMenu = doc.getElementById('mobile-menu');
  var scrim = doc.querySelector('.menu-scrim');
  var closeBtns = Array.prototype.slice.call(doc.querySelectorAll('[data-menu-close]'));

  function openMenu() {
    if (!mobileMenu) return;
    mobileMenu.classList.add('is-open');
    mobileMenu.setAttribute('aria-hidden', 'false');
    if (scrim) scrim.hidden = false;
    if (menuToggle) {
      menuToggle.setAttribute('aria-expanded', 'true');
      menuToggle.setAttribute('aria-label', '메뉴 닫기');
    }
    doc.body.style.overflow = 'hidden';
    var first = mobileMenu.querySelector('a');
    if (first) window.setTimeout(function () { first.focus(); }, 120);
  }

  function closeMenu(returnFocus) {
    if (!mobileMenu) return;
    mobileMenu.classList.remove('is-open');
    mobileMenu.setAttribute('aria-hidden', 'true');
    if (scrim) scrim.hidden = true;
    if (menuToggle) {
      menuToggle.setAttribute('aria-expanded', 'false');
      menuToggle.setAttribute('aria-label', '메뉴 열기');
      if (returnFocus) menuToggle.focus();
    }
    if (!modalOpen) doc.body.style.overflow = '';
  }

  if (menuToggle && mobileMenu) {
    menuToggle.addEventListener('click', function () {
      if (mobileMenu.classList.contains('is-open')) closeMenu(true);
      else openMenu();
    });
    closeBtns.forEach(function (btn) {
      btn.addEventListener('click', function () { closeMenu(true); });
    });
    Array.prototype.slice.call(mobileMenu.querySelectorAll('a')).forEach(function (a) {
      a.addEventListener('click', function () { closeMenu(false); });
    });
  }

  /* ── Archive filter ─────────────────────────────────── */
  var filterTabs = Array.prototype.slice.call(doc.querySelectorAll('.filter-tab'));
  var archiveItems = Array.prototype.slice.call(doc.querySelectorAll('.archive-item'));
  var archiveEmpty = doc.getElementById('archive-empty');

  filterTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      var f = tab.getAttribute('data-filter');
      filterTabs.forEach(function (t) {
        var active = t === tab;
        t.classList.toggle('is-active', active);
        t.setAttribute('aria-selected', active ? 'true' : 'false');
      });
      var shown = 0;
      archiveItems.forEach(function (item) {
        var match = f === 'all' || item.getAttribute('data-cat') === f;
        item.classList.toggle('is-hidden', !match);
        if (match) shown += 1;
      });
      if (archiveEmpty) archiveEmpty.hidden = shown > 0;
    });
  });

  /* ── Toast ──────────────────────────────────────────── */
  var toast = doc.getElementById('toast');
  var toastTimer = null;
  function showToast(msg, ms) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add('is-show');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { toast.classList.remove('is-show'); }, ms || 3200);
  }

  /* ── Contact form: validation + server receipt ───── */
  var API_BASE = (location.protocol === 'file:') ? 'http://127.0.0.1:8796' : (location.hostname === '3.35.184.209.sslip.io' ? '/localesglab-api' : 'https://3.35.184.209.sslip.io/localesglab-api');
  var form = doc.getElementById('request-form');
  var modal = doc.getElementById('receipt-modal');
  var modalNo = doc.getElementById('receipt-no');
  var modalSummary = doc.getElementById('modal-summary');
  var modalConfirm = doc.getElementById('modal-confirm');
  var modalOpen = false;
  var lastFocus = null;
  var justSubmitted = false;

  var FIELDS = {
    org: { el: doc.getElementById('f-org'), err: doc.getElementById('err-org'), msg: '기관명을 입력해 주세요.' },
    name: { el: doc.getElementById('f-name'), err: doc.getElementById('err-name'), msg: '담당자 성명을 입력해 주세요.' },
    contact: { el: doc.getElementById('f-contact'), err: doc.getElementById('err-contact'), msg: '연락처를 입력해 주세요.' },
    message: { el: doc.getElementById('f-message'), err: doc.getElementById('err-message'), msg: '문의 내용을 입력해 주세요.' },
    agree: { el: doc.getElementById('f-agree'), err: doc.getElementById('err-agree'), msg: '개인정보 수집·이용에 동의해 주세요.' }
  };
  var errTopic = doc.getElementById('err-topic');

  function getTopic() {
    var checked = form ? form.querySelector('input[name="topic"]:checked') : null;
    return checked ? checked.value : '';
  }

  function setError(key, message) {
    var f = FIELDS[key];
    if (!f || !f.el) return;
    if (f.err) {
      f.err.textContent = message;
      f.err.hidden = false;
    }
    f.el.setAttribute('aria-invalid', 'true');
  }

  function clearError(key) {
    var f = FIELDS[key];
    if (!f || !f.el) return;
    if (f.err) f.err.hidden = true;
    f.el.removeAttribute('aria-invalid');
  }

  function setTopicError(show) {
    if (!errTopic) return;
    errTopic.textContent = show ? '문의 분야를 하나 선택해 주세요.' : '';
    errTopic.hidden = !show;
  }

  function clearAllErrors() {
    Object.keys(FIELDS).forEach(clearError);
    setTopicError(false);
  }

  function validate() {
    clearAllErrors();
    var firstInvalid = null;
    var checks = [
      ['org', FIELDS.org.el.value.trim() !== ''],
      ['name', FIELDS.name.el.value.trim() !== ''],
      ['contact', (function () { var v = FIELDS.contact.el.value.trim(); return v.length >= 5; })()],
      ['message', FIELDS.message.el.value.trim() !== '']
    ];
    checks.forEach(function (c) {
      if (!c[1]) {
        var key = c[0];
        var msg = FIELDS[key].msg;
        if (key === 'contact' && FIELDS.contact.el.value.trim() !== '') msg = '연락처를 정확히 입력해 주세요. (5자 이상)';
        setError(key, msg);
        if (!firstInvalid) firstInvalid = FIELDS[key].el;
      }
    });

    if (!getTopic()) {
      setTopicError(true);
      if (!firstInvalid) firstInvalid = form.querySelector('input[name="topic"]');
    }
    if (!FIELDS.agree.el.checked) {
      setError('agree', FIELDS.agree.msg);
      if (!firstInvalid) firstInvalid = FIELDS.agree.el;
    }
    return firstInvalid;
  }

  function resetFormState() {
    if (!form) return;
    form.reset();
    clearAllErrors();
  }

  function makeReceiptNo() {
    var d = new Date();
    var yy = String(d.getFullYear()).slice(-2);
    var mm = String(d.getMonth() + 1);
    var dd = String(d.getDate());
    if (mm.length < 2) mm = '0' + mm;
    if (dd.length < 2) dd = '0' + dd;
    var rand = String(Math.floor(1000 + Math.random() * 9000));
    return 'ESG-' + yy + mm + dd + '-' + rand;
  }

  function addSummaryRow(dt, dd) {
    var row = doc.createElement('div');
    var dtEl = doc.createElement('dt');
    var ddEl = doc.createElement('dd');
    dtEl.textContent = dt;
    ddEl.textContent = dd;
    row.appendChild(dtEl);
    row.appendChild(ddEl);
    modalSummary.appendChild(row);
  }

  function openModal() {
    if (!modal) return;
    modalOpen = true;
    lastFocus = doc.activeElement;
    modal.hidden = false;
    doc.body.classList.add('modal-open');
    doc.body.style.overflow = 'hidden';
    window.setTimeout(function () { if (modalConfirm) modalConfirm.focus(); }, 60);
  }

  function closeModal() {
    if (!modal || !modalOpen) return;
    modalOpen = false;
    modal.hidden = true;
    doc.body.classList.remove('modal-open');
    doc.body.style.overflow = '';
    if (justSubmitted) {
      justSubmitted = false;
      resetFormState();
      showToast('문의가 접수되었습니다. 담당자가 확인 후 연락드리겠습니다.');
    }
    if (lastFocus && typeof lastFocus.focus === 'function') lastFocus.focus();
  }

  if (form) {
    // live error clearing
    ['org', 'name', 'contact', 'message'].forEach(function (key) {
      var el = FIELDS[key].el;
      if (!el) return;
      el.addEventListener('input', function () { if (el.getAttribute('aria-invalid') === 'true') clearError(key); });
    });
    FIELDS.agree.el.addEventListener('change', function () {
      if (FIELDS.agree.el.checked) clearError('agree');
    });
    Array.prototype.slice.call(form.querySelectorAll('input[name="topic"]')).forEach(function (r) {
      r.addEventListener('change', function () { setTopicError(false); });
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var firstInvalid = validate();
      if (firstInvalid) {
        if (firstInvalid.focus) firstInvalid.focus({ preventScroll: false });
        showToast('입력하지 않았거나 확인이 필요한 항목이 있습니다.', 2600);
        return;
      }

      var org = FIELDS.org.el.value.trim();
      var name = FIELDS.name.el.value.trim();
      var roleEl = doc.getElementById('f-role');
      var role = roleEl ? roleEl.value.trim() : '';
      var contact = FIELDS.contact.el.value.trim();
      var whenEl = doc.getElementById('f-when');
      var when = whenEl && whenEl.value ? whenEl.value : '미정 (협의)';
      var message = FIELDS.message.el.value.trim();
      var topic = getTopic();

      var payload = { org: org, name: name, role: role, contact: contact, topic: topic, when: when, message: message };
      var submitBtn = form.querySelector('button[type="submit"]');
      var submitLabel = submitBtn ? submitBtn.innerHTML : '';
      if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = '접수 중…'; }

      fetch(API_BASE + '/inquiries', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(function (r) {
          return r.json().catch(function () { return {}; }).then(function (d) {
            return { ok: r.ok, status: r.status, data: d };
          });
        })
        .then(function (res) {
          if (!res.ok || !res.data || !res.data.ok) {
            var err = (res.data && res.data.error) || ('HTTP ' + res.status);
            if (err === 'rate_limited') throw new Error('잠시 후 다시 시도해 주세요.');
            if (err === 'missing_fields') throw new Error('필수 항목을 확인해 주세요.');
            throw new Error('failed');
          }
          var receipt = res.data.receipt_no || makeReceiptNo();
          if (modalSummary) modalSummary.innerHTML = '';
          if (modalNo) modalNo.textContent = receipt;
          addSummaryRow('기관명', org);
          addSummaryRow('담당자', role ? name + ' / ' + role : name);
          addSummaryRow('연락처', contact);
          addSummaryRow('문의 분야', topic);
          addSummaryRow('예상 일정', when);
          addSummaryRow('문의 내용', message.length > 140 ? message.slice(0, 140) + '…' : message);
          justSubmitted = true;
          openModal();
        })
        .catch(function (err) {
          showToast((err && err.message && err.message !== 'failed') ? err.message : '문의 접수에 실패했습니다. 잠시 후 다시 시도해 주세요.', 3600);
        })
        .then(function () {
          if (submitBtn) { submitBtn.disabled = false; submitBtn.innerHTML = submitLabel; }
        });
    });
  }

  if (modal) {
    Array.prototype.slice.call(modal.querySelectorAll('[data-close-modal]')).forEach(function (el) {
      el.addEventListener('click', closeModal);
    });
    modal.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var focusables = Array.prototype.slice.call(modal.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')).filter(function (el) { return !el.disabled && el.offsetParent !== null; });
      if (!focusables.length) return;
      var first = focusables[0];
      var last = focusables[focusables.length - 1];
      if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
  }

  doc.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (articleOpen) closeArticle();
      else if (modalOpen) closeModal();
      else if (mobileMenu && mobileMenu.classList.contains('is-open')) closeMenu(true);
    }
  });

  /* ── Prefill helper (package / qualification / article CTA) ── */
  function applyPrefill(value, label) {
    var target = null;
    Array.prototype.slice.call(doc.querySelectorAll('input[name="topic"]')).forEach(function (r) {
      if (r.value === value) {
        r.checked = true;
        target = r;
      }
    });
    if (target) {
      setTopicError(false);
      target.dispatchEvent(new Event('change', { bubbles: true }));
    }
    var contactSec = doc.getElementById('contact');
    if (contactSec) contactSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    window.setTimeout(function () {
      if (FIELDS.org.el) FIELDS.org.el.focus({ preventScroll: true });
    }, 650);
    showToast('문의 분야에 「' + (label || value) + '」를 선택했습니다. 기관명을 입력해 주세요.', 3600);
  }

  Array.prototype.slice.call(doc.querySelectorAll('[data-prefill-topic]')).forEach(function (btn) {
    btn.addEventListener('click', function () {
      applyPrefill(btn.getAttribute('data-prefill-topic'), btn.getAttribute('data-prefill-label'));
    });
  });

  /* ── Insight article modal ─────────────────────────── */
  var articleModal = doc.getElementById('article-modal');
  var articleContent = doc.getElementById('article-content');
  var articlePanel = articleModal ? articleModal.querySelector('.art-panel') : null;
  var articleOpen = false;
  var articleLastFocus = null;

  function closeArticle() {
    if (!articleModal || !articleOpen) return;
    articleOpen = false;
    articleModal.hidden = true;
    doc.body.classList.remove('art-open');
    doc.body.style.overflow = '';
    if (articleContent) articleContent.innerHTML = '';
    if (articleLastFocus && typeof articleLastFocus.focus === 'function') articleLastFocus.focus();
  }

  function openArticle(id, trigger) {
    var tpl = doc.getElementById('art-tpl-' + id);
    if (!articleModal || !articleContent || !tpl) return;
    articleContent.innerHTML = tpl.innerHTML;
    articleLastFocus = trigger || doc.activeElement;
    articleOpen = true;
    articleModal.hidden = false;
    doc.body.classList.add('art-open');
    doc.body.style.overflow = 'hidden';
    if (articlePanel) articlePanel.scrollTop = 0;
    var cta = articleContent.querySelector('.art-cta[data-prefill-topic]');
    if (cta) {
      cta.addEventListener('click', function () {
        var value = cta.getAttribute('data-prefill-topic');
        var label = cta.getAttribute('data-prefill-label');
        articleOpen = false;
        articleModal.hidden = true;
        doc.body.style.overflow = '';
        articleContent.innerHTML = '';
        applyPrefill(value, label);
      });
    }
    var closeBtn = articleModal.querySelector('.modal-close');
    if (closeBtn) window.setTimeout(function () { closeBtn.focus(); }, 60);
  }

  if (articleModal) {
    Array.prototype.slice.call(doc.querySelectorAll('[data-article]')).forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        openArticle(a.getAttribute('data-article'), a);
      });
    });
    Array.prototype.slice.call(articleModal.querySelectorAll('[data-close-article]')).forEach(function (el) {
      el.addEventListener('click', function () { closeArticle(); });
    });
    articleModal.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var focusables = Array.prototype.slice.call(articleModal.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')).filter(function (el) { return !el.disabled && el.offsetParent !== null; });
      if (!focusables.length) return;
      var first = focusables[0];
      var last = focusables[focusables.length - 1];
      if (e.shiftKey && doc.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
    });
  }
  /* ── 30초 홍보 영상: mp4 자산을 못 찾는 환경(미니앱 번들)에서는 내장 데이터 스크립트로 이어 재생 ── */
  var promoVideo = doc.querySelector('[data-promo-video]');
  if (promoVideo) {
    var promoFallback = doc.querySelector('[data-promo-fallback]');
    var promoRecovered = false;
    var promoLoading = false;
    var showPromoFallback = function () { if (promoFallback) promoFallback.hidden = false; };
    var loadEmbeddedPromo = function () {
      if (promoRecovered) { showPromoFallback(); return; }
      if (promoLoading) return;
      promoLoading = true;
      var s = doc.createElement('script');
      s.src = 'assets/esg-promo-video.data.js';
      s.async = true;
      s.onload = function () {
        promoLoading = false;
        var data = window.ESG_PROMO_VIDEO_DATA;
        if (!data) { showPromoFallback(); return; }
        promoRecovered = true;
        promoVideo.setAttribute('src', data);
        promoVideo.load();
        var pr = promoVideo.play();
        if (pr && pr.catch) pr.catch(function () {});
      };
      s.onerror = function () { promoLoading = false; showPromoFallback(); };
      doc.head.appendChild(s);
    };
    promoVideo.addEventListener('error', function () {
      var cur = promoVideo.getAttribute('src') || '';
      if (cur.indexOf('data:') === 0) { showPromoFallback(); return; }
      loadEmbeddedPromo();
    });
  }
})();
