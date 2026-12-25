/* Reads text aloud with the browser's own voices (no server, no outside service).
 * <button data-read="#passage-1"> reads an element; data-read-text reads a string. */
(function () {
  "use strict";
  const synth = window.speechSynthesis;
  if (!synth) {
    document.documentElement.classList.add("no-voice");
    return;
  }
  let active = null;

  function voice() {
    const all = synth.getVoices().filter((v) => v.lang.toLowerCase().startsWith("en"));
    return all.find((v) => v.localService && v.lang === "en-GB")
      || all.find((v) => v.localService)
      || all.find((v) => v.lang === "en-GB")
      || all[0] || null;
  }

  function stop() {
    synth.cancel();
    if (active) active.removeAttribute("data-reading");
    active = null;
  }

  function read(button) {
    const again = active === button;
    stop();
    if (again) return;
    const source = button.dataset.readText || document.querySelector(button.dataset.read)?.innerText || "";
    // Long texts are cut into sentences: some browsers stop after 15 seconds.
    const parts = source.replace(/\s+/g, " ").match(/[^.!?]+[.!?]*/g) || [];
    if (!parts.length) return;
    active = button;
    button.setAttribute("data-reading", "");
    parts.forEach((text, i) => {
      const u = new SpeechSynthesisUtterance(text.trim());
      const v = voice();
      if (v) u.voice = v;
      u.lang = v ? v.lang : "en-GB";
      u.rate = 0.95;
      if (i === parts.length - 1) u.onend = () => { if (active === button) stop(); };
      synth.speak(u);
    });
  }

  document.addEventListener("click", (e) => {
    const button = e.target.closest("[data-read], [data-read-text]");
    if (button) { e.preventDefault(); read(button); }
  });
  window.addEventListener("pagehide", stop);
  synth.getVoices();
})();
