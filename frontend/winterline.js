(() => {
  "use strict";
  const defaultSeconds = 900;
  const valid = value => Number.isInteger(value) && value >= 10 && value <= 86400 && value % 5 === 0;
  function segment(chunk, seconds, first = 0) {
    const count = seconds / 5;
    const within = chunk % count;
    const station = (first + Math.floor(chunk / count)) % 3;
    const part = within === count - 1 ? 18 : within % 18;
    return { station, part, offset: (chunk - part) * 5 };
  }
  // The theme has a native 45-minute clock. Only advance through its last five
  // seconds per stop when the corresponding transition is actually on screen.
  function paletteTime(time, seconds, first, cycle) {
    const station = (first + Math.floor(time / seconds)) % 3;
    const travel = Math.max(0, time % seconds - (seconds - 5));
    const hold = cycle / 3;
    return station * hold + (travel > 0 ? hold - 5000 + travel * 1000 : 0);
  }
  if (typeof document === "undefined") {
    module.exports = { valid, segment, paletteTime, defaultSeconds };
    return;
  }
  const key = "winterline:seconds-per-scene";
  function preference() {
    try {
      const n = Number(localStorage.getItem(key));
      if (valid(n)) return n;
    } catch {}
    const configured = Number(getComputedStyle(root).getPropertyValue("--winterline-seconds"));
    return valid(configured) ? configured : defaultSeconds;
  }
  const movies = new Set(["winterline"]);
  const root = document.documentElement;
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const base = document.currentScript.src;
  let active, queued = false;
  function reset() {
    document.querySelector("#winterline-options")?.close();
    const old = active;
    active = undefined;
    delete root.dataset.winterlinePlaying;
    if (!old) return;
    old.abort.abort();
    old.palette?.play();
    old.el.pause();
    old.el.removeAttribute("src");
    old.el.load();
    old.el.remove();
    if (old.url) URL.revokeObjectURL(old.url);
  }
  function failed(item) {
    if (item !== active) return;
    item.failed = true;
    delete root.dataset.winterlinePlaying;
    item.palette?.play();
    item.el.remove();
    if (item.url) URL.revokeObjectURL(item.url);
    item.url = undefined;
    console.warn("Winterline video unavailable. Using the normal theme background.");
  }
  function sync(item, seconds = item.el.currentTime) {
    if (active !== item || !root.dataset.winterlinePlaying) return;
    if (!item.palette || item.palette.playState === "idle") {
      item.palette = root.getAnimations().find(a => a.animationName === "glassToneLong" || a.animationName === "glassTone30");
    }
    const a = item.palette;
    if (!a) return;
    // Keep scene colors in sync without invalidating the UI on every video frame.
    if (a.playState !== "paused") a.pause();
    const cycle = a.effect.getTiming().duration;
    const target = paletteTime(seconds, item.seconds, item.first, cycle);
    if (Math.abs((a.currentTime || 0) - target) > 24) a.currentTime = target;
  }
  function visibility() {
    const item = active;
    if (!item || item.failed || !item.url) return;
    if (document.hidden) item.el.pause();
    else item.el.play().catch(e => { if (e.name !== "AbortError") failed(item); });
  }
  async function mount(name, first = 0, seconds = preference()) {
    const el = document.createElement("video");
    const item = active = { name, first, seconds, el, abort: new AbortController() };
    el.id = "winterline-video";
    el.muted = el.defaultMuted = el.loop = el.playsInline = true;
    el.disablePictureInPicture = el.disableRemotePlayback = true;
    el.tabIndex = -1;
    el.setAttribute("aria-hidden","true");
    el.inert = true;
    el.addEventListener("error", () => failed(item), {once:true});
    el.addEventListener("playing", () => {
      if (item !== active || item.failed) return;
      root.dataset.winterlinePlaying = name;
      sync(item);
    });
    if (typeof el.requestVideoFrameCallback === "function") {
      const followFrame = (_, frame) => {
        if (item !== active || item.failed) return;
        sync(item, frame.mediaTime);
        item.callback = el.requestVideoFrameCallback(followFrame);
      };
      item.callback = el.requestVideoFrameCallback(followFrame);
      item.abort.signal.addEventListener("abort", () => el.cancelVideoFrameCallback(item.callback), {once:true});
    } else {
      el.addEventListener("timeupdate", () => sync(item));
    }
    el.addEventListener("seeked", () => sync(item));
    document.body.prepend(el);
    if (!window.MediaSource || !MediaSource.isTypeSupported('video/mp4; codecs="avc1.4D402A"')) {
      failed(item);
      return;
    }
    const source = new MediaSource();
    const signal = item.abort.signal;
    el.loop = false;
    source.addEventListener("sourceopen", () => {
      if (item !== active) return;
      const buffer = source.addSourceBuffer('video/mp4; codecs="avc1.4D402A"');
      let chunk = 0, lastStation = -1, loading = false;
      async function append(file, offset) {
        const response = await fetch(new URL("./quarters/" + file, base), {signal});
        if (!response.ok) throw Error("missing video segment");
        const bytes = await response.arrayBuffer();
        if (signal.aborted || item.failed) return;
        if (offset != null) buffer.timestampOffset = offset;
        buffer.appendBuffer(bytes);
      }
      async function fill() {
        if (loading || buffer.updating || signal.aborted || item.failed || source.readyState !== "open") return;
        const now = el.currentTime;
        if (buffer.buffered.length && now - buffer.buffered.start(0) > 30) {
          buffer.remove(0, now - 12);
          return;
        }
        if (chunk*5 - now >= 15) return;
        loading = true;
        try {
          const { station, part, offset } = segment(chunk, seconds, first);
          if (station !== lastStation) {
            await append(station + "-init.mp4");
            lastStation = station;
          } else {
            await append(station + "-" + part + ".m4s", offset);
            chunk++;
          }
        } catch { failed(item); }
        finally { loading = false; }
      }
      buffer.addEventListener("error", () => failed(item), {signal});
      buffer.addEventListener("updateend", fill, {signal});
      el.addEventListener("timeupdate", fill, {signal});
      fill();
    }, {once:true,signal});
    item.url = URL.createObjectURL(source);
    el.src = item.url;
    visibility();
  }
  function refresh() {
    queued = false;
    const requested = getComputedStyle(root).getPropertyValue("--winterline-video").trim();
    const name = !motion.matches && movies.has(requested) ? requested : null;
    if ((active?.name ?? null) === name) return;
    reset();
    if (name) mount(name);
  }
  function queue() {
    if (!queued) { queued = true; requestAnimationFrame(refresh); }
  }
  const obs = new MutationObserver(queue);
  obs.observe(root, {attributes:true,attributeFilter:["class","style","data-theme"]});
  obs.observe(document.head, {childList:true,subtree:true,characterData:true});
  motion.addEventListener("change",queue);
  document.addEventListener("animationstart",e=>{if(e.animationName==="winterline")queue();});
  document.addEventListener("visibilitychange",visibility);
  window.addEventListener("pagehide",reset);
  window.addEventListener("pageshow",queue);
  function showSettings() {
    if (!active || document.querySelector("#winterline-options")) return;
    const dialog = document.createElement("dialog");
    dialog.id = "winterline-options";
    dialog.setAttribute("aria-labelledby", "wl-title");
    dialog.innerHTML = `
      <form>
        <h2 id="wl-title">Winterline</h2>
        <label for="wl-time">Time per scene</label>
        <div class="wl-row">
          <input required id="wl-time" type="number" step="any" min="0.1">
          <select aria-label="Time unit"><option value="60">Minutes</option><option value="1">Seconds</option></select>
        </div>
        <p>Includes the 5-second camera move. Saving restarts the current scene.</p>
        <p role="status"></p>
        <footer><button type="button">Cancel</button><button type="submit">Save</button></footer>
      </form>`;
    const field = dialog.querySelector("input");
    const units = dialog.querySelector("select");
    const status = dialog.querySelector('[role="status"]');
    units.value = active.seconds % 60 === 0 ? "60" : "1";
    field.value = active.seconds / Number(units.value);
    const check = () => {
      const value = Number(field.value) * Number(units.value);
      status.textContent = !valid(value) ? "Use a multiple of 5 seconds from 10 seconds to 24 hours."
        : value % 90 ? "For seamless motion, choose a multiple of 90 seconds." : "";
      return value;
    };
    dialog.oninput = check;
    dialog.onclose = () => dialog.remove();
    dialog.querySelector("button").onclick = () => dialog.close();
    dialog.querySelector("form").onsubmit = event => {
      event.preventDefault();
      const seconds = check();
      if (!valid(seconds) || !active) return;
      try { localStorage.setItem(key, String(seconds)); }
      catch { status.textContent = "Could not save this setting."; return; }
      dialog.close();
      if (active.seconds === seconds) return;
      const station = (active.first + Math.floor(active.el.currentTime / active.seconds)) % 3;
      const name = active.name;
      reset();
      mount(name, station, seconds);
    };
    document.body.append(dialog);
    dialog.showModal();
    field.select();
  }
  window.addEventListener("keydown", event => {
    if (!active || event.repeat || !event.altKey || !event.shiftKey || event.ctrlKey ||
        event.metaKey || event.code !== "KeyW") return;
    event.preventDefault();
    event.stopPropagation();
    showSettings();
  }, true);
  queue();
})();
