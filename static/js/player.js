/* Attempt player: server-deadline timer, debounced autosave, recorder, listening player.
 * All network calls go through window.api. */
(function () {
  "use strict";
  const AUTOSAVE_MS = 800;

  function serialize(form) {
    const out = {};
    for (const el of form.elements) {
      if (!el.name) continue;
      if (el.dataset.multi !== undefined) {
        out[el.name] = out[el.name] || [];
        if (el.checked) out[el.name].push(el.value);
      } else if (el.type === "radio") {
        if (!(el.name in out)) out[el.name] = "";
        if (el.checked) out[el.name] = el.value;
      } else if (el.dataset.json !== undefined) {
        out[el.name] = el.value ? JSON.parse(el.value) : [];
      } else {
        out[el.name] = el.value;
      }
    }
    return out;
  }

  function syncReorder(root) {
    root.querySelectorAll("[data-reorder]").forEach((box) => {
      const ids = [...box.querySelectorAll("[data-id]")].map((n) => n.dataset.id);
      box.querySelector("input[data-json]").value = JSON.stringify(ids);
    });
  }

  /* Uploads still running; the section waits for them before it closes. */
  const uploads = new Set();
  const shown = (order) => window.dispatchEvent(new CustomEvent("item-shown", { detail: { order } }));

  /* Browser recordings (webm / mp4) → 16 kHz mono WAV, so the server can analyse
   * the voice without any extra software. Falls back to the original file. */
  async function toWav(blob) {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    try {
      const source = await ctx.decodeAudioData(await blob.arrayBuffer());
      const rate = 16000;
      const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(source.duration * rate)), rate);
      const node = offline.createBufferSource();
      node.buffer = source;
      node.connect(offline.destination);
      node.start();
      const samples = (await offline.startRendering()).getChannelData(0);
      const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
      const text = (at, s) => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
      text(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); text(8, "WAVEfmt ");
      view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
      view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true);
      view.setUint16(32, 2, true); view.setUint16(34, 16, true);
      text(36, "data"); view.setUint32(40, samples.length * 2, true);
      for (let i = 0; i < samples.length; i++) {
        const v = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(44 + i * 2, v < 0 ? v * 32768 : v * 32767, true);
      }
      return new Blob([view], { type: "audio/wav" });
    } finally {
      ctx.close();
    }
  }

  /* Optional speech-to-text in the student's own browser. "on_device" uses it only
   * when the browser can do it locally; nothing is sent to an outside service. */
  async function startListening(mode) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const off = { stop: async () => "" };
    if (!SR || !mode || mode === "off") return off;
    const lang = "en-US";
    try {
      const rec = new SR();
      if (mode === "on_device") {
        if (!SR.available) return off;
        const options = { langs: [lang], processLocally: true };
        const state = await SR.available(options);
        if (state !== "available") {
          if (state === "downloadable" && SR.install) SR.install(options).catch(() => {});
          return off;
        }
        rec.processLocally = true;
      }
      const parts = [];
      let live = true, finish = null;
      rec.lang = lang;
      rec.continuous = true;
      rec.interimResults = false;
      rec.onresult = (e) => {
        for (let i = e.resultIndex; i < e.results.length; i++) {
          if (e.results[i].isFinal) parts.push(e.results[i][0].transcript.trim());
        }
      };
      rec.onerror = (e) => { if (["not-allowed", "service-not-allowed", "network"].includes(e.error)) live = false; };
      rec.onend = () => {
        if (finish) finish();
        else if (live) { try { rec.start(); } catch (e) { live = false; } }
      };
      rec.start();
      return {
        stop: () => new Promise((resolve) => {
          const done = () => resolve(parts.join(" ").trim());
          if (!live) return done();
          finish = done;
          setTimeout(done, 2500);
          try { rec.stop(); } catch (e) { done(); }
        }),
      };
    } catch (e) {
      return off;
    }
  }

  window.reorder = function (button, delta) {
    const row = button.closest("[data-id]");
    const sibling = delta < 0 ? row.previousElementSibling : row.nextElementSibling;
    if (!sibling || !sibling.dataset.id) return;
    delta < 0 ? sibling.before(row) : sibling.after(row);
    syncReorder(row.closest("form"));
    row.closest("form").dispatchEvent(new Event("change", { bubbles: true }));
  };

  /* Drag paragraphs into place (the arrow buttons do the same by keyboard). */
  document.addEventListener("dragstart", (e) => {
    const row = e.target.closest?.("[data-reorder] [data-id]");
    const word = e.target.closest?.("[data-word]");
    if (row) { row.classList.add("opacity-50"); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ""); window.__drag = row; }
    if (word) e.dataTransfer.setData("text/word", word.dataset.word);
  });
  document.addEventListener("dragover", (e) => {
    const over = e.target.closest?.("[data-reorder] [data-id]");
    const row = window.__drag;
    if (row && over && over !== row && over.parentElement === row.parentElement) {
      e.preventDefault();
      const box = over.getBoundingClientRect();
      if (e.clientY < box.top + box.height / 2) over.before(row); else over.after(row);
    } else if (row || e.target.closest?.("[data-gap]")) e.preventDefault();
  });
  document.addEventListener("dragend", () => {
    const row = window.__drag;
    window.__drag = null;
    if (!row) return;
    row.classList.remove("opacity-50");
    syncReorder(row.closest("form"));
    row.closest("form").dispatchEvent(new Event("change", { bubbles: true }));
  });
  document.addEventListener("drop", (e) => {
    const gap = e.target.closest?.("[data-gap]");
    const word = e.dataTransfer?.getData("text/word");
    if (!gap || !word) return;
    e.preventDefault();
    fillGap(gap.querySelector("select"), word);
  });
  function fillGap(select, word) {
    const form = select.closest("form");
    form.querySelectorAll("[data-gap] select").forEach((s) => { if (s !== select && s.value === word) s.value = ""; });
    select.value = word;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  }
  window.placeWord = function (button) {
    const gaps = [...button.closest("form").querySelectorAll("[data-gap] select")];
    const holder = gaps.find((s) => s.value === button.dataset.word);
    if (holder) { holder.value = ""; holder.dispatchEvent(new Event("change", { bubbles: true })); return; }
    const free = gaps.find((s) => !s.value);
    if (free) fillGap(free, button.dataset.word);
  };

  document.addEventListener("alpine:init", () => {
    window.Alpine.data("player", (cfg) => ({
      idx: 0,
      count: cfg.count,
      remaining: 0,
      clockText: "--:--",
      warning: "",
      saveLabel: "",
      saveError: false,
      confirmOpen: false,
      pending: {},
      offset: 0,
      deadline: null,
      advancing: false,
      linear: !!cfg.linear,
      size: localStorage.getItem("exam-size") || "md",
      contrast: localStorage.getItem("exam-contrast") || "standard",
      menu: false,
      help: false,
      intro: false,
      pane: "passage",
      split: +(localStorage.getItem("exam-split") || 50),
      timePct: 100,
      flags: {},
      answered: {},
      navKeys: [],
      hl: { show: false, x: 0, y: 0 },

      init() {
        this.flagKey = "exam-flags-" + cfg.attempt;
        try { this.flags = JSON.parse(localStorage.getItem(this.flagKey) || "{}"); } catch (e) { this.flags = {}; }
        this.navKeys = [...document.querySelectorAll("[data-nav]")].map((b) => b.dataset.nav);
        document.querySelectorAll("form[data-item]").forEach((f) => this.mark(f));
        this.introKey = "exam-intro-" + cfg.attempt + "-" + cfg.section;
        this.intro = !sessionStorage.getItem(this.introKey);
        document.addEventListener("selectionchange", () => {
          const sel = window.getSelection();
          if (!sel || sel.isCollapsed) this.hl.show = false;
        });
        this.$watch("answered", () => this.usedWords());
        this.usedWords();
        const clock = JSON.parse(document.getElementById("player-clock").textContent);
        this.applyClock(clock);
        document.querySelectorAll("form[data-item]").forEach(syncReorder);
        const saved = sessionStorage.getItem("player-idx-" + cfg.attempt + "-" + clock.section_index);
        if (saved !== null) this.idx = Math.min(+saved, this.count - 1);
        this.sectionKey = "player-idx-" + cfg.attempt + "-" + clock.section_index;
        setInterval(() => this.tick(), 250);
        setInterval(() => this.resync(), 30000);
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "visible") this.resync();
          else this.flush();
        });
        window.addEventListener("beforeunload", (e) => {
          this.flush();
          if (uploads.size && !this.advancing) e.preventDefault();
        });
        if (!this.intro) setTimeout(() => shown(this.currentOrder()), 400);
      },
      currentOrder() {
        return +document.querySelectorAll("form[data-item]")[this.idx].dataset.item;
      },
      usedWords() {
        document.querySelectorAll("[data-word]").forEach((chip) => {
          const used = [...chip.closest("form").querySelectorAll("[data-gap] select")].some((s) => s.value === chip.dataset.word);
          chip.toggleAttribute("data-used", used);
        });
      },
      setPref(key, value) {
        this[key] = value;
        localStorage.setItem("exam-" + key, value);
      },
      dismissIntro() {
        this.intro = false;
        sessionStorage.setItem(this.introKey, "1");
        shown(this.currentOrder());
      },
      keys(e) {
        if (!e.altKey || this.intro || this.confirmOpen) return;
        if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
        e.preventDefault();
        if (e.key === "ArrowRight") this.go(this.idx + 1);
        else if (!this.linear) this.go(this.idx - 1);
      },
      fullscreen() {
        if (document.fullscreenElement) document.exitFullscreen();
        else document.documentElement.requestFullscreen?.().catch(() => {});
      },
      drag(e) {
        const box = e.currentTarget.parentElement.getBoundingClientRect();
        const move = (ev) => {
          this.split = Math.round(Math.min(75, Math.max(25, ((ev.clientX - box.left) / box.width) * 100)));
        };
        const up = () => {
          window.removeEventListener("pointermove", move);
          window.removeEventListener("pointerup", up);
          localStorage.setItem("exam-split", this.split);
        };
        window.addEventListener("pointermove", move);
        window.addEventListener("pointerup", up);
      },
      selectText() {
        const sel = window.getSelection();
        if (!sel || sel.isCollapsed || !sel.toString().trim()) { this.hl.show = false; return; }
        const rect = sel.getRangeAt(0).getBoundingClientRect();
        this.hl = { show: true, x: Math.max(8, rect.left + rect.width / 2 - 80), y: Math.max(8, rect.top - 46) };
      },
      highlight() {
        const sel = window.getSelection();
        if (sel && !sel.isCollapsed) {
          const range = sel.getRangeAt(0);
          if (range.commonAncestorContainer.parentElement?.closest(".exam-passage") || range.commonAncestorContainer.closest?.(".exam-passage")) {
            const mark = document.createElement("mark");
            mark.appendChild(range.extractContents());
            range.insertNode(mark);
          }
          sel.removeAllRanges();
        }
        this.hl.show = false;
      },
      clearHighlights() {
        document.querySelectorAll(".exam-passage mark").forEach((m) => m.replaceWith(...m.childNodes));
        document.querySelectorAll(".exam-passage").forEach((p) => p.normalize());
        this.hl.show = false;
      },
      mark(form) {
        if (!form) return;
        const order = form.dataset.item;
        const data = serialize(form);
        const filled = (v) => (Array.isArray(v) ? v.length > 0 : String(v ?? "").trim() !== "");
        const any = Object.values(data).some(filled) || !!form.querySelector('[data-recorded="1"]');
        const next = { ...this.answered };
        this.navKeys.filter((k) => k.startsWith(order + ":")).forEach((k) => {
          const key = k.slice(order.length + 1);
          next[k] = key === "*" ? any : filled(data[key]);
        });
        Object.keys(data).forEach((key) => { next[order + ":" + key] = filled(data[key]); });
        this.answered = next;
      },
      toggleFlag(key) {
        const next = { ...this.flags };
        if (next[key]) delete next[key]; else next[key] = true;
        this.flags = next;
        localStorage.setItem(this.flagKey, JSON.stringify(next));
      },
      qClass(key) {
        const current = this.itemIndex(key) === this.idx;
        if (this.flags[key]) return "!border-amber-400 !bg-amber-400 !text-ink" + (current ? " ring-2 ring-amber-200" : "");
        if (this.answered[key]) return "!border-ink !bg-ink !text-white" + (current ? " ring-2 ring-brand/30" : "");
        return current ? "!border-brand !text-brand" : "";
      },
      itemIndex(key) {
        const order = key.split(":")[0];
        return [...document.querySelectorAll("form[data-item]")].findIndex((f) => f.dataset.item === order);
      },
      navLabel(key) {
        const btn = document.querySelector(`[data-nav="${key}"]`);
        return btn ? btn.textContent.trim() : key;
      },
      jump(i, key) {
        this.go(i);
        const [order, q] = key.split(":");
        this.$nextTick(() => {
          const target = q === "*" ? null : document.getElementById(`q-${order}-${q}`);
          const form = document.querySelector(`form[data-item="${order}"]`);
          const el = target || form;
          if (!el) return;
          if (target) this.pane = "questions";
          el.scrollIntoView({ behavior: "smooth", block: "center" });
          const input = (target || form).querySelector("input:not([type=hidden]), select, textarea");
          if (input) setTimeout(() => input.focus({ preventScroll: true }), 250);
        });
      },
      stats() {
        const keys = this.navKeys;
        return {
          total: keys.length,
          answered: keys.filter((k) => this.answered[k]).length,
          unanswered: keys.filter((k) => !this.answered[k]),
          flagged: keys.filter((k) => this.flags[k]),
        };
      },
      applyClock(clock) {
        this.offset = clock.server_now_ms - Date.now();
        this.deadline = clock.deadline_ms;
        this.tick();
      },
      resync() {
        api.get(`/attempts/${cfg.attempt}/state/`).then((clock) => {
          if (clock.status !== "in_progress" || clock.section_index !== JSON.parse(document.getElementById("player-clock").textContent).section_index) {
            location.reload();
            return;
          }
          this.applyClock(clock);
        }).catch(() => {});
      },
      tick() {
        if (!this.deadline) return;
        const ms = this.deadline - (Date.now() + this.offset);
        this.remaining = Math.max(0, Math.ceil(ms / 1000));
        const m = Math.floor(this.remaining / 60), s = this.remaining % 60;
        this.clockText = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
        if (cfg.total) this.timePct = Math.min(100, (this.remaining / cfg.total) * 100);
        if (this.remaining <= 10 && this.remaining > 0) this.warning = "10 seconds left — your answers are saved automatically.";
        else if (this.remaining <= 60 && this.remaining > 0) this.warning = "1 minute left in this section.";
        if (this.remaining === 0 && !this.advancing) {
          this.warning = "Time is up — moving on…";
          this.advance();
        }
      },
      go(i) {
        this.flush();
        window.speechSynthesis?.cancel();
        const before = this.idx;
        this.idx = Math.max(0, Math.min(this.count - 1, i));
        this.pane = "passage";
        this.hl.show = false;
        sessionStorage.setItem(this.sectionKey, this.idx);
        window.scrollTo({ top: 0, behavior: "smooth" });
        document.querySelectorAll(".exam-pane").forEach((p) => { p.scrollTop = 0; });
        if (this.idx !== before) shown(this.currentOrder());
      },
      queue(order, form) {
        clearTimeout(this.pending[order]);
        this.saveLabel = "Unsaved changes";
        this.mark(form);
        this.pending[order] = setTimeout(() => this.save(order, form), AUTOSAVE_MS);
      },
      flush() {
        Object.keys(this.pending).forEach((order) => {
          clearTimeout(this.pending[order]);
          delete this.pending[order];
          this.save(+order, document.querySelector(`form[data-item="${order}"]`));
        });
      },
      save(order, form) {
        delete this.pending[order];
        this.saveLabel = "Saving…";
        return api.post(`/attempts/${cfg.attempt}/items/${order}/save/`, { response: serialize(form) })
          .then((res) => {
            this.saveError = false;
            this.saveLabel = "Saved " + new Date(res.saved_at).toLocaleTimeString();
          })
          .catch((err) => {
            this.saveError = true;
            this.saveLabel = err.status === 409 ? err.message : "Not saved — retrying";
            if (err.status === 409) setTimeout(() => location.reload(), 1500);
            else if (err.status !== 400) this.queue(order, form);
          });
      },
      async advance() {
        if (this.advancing) return;
        this.advancing = true;
        shown(-1); // stops any recording or audio still running
        await new Promise((r) => setTimeout(r, 0));
        const saves = Object.keys(this.pending).map((order) => {
          clearTimeout(this.pending[order]);
          delete this.pending[order];
          return this.save(+order, document.querySelector(`form[data-item="${order}"]`));
        });
        await Promise.race([
          Promise.allSettled([...saves, ...uploads]),
          new Promise((r) => setTimeout(r, 12000)),
        ]);
        sessionStorage.removeItem(this.sectionKey);
        this.$refs.advance.submit();
      },
    }));

    window.Alpine.data("recorder", (cfg) => ({
      state: cfg.existing ? "ready" : "idle",
      countdown: 0,
      playback: cfg.existing ? cfg.url : "",
      timer: null,
      media: null,
      chunks: [],
      listener: null,
      finished: null,
      error: "",
      auto: !!cfg.auto,
      onShown(order) {
        if (order !== cfg.order) {
          if (this.state === "recording") this.stop();
          else if (this.state === "preparing") { clearInterval(this.timer); this.state = "idle"; this.release(); }
          return;
        }
        if (this.auto && !cfg.hasAudio && this.state === "idle") this.start();
      },
      onAudioEnded() {
        if (this.auto && this.state === "idle") this.start();
      },
      skipPrep() {
        if (this.state !== "preparing") return;
        clearInterval(this.timer);
        this.begin();
      },
      release() {
        this.media?.stream.getTracks().forEach((t) => t.stop());
      },
      begin() {
        this.state = "recording";
        this.media.start();
        this.listener = startListening(cfg.stt);
        this.countFrom(cfg.max, () => this.stop());
      },
      get label() {
        return {
          idle: "Not recorded yet",
          preparing: "Preparation time",
          recording: "Recording…",
          uploading: "Uploading…",
          ready: "Recording saved",
          error: this.error || "Recording failed",
        }[this.state];
      },
      countFrom(sec, done) {
        clearInterval(this.timer);
        this.countdown = sec;
        this.timer = setInterval(() => {
          this.countdown -= 1;
          if (this.countdown <= 0) { clearInterval(this.timer); done(); }
        }, 1000);
      },
      async start() {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          this.media = new MediaRecorder(stream);
        } catch (e) {
          this.state = "error";
          this.error = "Microphone not available — check browser permissions.";
          return;
        }
        this.chunks = [];
        this.media.ondataavailable = (e) => e.data.size && this.chunks.push(e.data);
        this.media.onstop = () => this.upload();
        window.speechSynthesis?.cancel();
        if (cfg.prep && this.state !== "ready") {
          this.state = "preparing";
          this.countFrom(cfg.prep, () => this.begin());
        } else this.begin();
      },
      stop() {
        clearInterval(this.timer);
        if (this.media && this.media.state === "recording") {
          // Registered now, so closing the section always waits for this upload.
          const job = new Promise((resolve) => { this.finished = resolve; });
          uploads.add(job);
          job.then(() => uploads.delete(job));
          this.media.stop();
        }
        this.release();
      },
      upload() {
        this.state = "uploading";
        this.send().finally(() => this.finished && this.finished());
      },
      async send() {
        const raw = new Blob(this.chunks, { type: this.media.mimeType || "audio/webm" });
        const [wav, transcript] = await Promise.all([
          toWav(raw).catch(() => null),
          Promise.resolve(this.listener).then((l) => (l ? l.stop() : "")).catch(() => ""),
        ]);
        const data = new FormData();
        data.append("audio", wav || raw, wav ? "recording.wav" : "recording.webm");
        data.append("transcript", transcript);
        return api.upload(`/attempts/${cfg.attempt}/items/${cfg.order}/audio/`, data, { timeoutMs: 60000 })
          .then((res) => {
            this.state = "ready";
            this.playback = res.url + "?t=" + Date.now();
            this.$root.dataset.recorded = "1";
            this.$root.dispatchEvent(new CustomEvent("answered", { bubbles: true }));
          })
          .catch((err) => { this.state = "error"; this.error = err.message; });
      },
    }));

    window.Alpine.data("listening", (cfg) => ({
      allowSeek: cfg.allowSeek,
      playing: false,
      exhausted: !!cfg.maxPlays && cfg.plays >= cfg.maxPlays,
      wait: 0,
      waiting: null, // must be declared: undeclared names are shared between items
      onShown(order) {
        clearInterval(this.waiting);
        this.wait = 0;
        if (order !== cfg.order) { this.$refs.audio.pause(); this.playing = false; return; }
        if (!cfg.auto) return;
        if (this.exhausted) { this.ended(); return; }
        this.wait = 3;
        this.waiting = setInterval(() => {
          this.wait -= 1;
          if (this.wait <= 0) { clearInterval(this.waiting); this.play(); }
        }, 1000);
      },
      ended() {
        this.playing = false;
        this.$root.dispatchEvent(new CustomEvent("audio-ended", { bubbles: true }));
      },
      note: cfg.maxPlays ? `You can play this recording ${cfg.maxPlays === 1 ? "once" : cfg.maxPlays + " times"}.` : "",
      progress: 0,
      timeText: "0:00",
      tick() {
        const a = this.$refs.audio;
        const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
        if (a.duration) {
          this.progress = (a.currentTime / a.duration) * 100;
          this.timeText = `${fmt(a.currentTime)} / ${fmt(a.duration)}`;
        }
      },
      init() {
        this.$refs.audio.src = cfg.src;
        if (this.allowSeek) this.$refs.audio.addEventListener("play", () => this.count().catch(() => {}));
      },
      count() {
        return api.post(`/attempts/${cfg.attempt}/items/${cfg.order}/play/`, {});
      },
      play() {
        this.count()
          .then((res) => {
            this.playing = true;
            this.exhausted = res.max_plays && res.play_count >= res.max_plays;
            return this.$refs.audio.play().catch(() => {
              this.playing = false;
              this.note = "The recording could not be played. Reload the page and tell your teacher if it happens again.";
            });
          })
          .catch((err) => {
            if (err.data && err.data.code === "play_limit") { this.exhausted = true; this.note = "No plays left."; }
          });
      },
    }));
  });
})();
