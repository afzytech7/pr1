/* AMSCE landing page interactions: scroll reveal, counters, filters, FAQ, form, testimonial carousel */
(function () {
  "use strict";
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];

  /* Header shadow + scroll progress + back-to-top */
  const header = $("#header"), progress = $("#scrollProgress"), backTop = $("#backTop");
  addEventListener("scroll", () => {
    const y = scrollY, h = document.documentElement.scrollHeight - innerHeight;
    header.classList.toggle("scrolled", y > 30);
    progress.style.width = (h > 0 ? (y / h) * 100 : 0) + "%";
    backTop.classList.toggle("show", y > 600);
  }, { passive: true });

  /* Mobile nav */
  const nav = $("#nav");
  $("#menuBtn").addEventListener("click", () => nav.classList.toggle("open"));
  nav.addEventListener("click", e => { if (e.target.tagName === "A") nav.classList.remove("open"); });

  /* Scroll reveal (staggered via transition-delay based on index in parent) */
  const io = new IntersectionObserver(entries => {
    entries.forEach((en, i) => {
      if (!en.isIntersecting) return;
      const el = en.target;
      el.style.transitionDelay = (el.dataset.delay || (i % 4) * 90) + "ms";
      el.classList.add("visible");
      if (el.classList.contains("course-card")) el.querySelectorAll(".seat-bar span").forEach(s => s.style.width = s.style.getPropertyValue("--w"));
      io.unobserve(el);
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  $$("[data-reveal], .reveal").forEach(el => io.observe(el));

  /* Animated counters */
  const fmt = n => n.toLocaleString("en-IN");
  const cio = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      const el = en.target, target = +el.dataset.target, t0 = performance.now(), dur = 1800;
      (function tick(t) {
        const p = Math.min((t - t0) / dur, 1), ease = 1 - Math.pow(1 - p, 3);
        el.textContent = fmt(Math.round(target * ease));
        if (p < 1) requestAnimationFrame(tick);
      })(t0);
      cio.unobserve(el);
    });
  }, { threshold: 0.5 });
  $$(".counter").forEach(el => cio.observe(el));

  /* Course filters */
  const chips = $$(".chip"), cards = $$(".course-card");
  chips.forEach(chip => chip.addEventListener("click", () => {
    chips.forEach(c => c.classList.remove("active"));
    chip.classList.add("active");
    const f = chip.dataset.filter;
    cards.forEach(card => {
      const show = f === "all" || card.dataset.cat === f || (f === "available" && +card.dataset.seats > 0);
      card.classList.toggle("hide", !show);
      if (show) { card.classList.remove("visible"); requestAnimationFrame(() => card.classList.add("visible")); }
    });
  }));

  /* FAQ accordion */
  $$(".faq-item").forEach(item => {
    const q = $(".faq-q", item), a = $(".faq-a", item);
    q.addEventListener("click", () => {
      const open = item.classList.contains("open");
      $$(".faq-item.open").forEach(o => { o.classList.remove("open"); $(".faq-a", o).style.maxHeight = "0px"; });
      if (!open) { item.classList.add("open"); a.style.maxHeight = a.scrollHeight + "px"; }
    });
  });

  /* Testimonial carousel */
  const T = window.TESTIMONIALS || [];
  if (T.length) {
    const tText = $("#tText"), tName = $("#tName"), tCourse = $("#tCourse"), tAvatar = $("#tAvatar"), dotsBox = $("#tDots");
    let idx = 0, timer;
    T.forEach((_, i) => {
      const b = document.createElement("button");
      b.setAttribute("aria-label", "Testimonial " + (i + 1));
      b.addEventListener("click", () => { show(i); restart(); });
      dotsBox.appendChild(b);
    });
    const dots = $$("button", dotsBox);
    function show(i) {
      idx = i;
      [tText, tName, tCourse, tAvatar].forEach(el => el.style.opacity = 0);
      setTimeout(() => {
        tText.textContent = "“" + T[i].text + "”"; tName.textContent = T[i].name;
        tCourse.textContent = T[i].course; tAvatar.textContent = T[i].initials;
        [tText, tName, tCourse, tAvatar].forEach(el => el.style.opacity = 1);
        dots.forEach((d, j) => d.classList.toggle("active", j === i));
      }, 280);
    }
    function restart() { clearInterval(timer); timer = setInterval(() => show((idx + 1) % T.length), 5000); }
    show(0); restart();
  }

  /* Apply form -> POST /apply */
  const form = $("#applyForm"), result = $("#formResult"), btn = $("#applyBtn");
  document.addEventListener("click", e => {           // pre-select course from course cards
    const a = e.target.closest(".apply-course");
    if (a) { const sel = $("#courseSelect"); if (sel) sel.value = a.dataset.course; }
  });
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    btn.disabled = true; btn.textContent = "Submitting…";
    result.className = "form-result"; result.textContent = "";
    try {
      const res = await fetch("/apply", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
      const out = await res.json();
      if (!res.ok || !out.ok) throw new Error(out.error || "Submission failed. Please try again or call us.");
      result.className = "form-result ok";
      result.innerHTML = "🎉 <strong>" + out.message + "</strong>";
      form.reset();
    } catch (err) {
      result.className = "form-result err"; result.textContent = "⚠️ " + err.message;
    } finally { btn.disabled = false; btn.textContent = "Submit Application →"; }
  });

  /* "Ask AI" shortcuts open the chatbot with a pre-filled question */
  document.addEventListener("click", e => {
    const b = e.target.closest(".ask-course");
    if (b && window.AMSChat) window.AMSChat.ask("Tell me about the " + b.dataset.course + " course — seats, duration and careers");
    if (e.target.closest("#askBotBtn") && window.AMSChat) window.AMSChat.open();
  });
})();
