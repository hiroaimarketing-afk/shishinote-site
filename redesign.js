/* ==========================================================================
   Shishinote Redesign 2026-12 — Motion, Tabs, Sliders, FAQ & Contact Form
   ========================================================================== */

(() => {
  "use strict";

  const root = document.documentElement;
  const reducedMQ = window.matchMedia("(prefers-reduced-motion: reduce)");
  const STORAGE_KEY = "shishinote-motion-off";

  /* ------------------------------------------------------------------------
     1. Sticky Header Frosted Glass Band on Scroll
     ------------------------------------------------------------------------ */
  const header = document.querySelector(".site-header");
  const heroWrap = document.querySelector(".hero-wrap");
  if (header && heroWrap) {
    const updateHeaderBand = () => {
      const threshold = Math.max(80, heroWrap.offsetHeight * 0.25);
      header.classList.toggle("is-band", window.scrollY > threshold);
    };
    window.addEventListener("scroll", updateHeaderBand, { passive: true });
    updateHeaderBand();
  }

  /* ------------------------------------------------------------------------
     2. Mobile Navigation Drawer
     ------------------------------------------------------------------------ */
  const menuBtn = document.querySelector(".sp-menu-btn");
  const drawer = document.querySelector(".sp-drawer");
  if (menuBtn && drawer) {
    const toggleDrawer = (open) => {
      menuBtn.setAttribute("aria-expanded", String(open));
      drawer.classList.toggle("is-open", open);
      drawer.setAttribute("aria-hidden", String(!open));
    };
    menuBtn.addEventListener("click", () => {
      const isOpen = menuBtn.getAttribute("aria-expanded") === "true";
      toggleDrawer(!isOpen);
    });
    drawer.addEventListener("click", (e) => {
      if (e.target === drawer || e.target.closest("a")) {
        toggleDrawer(false);
      }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) {
        toggleDrawer(false);
        menuBtn.focus();
      }
    });
  }

  /* ------------------------------------------------------------------------
     3. Decorative Background Grid (Chibit-inspired decoMorph tiles)
     ------------------------------------------------------------------------ */
  const decoGrid = document.querySelector(".deco-grid");
  if (decoGrid) {
    const tilePositions = [
      [6, 14, 14, 12, 0.0], [14, 72, 50, 40, 0.6], [24, 24, 10, 28, 1.2],
      [35, 84, 16, 15, 1.9], [48, 12, 50, 62, 0.4], [62, 88, 12, 30, 1.5],
      [76, 18, 18, 18, 2.3], [86, 68, 50, 45, 0.9], [92, 26, 12, 20, 2.7],
      [18, 46, 14, 32, 1.1], [72, 48, 16, 10, 2.1]
    ];
    const frag = document.createDocumentFragment();
    tilePositions.forEach(([left, top, radius, angle, delay], idx) => {
      const tile = document.createElement("span");
      tile.className = "deco-tile";
      tile.style.left = `${left}%`;
      tile.style.top = `${top}%`;
      tile.style.setProperty("--r", radius === 50 ? "50%" : `${radius}px`);
      tile.style.setProperty("--a", `${angle}deg`);
      tile.style.setProperty("--d", `${delay}s`);
      tile.style.setProperty("--o", idx % 2 === 0 ? "0.52" : "0.38");
      frag.appendChild(tile);
    });
    decoGrid.appendChild(frag);
  }

  /* ------------------------------------------------------------------------
     4. FV 3-Industry Pattern Rotation (4.8s) + Manual Switcher
     ------------------------------------------------------------------------ */
  const stage = document.querySelector(".hero-stage");
  const patterns = stage ? [...stage.querySelectorAll(".hero-pattern")] : [];
  const patternNameEl = document.querySelector(".pattern-name");
  const patternDotBtns = [...document.querySelectorAll(".pattern-dots button")];
  let currentPattern = 0;
  let rotationTimer = null;
  let motionPaused = false;

  if (stage) {
    stage.classList.add("is-intro");
    setTimeout(() => stage.classList.remove("is-intro"), 1600);
  }

  function updatePatternMeta(index) {
    const activeEl = patterns[index];
    if (patternNameEl && activeEl) {
      patternNameEl.textContent = activeEl.dataset.label || "";
    }
    patternDotBtns.forEach((btn, i) => {
      btn.setAttribute("aria-selected", String(i === index));
    });
  }

  function switchPattern(nextIndex) {
    if (!patterns.length || nextIndex === currentPattern) return;
    const prev = patterns[currentPattern];
    const next = patterns[nextIndex];
    currentPattern = nextIndex;
    updatePatternMeta(currentPattern);

    if (motionPaused) {
      patterns.forEach((p, i) => {
        p.hidden = i !== currentPattern;
        p.classList.toggle("is-active", i === currentPattern);
        p.classList.remove("entering", "leaving");
        p.removeAttribute("aria-hidden");
      });
      return;
    }

    prev.classList.remove("entering", "is-active");
    prev.classList.add("leaving");
    prev.setAttribute("aria-hidden", "true");

    next.hidden = false;
    next.classList.remove("leaving");
    next.classList.add("entering", "is-active");
    next.removeAttribute("aria-hidden");
  }

  if (stage) {
    stage.addEventListener("animationend", (e) => {
      if (e.animationName === "patternOut") {
        e.target.hidden = true;
        e.target.classList.remove("leaving");
        e.target.removeAttribute("aria-hidden");
      }
      if (e.animationName === "patternIn") {
        e.target.classList.remove("entering");
      }
    });
  }

  patternDotBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => {
      switchPattern(idx);
      if (!motionPaused) {
        clearInterval(rotationTimer);
        rotationTimer = setInterval(() => {
          if (!document.hidden) switchPattern((currentPattern + 1) % patterns.length);
        }, 4800);
      }
    });
  });

  /* ------------------------------------------------------------------------
     5. Character-by-Character Blur Reveal (Chibit chIn) & Scroll Reveals
     ------------------------------------------------------------------------ */
  const charTargets = document.querySelectorAll(".hero-copy .chunk, .section-head h2");
  charTargets.forEach((el) => {
    const raw = el.textContent;
    const sr = document.createElement("span");
    sr.className = "visually-hidden";
    sr.textContent = raw;

    const visual = document.createElement("span");
    visual.setAttribute("aria-hidden", "true");
    const offset = el.dataset.charOffset ? Number(el.dataset.charOffset) : 0;

    [...raw].forEach((ch, idx) => {
      const span = document.createElement("span");
      span.className = "char";
      span.style.setProperty("--i", String(idx + offset));
      span.textContent = ch;
      visual.appendChild(span);
    });

    el.replaceChildren(sr, visual);
    el.classList.add("lettering-ready");
  });

  // Nayami bubbles cluster-to-spread setup
  const concernItems = [...document.querySelectorAll(".concerns-list li")];
  concernItems.forEach((item, idx) => {
    const isEven = idx % 2 === 1;
    item.style.setProperty("--inx", isEven ? "-42px" : "42px");
    item.style.setProperty("--iny", idx < 2 ? "26px" : "-18px");
    item.style.transitionDelay = `${idx * 90}ms`;
  });

  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        target.classList.add("shown");
        revealObserver.unobserve(target);
      });
    },
    { threshold: 0.14 }
  );

  document
    .querySelectorAll(".reveal, .lettering-ready")
    .forEach((el) => revealObserver.observe(el));

  const concernsList = document.querySelector(".concerns-list");
  if (concernsList) {
    const concernObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach(({ isIntersecting }) => {
          if (!isIntersecting) return;
          concernItems.forEach((li) => li.classList.add("is-spread"));
          concernObserver.disconnect();
        });
      },
      { threshold: 0.35 }
    );
    concernObserver.observe(concernsList);
  }

  /* ------------------------------------------------------------------------
     6. Global Motion Stop / Resume Pill (Persisted + prefers-reduced-motion)
     ------------------------------------------------------------------------ */
  const motionBtn = document.querySelector(".motion-toggle-pill");

  function applyMotionState(stop, persist = false) {
    motionPaused = stop;
    root.classList.toggle("motion-off", stop);
    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEY, stop ? "1" : "0");
      } catch {}
    }
    if (motionBtn) {
      motionBtn.setAttribute("aria-pressed", String(stop));
      motionBtn.innerHTML = stop
        ? '<span aria-hidden="true">▶</span>モーション再開'
        : '<span aria-hidden="true">❚❚</span>モーション停止';
    }
    clearInterval(rotationTimer);
    if (stop) {
      patterns.forEach((p, i) => {
        p.hidden = i !== currentPattern;
        p.classList.toggle("is-active", i === currentPattern);
        p.classList.remove("entering", "leaving");
        p.removeAttribute("aria-hidden");
      });
    } else if (patterns.length > 1) {
      rotationTimer = setInterval(() => {
        if (!document.hidden) switchPattern((currentPattern + 1) % patterns.length);
      }, 4800);
    }
  }

  let initialStop = reducedMQ.matches;
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "1") initialStop = true;
    if (saved === "0" && !reducedMQ.matches) initialStop = false;
  } catch {}

  root.classList.add("js-motion");
  applyMotionState(initialStop, false);

  if (motionBtn) {
    motionBtn.addEventListener("click", () => applyMotionState(!motionPaused, true));
  }
  reducedMQ.addEventListener("change", (e) => applyMotionState(e.matches, false));

  /* ------------------------------------------------------------------------
     7. Service Overview Tabs + Sticky Bottom Dock
     ------------------------------------------------------------------------ */
  const serviceTabs = [...document.querySelectorAll(".service-tab")];
  const servicePanels = [...document.querySelectorAll(".service-panel")];
  const dock = document.querySelector(".service-dock");
  const dockOutput = dock ? dock.querySelector("output") : null;
  let activeService = 0;

  function selectService(index, focusTab = false) {
    if (!serviceTabs.length) return;
    activeService = (index + serviceTabs.length) % serviceTabs.length;
    serviceTabs.forEach((tab, i) => {
      const selected = i === activeService;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      if (servicePanels[i]) servicePanels[i].hidden = !selected;
    });
    if (dockOutput) {
      dockOutput.textContent = serviceTabs[activeService].textContent.trim();
    }
    if (focusTab) serviceTabs[activeService].focus();
  }

  serviceTabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectService(idx));
    tab.addEventListener("keydown", (e) => {
      const map = {
        ArrowDown: activeService + 1,
        ArrowRight: activeService + 1,
        ArrowUp: activeService - 1,
        ArrowLeft: activeService - 1,
        Home: 0,
        End: serviceTabs.length - 1
      };
      if (!(e.key in map)) return;
      e.preventDefault();
      selectService(map[e.key], true);
    });
  });

  document.querySelectorAll(".panel-next-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextIdx = Number(btn.dataset.nextService ?? activeService + 1);
      selectService(nextIdx);
      document.getElementById("services")?.scrollIntoView({ behavior: motionPaused ? "instant" : "smooth" });
    });
  });

  if (dock) {
    const [prevBtn, nextBtn] = dock.querySelectorAll("button");
    prevBtn?.addEventListener("click", () => selectService(activeService - 1));
    nextBtn?.addEventListener("click", () => selectService(activeService + 1));

    const servicesSec = document.getElementById("services");
    if (servicesSec) {
      new IntersectionObserver(
        ([entry]) => {
          dock.hidden = !entry.isIntersecting;
        },
        { rootMargin: "-120px 0px -120px" }
      ).observe(servicesSec);
    }
  }
  selectService(0);

  /* ------------------------------------------------------------------------
     8. Work Samples Horizontal Slider
     ------------------------------------------------------------------------ */
  const rail = document.querySelector(".samples-rail");
  const sampleCards = rail ? [...rail.querySelectorAll(".sample-card")] : [];
  function slideSamples(dir) {
    if (!rail || !sampleCards.length) return;
    const maxScroll = rail.scrollWidth - rail.clientWidth;
    const stops = sampleCards.map((card) => Math.min(maxScroll, card.offsetLeft - sampleCards[0].offsetLeft));
    let target;
    if (dir > 0) {
      target = stops.find((pos) => pos > rail.scrollLeft + 8) ?? 0;
    } else {
      const earlier = stops.filter((pos) => pos < rail.scrollLeft - 8);
      target = earlier.length ? earlier[earlier.length - 1] : maxScroll;
    }
    rail.scrollTo({ left: target, behavior: motionPaused ? "instant" : "smooth" });
  }
  document.getElementById("sample-prev")?.addEventListener("click", () => slideSamples(-1));
  document.getElementById("sample-next")?.addEventListener("click", () => slideSamples(1));

  /* ------------------------------------------------------------------------
     9. FAQ Smooth Single-Open Accordion
     ------------------------------------------------------------------------ */
  const faqTriggers = [...document.querySelectorAll(".faq-trigger")];
  faqTriggers.forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const expanded = trigger.getAttribute("aria-expanded") === "true";
      const panelId = trigger.getAttribute("aria-controls");
      const panel = panelId ? document.getElementById(panelId) : null;

      faqTriggers.forEach((other) => {
        if (other !== trigger) {
          other.setAttribute("aria-expanded", "false");
          const oid = other.getAttribute("aria-controls");
          if (oid) document.getElementById(oid)?.classList.remove("is-open");
        }
      });

      trigger.setAttribute("aria-expanded", String(!expanded));
      panel?.classList.toggle("is-open", !expanded);
    });
  });

  /* ------------------------------------------------------------------------
     11. Production Contact Form (/api/contact via Cloudflare Pages Functions)
     ------------------------------------------------------------------------ */
  const contactForm = document.getElementById("contact-form");
  if (contactForm) {
    const topicSelect = contactForm.querySelector('select[name="topic"]');
    const statusEl = contactForm.querySelector(".form-status");
    const submitBtn = contactForm.querySelector('button[type="submit"]');

    const reqTopic = new URLSearchParams(window.location.search).get("topic");
    if (reqTopic && topicSelect) {
      const match = [...topicSelect.options].find((opt) => opt.value === reqTopic);
      if (match) topicSelect.value = reqTopic;
    }

    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(contactForm);
      const email = String(fd.get("email") || "").trim();
      const emailConfirm = String(fd.get("emailConfirm") || "").trim();
      const selectedTopic = String(fd.get("topic") || "").trim();
      const freeMessage = String(fd.get("messageBody") || "").trim();

      if (email !== emailConfirm) {
        statusEl.dataset.state = "error";
        statusEl.textContent = "メールアドレスが一致していません。確認用メールアドレスを見直してください。";
        contactForm.querySelector('input[name="emailConfirm"]')?.focus();
        return;
      }

      const payload = {
        _gotcha: String(fd.get("_gotcha") || ""),
        organization: String(fd.get("organization") || "").trim(),
        name: String(fd.get("name") || "").trim(),
        email,
        emailConfirm,
        phone: String(fd.get("phone") || "").trim(),
        websiteUrl: String(fd.get("websiteUrl") || "").trim(),
        message: [
          selectedTopic && `ご希望のご相談内容: ${selectedTopic}`,
          freeMessage && `詳細:\n${freeMessage}`
        ]
          .filter(Boolean)
          .join("\n\n")
      };

      submitBtn.disabled = true;
      submitBtn.textContent = "送信中...";
      statusEl.dataset.state = "";
      statusEl.textContent = "送信中です。少しだけお待ちください。";

      try {
        const res = await fetch(new URL("/api/contact", window.location.href).href, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.message || "送信に失敗しました。時間をおいて再度お試しください。");
        }
        contactForm.reset();
        window.location.assign("thanks.html");
      } catch (err) {
        statusEl.dataset.state = "error";
        statusEl.textContent =
          err instanceof Error ? err.message : "送信に失敗しました。時間をおいて再度お試しください。";
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = '30分の無料相談を予約する <span class="arrow-icon" aria-hidden="true">↗</span>';
      }
    });
  }

  /* ------------------------------------------------------------------------
     12. Legacy Hash Alias Compatibility (#service / #works / #why)
     ------------------------------------------------------------------------ */
  const hashAliases = { service: "services", works: "samples", why: "comparison", proof: "samples" };
  const initialHash = window.location.hash.replace(/^#/, "");
  if (hashAliases[initialHash]) {
    document.getElementById(hashAliases[initialHash])?.scrollIntoView({ behavior: "instant" });
  }
})();
