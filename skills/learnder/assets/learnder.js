// Learnder: shared behavior for every lesson page. Works offline (file://).
(function () {
  const body = document.body;
  const lesson = body.dataset.lesson;
  const total = Number(body.dataset.total || 0);
  let t = {};
  try { t = JSON.parse(body.dataset.i18n || "{}"); } catch { /* keep defaults */ }
  t = Object.assign({ copy: "Copy", copied: "Copied ✓", mark: "Mark as understood", marked: "Understood ✓", of: "of", understood: "understood" }, t);

  const store = {
    get(key, fallback) {
      try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage unavailable */ }
    },
  };
  const doneKey = (slug) => `learnder:${slug}:done`;
  const getDone = (slug) => new Set(store.get(doneKey(slug), []));

  // Diff / full view toggle (remembered across pages)
  document.querySelectorAll(".code-panel").forEach((panel) => {
    const buttons = panel.querySelectorAll("[data-set-view]");
    if (!buttons.length) return;
    const apply = (view) => {
      panel.dataset.view = view;
      buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.setView === view)));
    };
    apply(store.get("learnder:view", "diff"));
    buttons.forEach((b) => b.addEventListener("click", () => { apply(b.dataset.setView); store.set("learnder:view", b.dataset.setView); }));

    const copy = panel.querySelector(".copy");
    if (copy) copy.addEventListener("click", (e) => e.stopPropagation());
    const raw = panel.querySelector(".raw");
    if (copy && raw) {
      copy.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(raw.value); }
        catch { raw.hidden = false; raw.select(); document.execCommand("copy"); raw.hidden = true; }
        copy.textContent = t.copied;
        setTimeout(() => (copy.textContent = t.copy), 1400);
      });
    }
  });

  // Term in code <-> its card
  const highlightTerm = (id, on) =>
    document.querySelectorAll(`.term[data-term="${id}"]`).forEach((el) => el.classList.toggle("hl", on));
  const openCard = (id) => {
    const card = document.getElementById(`term-${id}`);
    if (!card) return;
    card.scrollIntoView({ behavior: "smooth", block: "center" });
    card.classList.remove("flash");
    void card.offsetWidth;
    card.classList.add("flash");
    setTimeout(() => card.classList.remove("flash"), 1600);
  };
  document.querySelectorAll(".term").forEach((el) => {
    el.addEventListener("click", () => openCard(el.dataset.term));
    el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openCard(el.dataset.term); } });
    el.addEventListener("mouseenter", () => highlightTerm(el.dataset.term, true));
    el.addEventListener("mouseleave", () => highlightTerm(el.dataset.term, false));
  });
  document.querySelectorAll(".card").forEach((card) => {
    card.addEventListener("mouseenter", () => highlightTerm(card.dataset.term, true));
    card.addEventListener("mouseleave", () => highlightTerm(card.dataset.term, false));
  });

  // Keyboard navigation
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || /INPUT|TEXTAREA/.test(document.activeElement?.tagName || "")) return;
    const dir = e.key === "ArrowRight" ? "next" : e.key === "ArrowLeft" ? "prev" : null;
    const link = dir && document.querySelector(`[data-nav="${dir}"]`);
    if (link) location.href = link.href;
  });

  // Stage page: mark as understood
  const stage = Number(body.dataset.stage || 0);
  const doneBtn = document.querySelector(".done-btn");
  if (lesson && stage && doneBtn) {
    const paint = () => {
      const on = getDone(lesson).has(stage);
      doneBtn.setAttribute("aria-pressed", String(on));
      doneBtn.textContent = on ? t.marked : t.mark;
    };
    doneBtn.addEventListener("click", () => {
      const done = getDone(lesson);
      done.has(stage) ? done.delete(stage) : done.add(stage);
      store.set(doneKey(lesson), [...done]);
      paint();
    });
    paint();
    store.set(`learnder:${lesson}:last`, location.pathname.split("/").slice(-2).join("/"));
  }

  // Lesson index: progress + resume
  if (body.dataset.page === "lesson-index" && lesson) {
    const done = getDone(lesson);
    document.querySelectorAll(".stage-link").forEach((a) => a.classList.toggle("done", done.has(Number(a.dataset.n))));
    const pct = total ? Math.round((100 * done.size) / total) : 0;
    const bar = document.getElementById("lesson-bar");
    if (bar) bar.style.width = pct + "%";
    const label = document.getElementById("lesson-progress");
    if (label) label.textContent = `${done.size} ${t.of} ${total} ${t.understood}`;
    const last = store.get(`learnder:${lesson}:last`, null);
    const resume = document.getElementById("resume");
    if (last && resume) { resume.href = last; resume.hidden = false; }
  }

  // Root index: per-lesson progress
  document.querySelectorAll("[data-lesson-card]").forEach((card) => {
    const done = getDone(card.dataset.lessonCard).size;
    const t = Number(card.dataset.total || 0);
    const fill = card.querySelector(".mini-bar span");
    if (fill && t) fill.style.width = Math.round((100 * done) / t) + "%";
  });
})();
