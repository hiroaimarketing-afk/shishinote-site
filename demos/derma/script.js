(function () {
  'use strict';

  /* =========================================================================
     Scroll Math Helpers
     ========================================================================= */
  var clamp = function (v, min, max) {
    if (min === undefined) min = 0;
    if (max === undefined) max = 1;
    return Math.min(max, Math.max(min, v));
  };

  var lerp = function (a, b, t) {
    return a + (b - a) * t;
  };

  var range = function (v, a, b) {
    return clamp((v - a) / (b - a));
  };

  var smoothstep = function (t) {
    return t * t * (3 - 2 * t);
  };

  var easeOutCubic = function (t) {
    return 1 - Math.pow(1 - t, 3);
  };

  var pinProgress = function (el) {
    var rect = el.getBoundingClientRect();
    var vh = window.innerHeight || document.documentElement.clientHeight || 1;
    return {
      p: clamp(-rect.top / Math.max(1, rect.height - vh)),
      rect: rect,
      vh: vh
    };
  };

  /* =========================================================================
     Single requestAnimationFrame Scroll Engine
     ========================================================================= */
  var reducedMotionMQ = window.matchMedia('(prefers-reduced-motion: reduce)');
  var isReducedMotion = reducedMotionMQ.matches;
  var mobileMQ = window.matchMedia('(max-width: 768px)');
  var isMobile = mobileMQ.matches;

  var stages = [];
  var forceSync = true;
  var lastTime = 0;

  function registerStage(section, render) {
    if (!section) return;
    stages.push({
      el: section,
      render: render,
      displayP: -1,
      lastRenderedP: -1,
      targetP: 0,
      rect: null,
      vh: 0,
      inView: true
    });
  }

  function tick(time) {
    var dt = lastTime ? Math.min(0.08, (time - lastTime) / 1000) : 1 / 60;
    lastTime = time;

    // 1. Batch layout reads for all pinned stages
    for (var i = 0; i < stages.length; i++) {
      var s = stages[i];
      var m = pinProgress(s.el);
      s.targetP = m.p;
      s.rect = m.rect;
      s.vh = m.vh;
      s.inView = m.rect.bottom >= -m.vh * 0.25 && m.rect.top <= m.vh * 1.25;
    }

    // 2. Batch style writes only when progress actually moved
    var smoothAlpha = 1 - Math.exp(-14 * dt);
    for (var j = 0; j < stages.length; j++) {
      var st = stages[j];
      if (st.displayP < 0 || isReducedMotion || forceSync) {
        st.displayP = st.targetP;
      } else {
        st.displayP = lerp(st.displayP, st.targetP, smoothAlpha);
        if (Math.abs(st.targetP - st.displayP) < 0.0002) {
          st.displayP = st.targetP;
        }
      }

      var moved = Math.abs(st.displayP - st.lastRenderedP) >= 0.00005;
      if (forceSync || (moved && (st.inView || st.lastRenderedP < 0 || st.displayP === 0 || st.displayP === 1))) {
        st.lastRenderedP = st.displayP;
        st.render(st.displayP, st.rect, st.vh);
      }
    }

    forceSync = false;
    window.requestAnimationFrame(tick);
  }

  function onMediaChange() {
    isReducedMotion = reducedMotionMQ.matches;
    isMobile = mobileMQ.matches;
    forceSync = true;
  }

  if (reducedMotionMQ.addEventListener) {
    reducedMotionMQ.addEventListener('change', onMediaChange);
    mobileMQ.addEventListener('change', onMediaChange);
  }
  window.addEventListener('resize', function () {
    isMobile = mobileMQ.matches;
    forceSync = true;
  }, { passive: true });

  /* =========================================================================
     Stage 1: FV Layered Stage (far / veil / copy / subject / near+apron)
     Beats:
       0.00–0.22  copy settles smoothly (easeOutCubic)
       0.00–0.55  far photo settles scale 1.14 → 1; veil clears slightly faster
       0.10–0.55  subject room card rises from below into place
       0.55–0.85  layers hold in place (mobile copy clears 0.22–0.44 during rise)
       0.85–1.00  exit: layers recede; near apron sweeps up (0.88–1.00) to hand off to #news
     ========================================================================= */
  (function initHeroStage() {
    var stage = document.getElementById('top');
    if (!stage) return;

    var layers = {};
    stage.querySelectorAll('[data-layer]').forEach(function (el) {
      layers[el.getAttribute('data-layer')] = el;
    });

    registerStage(stage, function (p) {
      var settle = easeOutCubic(range(p, 0, 0.55));
      var exit = range(p, 0.85, 1.0);

      // far: slow drift + scale 1.14 -> 1 settle
      if (layers.far) {
        var farY = lerp(0, -6.5, p) - exit * 8;
        var farScale = lerp(1.14, 1.0, settle);
        layers.far.style.transform = 'translate3d(0, ' + farY.toFixed(3) + 'vh, 0) scale(' + farScale.toFixed(4) + ')';
      }

      // veil: fades slightly faster than far as visitor enters the clinic
      if (layers.veil) {
        var veilClear = easeOutCubic(range(p, 0.04, 0.52));
        var veilAlpha = lerp(1, isMobile ? 0.36 : 0.24, veilClear) * (1 - range(p, 0.85, 0.99));
        var veilY = -veilClear * 10;
        layers.veil.style.opacity = veilAlpha.toFixed(4);
        layers.veil.style.transform = 'translate3d(0, ' + veilY.toFixed(3) + 'vh, 0)';
      }

      // copy: sits between veil and subject; easeOutCubic settle, recedes on exit
      if (layers.copy) {
        var cIn = easeOutCubic(range(p, 0, 0.22));
        var cOutStart = isMobile ? 0.22 : 0.85;
        var cOutEnd = isMobile ? 0.44 : 0.98;
        var cOut = smoothstep(range(p, cOutStart, cOutEnd));
        var copyY = lerp(1.8, 0, cIn) - cOut * 10 - exit * 12;
        var copyOpacity = lerp(0.96, 1, cIn) * (1 - cOut);
        layers.copy.style.opacity = copyOpacity.toFixed(4);
        layers.copy.style.transform = 'translate3d(0, ' + copyY.toFixed(3) + 'vh, 0)';
        layers.copy.style.pointerEvents = copyOpacity < 0.12 ? 'none' : '';
      }

      // subject: derma-room.png 28px framed card rises during 0.10 -> 0.55
      if (layers.subject) {
        var sIn = easeOutCubic(range(p, 0.10, 0.55));
        var sAlphaIn = easeOutCubic(range(p, 0.08, 0.26));
        var sAlphaOut = 1 - range(p, 0.90, 0.99);
        var subjectOpacity = sAlphaIn * sAlphaOut;
        var subjectStartY = isMobile ? 42 : 34;
        var subjectY = lerp(subjectStartY, 0, sIn) - exit * 34;
        var subjectScale = lerp(0.93, 1.0, sIn);
        layers.subject.style.opacity = subjectOpacity.toFixed(4);
        layers.subject.style.transform = 'translate3d(0, ' + subjectY.toFixed(3) + 'vh, 0) scale(' + subjectScale.toFixed(4) + ')';
        layers.subject.classList.toggle('is-interactive', subjectOpacity >= 0.15);
      }

      // scroll cue fades quickly once visitor scrolls
      if (layers.cue) {
        var cueOpacity = 1 - range(p, 0.02, 0.14);
        layers.cue.style.opacity = cueOpacity.toFixed(4);
        layers.cue.style.transform = 'translate3d(-50%, ' + (-range(p, 0, 0.16) * 14).toFixed(2) + 'px, 0)';
      }

      // near / apron: sweeps up on exit (0.88 -> 1.0) so full cover lands at ~0.99-1.0
      if (layers.near) {
        var apronRise = smoothstep(range(p, 0.88, 1.0));
        var nearY = -apronRise * 102;
        layers.near.style.transform = 'translate3d(0, ' + nearY.toFixed(3) + 'vh, 0)';
      }
    });
  })();

  /* =========================================================================
     Stage 2: First Visit Drawn Path (4 Steps)
     Beats:
       0.06–0.92  4 connected legs ink sequentially in salmon coral;
                  rider tracks tip; caption swaps only when index changes
     ========================================================================= */
  (function initVisitPathStage() {
    var stage = document.getElementById('visitStage');
    if (!stage) return;

    var STEPS = [
      {
        badge: 'STEP 01',
        title: 'ご予約・順番受付',
        desc: '一般皮膚科は当日のWEB順番受付または窓口へ。美容皮膚科はWEBまたはLINEより日時をご予約ください。'
      },
      {
        badge: 'STEP 02',
        title: 'ご来院・受付・問診',
        desc: '初診の方はカルテ作成のため予約15分前までのご来院をお願いしています。事前WEB問診の入力も可能です。'
      },
      {
        badge: 'STEP 03',
        title: '医師による診察・説明',
        desc: '肌の状態を確認し、治療の選択肢・費用目安・リスクをご説明します。当日に不要な施術を勧めることはありません。'
      },
      {
        badge: 'STEP 04',
        title: '処置・お会計・次回案内',
        desc: '必要な処置や院外処方箋の発行を行い、お会計となります。ご自宅での塗り方やアフターケアもお伝えします。'
      }
    ];

    var WINDOW_START = 0.06;
    var WINDOW_END = 0.92;

    var desktopSvg = document.getElementById('visitSvgDesktop');
    var mobileSvg = document.getElementById('visitSvgMobile');
    var stepNumEl = document.getElementById('visitStepNum');
    var captionEl = document.getElementById('visitCaption');
    var captionBadgeEl = document.getElementById('visitCaptionBadge');
    var captionTitleEl = document.getElementById('visitCaptionTitle');
    var captionDescEl = document.getElementById('visitCaptionDesc');
    var bars = Array.prototype.slice.call(stage.querySelectorAll('.visit-bar'));
    var stepPills = Array.prototype.slice.call(stage.querySelectorAll('[data-step-jump]'));

    function collectSvgParts(svg) {
      if (!svg) return null;
      return {
        legs: Array.prototype.slice.call(svg.querySelectorAll('.visit-legs path')),
        nodes: Array.prototype.slice.call(svg.querySelectorAll('.visit-node')),
        rider: svg.querySelector('.visit-rider')
      };
    }

    var desktopSet = collectSvgParts(desktopSvg);
    var mobileSet = collectSvgParts(mobileSvg);
    var currentStep = -1;

    function updateSvgSet(set, u, active) {
      if (!set) return;
      for (var i = 0; i < set.legs.length; i++) {
        var path = set.legs[i];
        var k = easeOutCubic(clamp(u - i));
        path.style.strokeDashoffset = (1 - k).toFixed(4);

        if (i === active && set.rider) {
          var len = path.getTotalLength();
          if (len > 0) {
            var pt = path.getPointAtLength(len * k);
            set.rider.setAttribute('transform', 'translate(' + pt.x.toFixed(2) + ' ' + pt.y.toFixed(2) + ')');
          }
        }
      }

      for (var n = 0; n < set.nodes.length; n++) {
        var node = set.nodes[n];
        node.classList.toggle('is-active', n === active);
        node.classList.toggle('is-done', n < active);
      }
    }

    registerStage(stage, function (p) {
      var u = range(p, WINDOW_START, WINDOW_END) * STEPS.length;
      var active = clamp(Math.floor(u), 0, STEPS.length - 1);

      // Drive only the currently visible SVG so display:none paths never throw in Firefox
      updateSvgSet(isMobile ? mobileSet : desktopSet, u, active);

      // Discrete updates only when step index changes
      if (active !== currentStep) {
        var hadStep = currentStep !== -1;
        currentStep = active;
        var item = STEPS[active];

        if (stepNumEl) stepNumEl.textContent = String(active + 1);
        if (captionBadgeEl) captionBadgeEl.textContent = item.badge;
        if (captionTitleEl) captionTitleEl.textContent = item.title;
        if (captionDescEl) captionDescEl.textContent = item.desc;

        if (captionEl && hadStep && !isReducedMotion) {
          captionEl.classList.remove('is-swapping');
          void captionEl.offsetWidth;
          captionEl.classList.add('is-swapping');
        }

        bars.forEach(function (bar, idx) {
          bar.classList.toggle('is-active', idx === active);
          bar.classList.toggle('is-done', idx < active);
        });

        stepPills.forEach(function (pill, idx) {
          pill.classList.toggle('is-active', idx === active);
          pill.setAttribute('aria-current', idx === active ? 'step' : 'false');
        });
      }
    });

    // Click step pills to scroll smoothly to that step's beat inside the stage
    stepPills.forEach(function (pill) {
      pill.addEventListener('click', function () {
        var idx = Number(pill.getAttribute('data-step-jump')) || 0;
        var stageTop = stage.getBoundingClientRect().top + window.scrollY;
        var vh = window.innerHeight || document.documentElement.clientHeight || 1;
        var scrollable = Math.max(1, stage.offsetHeight - vh);
        var targetU = (idx + 0.55) / STEPS.length;
        var targetP = lerp(WINDOW_START, WINDOW_END, targetU);
        window.scrollTo({
          top: Math.round(stageTop + scrollable * targetP),
          behavior: isReducedMotion ? 'auto' : 'smooth'
        });
      });
    });
  })();

  // Start the single rAF loop
  window.requestAnimationFrame(tick);

  /* =========================================================================
     Scroll Reveals ([data-reveal])
     ========================================================================= */
  (function initReveals() {
    var targets = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));
    if (!targets.length) return;

    function showAll() {
      targets.forEach(function (el) {
        el.classList.add('is-in');
      });
    }

    if (isReducedMotion || !('IntersectionObserver' in window)) {
      showAll();
      return;
    }

    var io = new IntersectionObserver(
      function (entries) {
        for (var i = 0; i < entries.length; i++) {
          if (!entries[i].isIntersecting) continue;
          entries[i].target.classList.add('is-in');
          io.unobserve(entries[i].target);
        }
      },
      { rootMargin: '0px 0px -8% 0px' }
    );

    targets.forEach(function (el) {
      io.observe(el);
    });

    // Safety fallback so nothing remains hidden if viewport metrics stall
    window.setTimeout(function () {
      targets.forEach(function (el) {
        var r = el.getBoundingClientRect();
        if (r.top < window.innerHeight * 1.05) {
          el.classList.add('is-in');
          io.unobserve(el);
        }
      });
    }, 1500);
  })();

  /* =========================================================================
     1. Mobile Drawer Toggle & Anchor Smooth Scroll
     ========================================================================= */
  var menuToggle = document.getElementById('menuToggle');
  var mobileDrawer = document.getElementById('mobileDrawer');

  function closeMobileDrawer() {
    if (mobileDrawer && mobileDrawer.classList.contains('is-open')) {
      mobileDrawer.classList.remove('is-open');
      if (menuToggle) menuToggle.setAttribute('aria-expanded', 'false');
    }
  }

  if (menuToggle && mobileDrawer) {
    menuToggle.addEventListener('click', function () {
      var isOpen = mobileDrawer.classList.toggle('is-open');
      menuToggle.setAttribute('aria-expanded', String(isOpen));
    });
    mobileDrawer.querySelectorAll('a:not([href^="#"])').forEach(function (link) {
      link.addEventListener('click', closeMobileDrawer);
    });
  }

  document.querySelectorAll('a[href^="#"]').forEach(function (link) {
    link.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var href = link.getAttribute('href');
      closeMobileDrawer();
      if (!href || href.length < 2) return;
      var target = document.getElementById(href.slice(1));
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({
        behavior: isReducedMotion ? 'auto' : 'smooth'
      });
    });
  });

  /* =========================================================================
     2. Fee Table Category Filter
     ========================================================================= */
  var feeTabs = document.querySelectorAll('.fee-tab');
  var feeRows = document.querySelectorAll('#feeTable tbody tr');
  feeTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      var filter = tab.getAttribute('data-fee-filter');
      feeTabs.forEach(function (t) {
        var active = t === tab;
        t.classList.toggle('is-active', active);
        t.setAttribute('aria-selected', String(active));
      });
      feeRows.forEach(function (row) {
        var cat = row.getAttribute('data-cat');
        row.style.display = (filter === 'all' || cat === filter) ? '' : 'none';
      });
    });
  });

  /* =========================================================================
     3. Demo Reservation Modal
     ========================================================================= */
  var modal = document.getElementById('demoModal');
  var modalClose = document.getElementById('modalClose');
  var modalEyebrow = document.getElementById('modalEyebrow');
  var modalTitle = document.getElementById('modalTitle');
  var modalBody = document.getElementById('modalBody');

  function openModal(type) {
    if (!modal) return;
    if (type === 'line') {
      modalEyebrow.textContent = 'LINE予約デモ（サンプル表示）';
      modalTitle.textContent = 'LINE公式アカウント予約のご案内';
      modalBody.innerHTML =
        '<p>実サイトでは公式LINEの友だち追加・予約システムへ連携します。</p>' +
        '<div class="modal__box"><strong>想定フロー：</strong>友だち追加 → リッチメニュー「予約する」 → 診療種別（一般皮膚科／美容カウンセリング）選択 → 事前問診送信</div>' +
        '<p style="font-size:0.78rem; color:#72808c;">※本ページは架空クリニックのデザインサンプルのため、実際の予約送信は行われません。</p>';
    } else {
      modalEyebrow.textContent = 'WEB予約デモ（サンプル表示）';
      modalTitle.textContent = 'WEB予約・当日順番受付のご案内';
      modalBody.innerHTML =
        '<p>実サイトでは外部予約システム（順番受付・日時指定予約）へ遷移します。</p>' +
        '<div class="modal__box"><strong>一般皮膚科（保険診療）：</strong>当日のWEB順番受付・事前WEB問診</div>' +
        '<div class="modal__box" style="background:#fdf2ef; border-color:#efc8bd;"><strong>美容皮膚科（自費診療）：</strong>初回カウンセリング・施術の日時指定予約（完全予約制）</div>' +
        '<p style="font-size:0.78rem; color:#72808c;">※本ページは架空クリニックのデザインサンプルのため、実際の予約送信は行われません。</p>';
    }
    modal.classList.add('is-open');
  }

  function closeModal() {
    if (modal) modal.classList.remove('is-open');
  }

  document.querySelectorAll('[data-open-modal]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      openModal(btn.getAttribute('data-open-modal'));
    });
  });

  if (modalClose) modalClose.addEventListener('click', closeModal);
  if (modal) {
    modal.addEventListener('click', function (e) {
      if (e.target === modal) closeModal();
    });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      closeModal();
      if (mobileDrawer) {
        mobileDrawer.classList.remove('is-open');
        if (menuToggle) menuToggle.setAttribute('aria-expanded', 'false');
      }
    }
  });
})();
