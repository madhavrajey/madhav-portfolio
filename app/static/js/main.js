(function () {
  "use strict";

  const prefersRM = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";

  /* ── Lucide ─────────────────────────────────────────────────────────── */
  function initLucide() {
    if (window.lucide) try { window.lucide.createIcons(); } catch {}
  }
  document.readyState === "loading"
    ? document.addEventListener("DOMContentLoaded", initLucide)
    : initLucide();

  /* ══════════════════════════════════════════════════════════════════════
     PARTICLE CANVAS — subtle floating dots
     ══════════════════════════════════════════════════════════════════════ */
  function initParticles() {
    if (prefersRM) return;
    const c = document.createElement("canvas");
    c.id = "particle-canvas"; c.setAttribute("aria-hidden", "true");
    document.body.insertBefore(c, document.body.firstChild);

    const ctx = c.getContext("2d");
    let W, H, af;
    function resize() { W = c.width = innerWidth; H = c.height = innerHeight; }
    addEventListener("resize", resize, { passive: true }); resize();

    const COUNT = Math.min(50, Math.floor(W / 26));
    const particles = [];

    class P {
      constructor() { this.reset(true); }
      reset(init = false) {
        this.x = Math.random() * W;
        this.y = init ? Math.random() * H : H + 20;
        this.r = Math.random() * 1.2 + 0.3;
        this.vy = -(Math.random() * 0.28 + 0.05);
        this.vx = (Math.random() - 0.5) * 0.08;
        this.a = 0;
        this.ma = Math.random() * 0.35 + 0.06;
        this.life = 0;
        this.ml = Math.random() * 500 + 300;
        this.hue = Math.random() > 0.5 ? 197 : 192;
      }
      update() {
        this.x += this.vx; this.y += this.vy; this.life++;
        const t = this.life / this.ml;
        this.a = t < 0.1 ? (t / 0.1) * this.ma : t > 0.85 ? ((1 - t) / 0.15) * this.ma : this.ma;
        if (this.life >= this.ml) this.reset();
      }
      draw() {
        ctx.save();
        ctx.globalAlpha = this.a;
        ctx.fillStyle = `hsl(${this.hue},100%,55%)`;
        ctx.shadowColor = `hsl(${this.hue},100%,55%)`; ctx.shadowBlur = 3;
        ctx.beginPath(); ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
      }
    }

    for (let i = 0; i < COUNT; i++) particles.push(new P());
    function loop() {
      ctx.clearRect(0, 0, W, H);
      for (const p of particles) { p.update(); p.draw(); }
      af = requestAnimationFrame(loop);
    }
    loop();
    document.addEventListener("visibilitychange", () => {
      document.hidden ? cancelAnimationFrame(af) : loop();
    });
  }
  initParticles();

  /* ══════════════════════════════════════════════════════════════════════
     HERO WAVE CANVAS — subtle flowing wave lines at bottom of hero
     ══════════════════════════════════════════════════════════════════════ */
  function initHeroWave() {
    if (prefersRM) return;
    const c = document.getElementById("heroWaveCanvas");
    if (!c) return;
    const ctx = c.getContext("2d");
    let W, H, af;

    function resize() {
      const rect = c.parentElement.getBoundingClientRect();
      W = c.width = rect.width;
      H = c.height = 280;
    }
    addEventListener("resize", resize, { passive: true });
    resize();

    let t = 0;
    function drawWave(yOffset, amplitude, frequency, speed, alpha, lineWidth) {
      ctx.beginPath();
      ctx.strokeStyle = `rgba(0, 200, 255, ${alpha})`;
      ctx.lineWidth = lineWidth;
      ctx.shadowColor = "rgba(0, 200, 255, 0.3)";
      ctx.shadowBlur = 8;
      for (let x = 0; x <= W; x += 2) {
        const y = yOffset + Math.sin(x * frequency + t * speed) * amplitude
          + Math.sin(x * frequency * 0.5 + t * speed * 1.3) * (amplitude * 0.4);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.shadowBlur = 0;
    }

    function loop() {
      ctx.clearRect(0, 0, W, H);
      t += 0.008;

      // Multiple wave lines with different params
      drawWave(H * 0.35, 18, 0.004, 1.0, 0.08, 1.2);
      drawWave(H * 0.45, 22, 0.003, 0.8, 0.12, 1.5);
      drawWave(H * 0.55, 15, 0.005, 1.2, 0.06, 1.0);
      drawWave(H * 0.65, 20, 0.0035, 0.9, 0.10, 1.3);
      drawWave(H * 0.75, 12, 0.006, 1.4, 0.05, 0.8);

      // Subtle glow gradient at the very bottom
      const grad = ctx.createLinearGradient(0, H * 0.7, 0, H);
      grad.addColorStop(0, "transparent");
      grad.addColorStop(1, "rgba(0, 168, 232, 0.04)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);

      af = requestAnimationFrame(loop);
    }
    loop();
    document.addEventListener("visibilitychange", () => {
      document.hidden ? cancelAnimationFrame(af) : loop();
    });
  }
  initHeroWave();

  /* ══════════════════════════════════════════════════════════════════════
     HERO PARALLAX — subtle 3D tilt on mouse
     ══════════════════════════════════════════════════════════════════════ */
  function initParallax() {
    if (prefersRM) return;
    const el = document.querySelector(".editor-window");
    if (!el) return;
    let tx = 0, ty = 0, cx = 0, cy = 0;
    addEventListener("mousemove", (e) => {
      const hw = innerWidth / 2, hh = innerHeight / 2;
      tx = ((e.clientX - hw) / hw) * 4;
      ty = ((e.clientY - hh) / hh) * 2.5;
    }, { passive: true });
    (function tick() {
      cx += (tx - cx) * 0.05; cy += (ty - cy) * 0.05;
      el.style.transform = `rotateY(${cx * 0.5}deg) rotateX(${-cy * 0.3}deg)`;
      requestAnimationFrame(tick);
    })();
  }
  initParallax();

  /* ══════════════════════════════════════════════════════════════════════
     NAV — scroll state + active link tracking
     ══════════════════════════════════════════════════════════════════════ */
  const nav = document.getElementById("nav");
  const prog = document.getElementById("scrollProgress");
  const navLinks = document.querySelectorAll(".nav-link");
  const sections = [...document.querySelectorAll("main > section[id]")];

  function onScroll() {
    const y = scrollY;
    nav.classList.toggle("scrolled", y > 30);
    const dh = document.documentElement.scrollHeight - innerHeight;
    if (prog) prog.style.width = dh > 0 ? `${(y / dh) * 100}%` : "0%";
    let cur = sections[0]?.id;
    for (const s of sections) if (y >= s.offsetTop - 160) cur = s.id;
    navLinks.forEach(l => l.classList.toggle("active", l.getAttribute("href") === `#${cur}`));
  }
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ══════════════════════════════════════════════════════════════════════
     MOBILE MENU
     ══════════════════════════════════════════════════════════════════════ */
  const tog = document.getElementById("navToggle");
  const mob = document.getElementById("mobileMenu");
  if (tog && mob) {
    tog.addEventListener("click", () => {
      const open = mob.classList.toggle("open");
      tog.classList.toggle("open", open);
      tog.setAttribute("aria-expanded", String(open));
    });
    mob.querySelectorAll("a").forEach(a => a.addEventListener("click", () => {
      mob.classList.remove("open"); tog.classList.remove("open");
      tog.setAttribute("aria-expanded", "false");
    }));
  }

  /* ══════════════════════════════════════════════════════════════════════
     SCROLL REVEAL — fade + slide up on intersect
     ══════════════════════════════════════════════════════════════════════ */
  const revealSel =
    ".feature-card,.service-card,.project-card,.testimonial-card," +
    ".section-head,.about-text,.about-tags,.contact-copy,.contact-form,.empty-state";

  const revealEls = document.querySelectorAll(revealSel);

  if (!prefersRM && "IntersectionObserver" in window) {
    revealEls.forEach(el => el.classList.add("reveal"));
    document.querySelectorAll(
      ".feature-grid,.services-grid,.project-grid,.testimonial-grid"
    ).forEach(g => g.classList.add("reveal-stagger"));

    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => {
        if (e.isIntersecting) { e.target.classList.add("in-view"); io.unobserve(e.target); }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -30px 0px" });
    revealEls.forEach(el => io.observe(el));
  }

  /* ══════════════════════════════════════════════════════════════════════
     PROJECT FILTERING
     ══════════════════════════════════════════════════════════════════════ */
  document.querySelectorAll(".filter-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach(b => {
        b.classList.remove("active"); b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("active"); btn.setAttribute("aria-selected", "true");
      const f = btn.dataset.filter;
      document.querySelectorAll(".project-card").forEach(card => {
        const show = f === "all" || card.dataset.category === f;
        card.classList.toggle("hidden", !show);
        if (show && !prefersRM) {
          card.classList.remove("in-view");
          requestAnimationFrame(() => requestAnimationFrame(() => card.classList.add("in-view")));
        }
      });
    });
  });

  /* ══════════════════════════════════════════════════════════════════════
     FULL-PAGE PROJECT PREVIEW
     Mouse hover: popup that scrolls the screenshot by itself.
     Tap, click or keyboard: dialog that can also be scrolled by hand.
     ══════════════════════════════════════════════════════════════════════ */
  function initProjectPreviews() {
    const triggers = document.querySelectorAll(".preview-trigger");
    if (!triggers.length) return;

    const HOVER_DELAY = 250;      // ms, so passing over a card does nothing
    const SCROLL_DELAY = 700;     // ms spent showing the top before scrolling
    const SPEED = 260;            // px per second
    const seconds = (px) => Math.max(2, px / SPEED);

    function build(tag, className, closable) {
      const root = document.createElement(tag);
      root.className = className;
      const frame = tag === "dialog" ? root : root.appendChild(document.createElement("div"));
      frame.classList.add("preview-frame");
      frame.innerHTML =
        '<div class="preview-bar"><span class="preview-title"></span>' +
        (closable ? '<button type="button" class="preview-close" aria-label="Close preview">×</button>' : "") +
        '</div><div class="preview-viewport"><img alt=""></div>';
      document.body.appendChild(root);
      return {
        root,
        title: frame.querySelector(".preview-title"),
        view: frame.querySelector(".preview-viewport"),
        img: frame.querySelector("img"),
        close: frame.querySelector(".preview-close"),
      };
    }

    const popup = build("div", "preview-popup", false);
    popup.root.setAttribute("aria-hidden", "true");
    const dialog = build("dialog", "preview-dialog", true);

    // Puts a card's screenshot into a preview, then calls ready() once loaded.
    function fill(target, trigger, ready) {
      const thumb = trigger.parentElement.querySelector("img");
      const title = trigger.closest(".project-card").querySelector(".project-title").textContent;
      target.title.textContent = title;
      target.root.setAttribute("aria-label", "Preview of " + title);
      target.img.alt = "Full page screenshot of " + title;
      target.img.src = thumb.getAttribute("src");
      target.img.decode().then(() => {
        // Narrow (mobile) screenshots turn blurry if stretched too far.
        target.img.style.maxWidth = `${Math.round(target.img.naturalWidth * 1.5)}px`;
        ready();
      }).catch(() => {});
    }

    /* ── Hover popup ──────────────────────────────────────────────────── */
    let hoverTimer, hovered = null;

    function openPopup(trigger) {
      hovered = trigger;
      popup.img.style.transition = "none";
      popup.img.style.transform = "translateY(0)";
      fill(popup, trigger, () => {
        if (hovered !== trigger) return;
        popup.root.classList.add("open");
        const distance = popup.img.offsetHeight - popup.view.clientHeight;
        if (distance <= 0) return;
        void popup.img.offsetHeight; // commit the top position before animating
        popup.img.style.transition =
          `transform ${seconds(distance)}s linear ${SCROLL_DELAY}ms`;
        popup.img.style.transform = `translateY(${-distance}px)`;
      });
    }

    function closePopup() {
      clearTimeout(hoverTimer);
      hovered = null;
      popup.root.classList.remove("open"); // position resets on the next open
    }

    /* ── Dialog ───────────────────────────────────────────────────────── */
    let frameId, startTimer;

    function stopAutoScroll() {
      clearTimeout(startTimer);
      cancelAnimationFrame(frameId);
    }

    function autoScroll() {
      const distance = dialog.view.scrollHeight - dialog.view.clientHeight;
      if (prefersRM || distance <= 0) return;
      const duration = seconds(distance) * 1000;
      let start;
      frameId = requestAnimationFrame(function step(now) {
        start ??= now;
        const t = Math.min(1, (now - start) / duration);
        dialog.view.scrollTop = distance * t;
        if (t < 1) frameId = requestAnimationFrame(step);
      });
    }

    function openDialog(trigger) {
      closePopup();
      stopAutoScroll();
      fill(dialog, trigger, () => {
        if (!dialog.root.open) return;
        dialog.view.scrollTop = 0;
        startTimer = setTimeout(autoScroll, SCROLL_DELAY);
      });
      dialog.root.showModal();
      dialog.view.scrollTop = 0;
      document.body.classList.add("preview-locked");
    }

    // The visitor takes over as soon as they touch or scroll the screenshot.
    ["pointerdown", "wheel", "touchstart", "keydown"].forEach((type) =>
      dialog.root.addEventListener(type, stopAutoScroll, { passive: true }));
    dialog.close.addEventListener("click", () => dialog.root.close());
    dialog.root.addEventListener("click", (e) => {
      if (e.target === dialog.root) dialog.root.close(); // backdrop
    });
    dialog.root.addEventListener("close", () => {
      stopAutoScroll();
      document.body.classList.remove("preview-locked");
    });

    triggers.forEach((trigger) => {
      trigger.addEventListener("pointerenter", (e) => {
        // Touch devices use tap; reduced-motion visitors click and scroll.
        if (e.pointerType !== "mouse" || prefersRM) return;
        hoverTimer = setTimeout(() => openPopup(trigger), HOVER_DELAY);
      });
      trigger.addEventListener("pointerleave", closePopup);
      trigger.addEventListener("click", () => openDialog(trigger));
    });
    addEventListener("scroll", closePopup, { passive: true });
    addEventListener("blur", closePopup);
  }
  initProjectPreviews();

  /* ══════════════════════════════════════════════════════════════════════
     COPY EMAIL
     ══════════════════════════════════════════════════════════════════════ */
  const cpBtn = document.getElementById("copyEmailBtn");
  if (cpBtn) {
    cpBtn.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(cpBtn.dataset.email); showToast("Email copied ✓"); }
      catch { showToast("Copy: " + cpBtn.dataset.email); }
    });
  }

  function showToast(txt) {
    let t = document.querySelector(".toast");
    if (!t) { t = document.createElement("div"); t.className = "toast"; document.body.appendChild(t); }
    t.textContent = txt;
    requestAnimationFrame(() => t.classList.add("show"));
    clearTimeout(t._t);
    t._t = setTimeout(() => t.classList.remove("show"), 3200);
  }

  /* ══════════════════════════════════════════════════════════════════════
     CONTACT FORM
     ══════════════════════════════════════════════════════════════════════ */
  const form = document.getElementById("contactForm");
  const stat = document.getElementById("formStatus");
  const sub = document.getElementById("contactSubmit");

  function setErr(n, m) {
    const el = form?.querySelector(`[data-error-for="${n}"]`);
    if (el) el.textContent = m || "";
  }
  function validate() {
    let ok = true;
    const n = form.name.value.trim(), e = form.email.value.trim(), m = form.message.value.trim();
    setErr("name", ""); setErr("email", ""); setErr("message", "");
    if (n.length < 2) { setErr("name", "Please enter your name."); ok = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e)) { setErr("email", "Please enter a valid email."); ok = false; }
    if (m.length < 10) { setErr("message", "Please add a few more details (min 10 chars)."); ok = false; }
    return ok;
  }
  if (form) {
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      stat.textContent = ""; stat.className = "form-status";
      if (!validate()) return;
      // Browser autofill (e.g. Chrome matching "company"/"website" in saved
      // profile data) can silently populate the hidden honeypot field even
      // though a real user never touches it. Clear it right before sending
      // so genuine submissions never get misclassified as spam.
      const hp = form.querySelector("#company_website");
      if (hp) hp.value = "";
      sub.disabled = true;
      sub.querySelector(".btn-label").textContent = "Sending…";
      try {
        const r = await fetch(form.dataset.action || "/contact", {
          method: "POST", headers: { "X-CSRFToken": csrf }, body: new FormData(form),
        });
        const d = await r.json();
        if (d.success) {
          form.reset();
          stat.textContent = d.message || "Thanks! Your message has been received.";
          stat.className = "form-status success";
        } else if (d.errors) {
          Object.entries(d.errors).forEach(([f, m]) => setErr(f, m));
          stat.textContent = "Please fix the highlighted fields.";
          stat.className = "form-status error";
        } else throw 0;
      } catch {
        stat.textContent = "Something went wrong. Please try again.";
        stat.className = "form-status error";
      } finally {
        sub.disabled = false;
        sub.querySelector(".btn-label").textContent = "Send Message";
      }
    });
  }

  /* ══════════════════════════════════════════════════════════════════════
     CARD CURSOR GLOW (mouse-follow subtle radial highlight)
     ══════════════════════════════════════════════════════════════════════ */
  if (!prefersRM) {
    document.querySelectorAll(
      ".feature-card,.service-card,.project-card,.testimonial-card"
    ).forEach(card => {
      card.addEventListener("mousemove", (e) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mx", `${((e.clientX - r.left) / r.width) * 100}%`);
        card.style.setProperty("--my", `${((e.clientY - r.top) / r.height) * 100}%`);
      });
    });
  }

})();
