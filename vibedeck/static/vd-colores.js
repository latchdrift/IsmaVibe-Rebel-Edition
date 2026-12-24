/* IsmaVibe · Colores (paleta de todo el entorno, fondo incluido)
   ---------------------------------------------------------------
   original   rosa y morado (the app's own colors)
   oceano     turquesa y azul
   fuego      naranja y rojo
   esmeralda  verde y aguamarina
   musica     "Al ritmo de la música": each song takes its color from
              its key on the Camelot wheel (keys that mix well get
              neighbouring colors), the background light pulses on its
              BPM, and the colors drift bar by bar while it plays,
              faster when the next records raise the energy.
   Fixed palettes live in vd-estilos-colores.css (html[data-theme=…]);
   "musica" is painted here, as inline variables on <html>.
   Night mode always wins. Kept per screen (localStorage "vdTheme");
   the page's <head> applies it before the first paint.

   Load after vd-menu.js. Uses from the page: $, S, sugg, lastKey,
   showBpm, toast, setNight. The page calls VDColores.onSong() from
   renderSugg() and VDColores.onNight() from setNight(). */
(() => {
  const NAMES = {original: "Colores originales", oceano: "Océano", fuego: "Fuego", esmeralda: "Esmeralda", musica: "Al ritmo de la música"};
  const VARS = ["--acc", "--acc2", "--a1", "--a2", "--a3", "--tint1", "--tint2", "--litebg", "--litebg2", "--beat"];
  const html = document.documentElement;
  let THEME = html.dataset.theme || "original";
  if (!NAMES[THEME]) THEME = "original";
  const mus = {key: null, hue: 0, t: null};

  function set(th, tell){
    if (!NAMES[th]) th = "original";
    THEME = th;
    if (th === "original") delete html.dataset.theme; else html.dataset.theme = th;
    if (th !== "musica") VARS.forEach(v => html.style.removeProperty(v));
    try { localStorage.setItem("vdTheme", th); } catch(e){}
    document.querySelectorAll(".opt[data-th]").forEach(b => b.classList.toggle("on", b.dataset.th === th));
    if (tell && html.classList.contains("night")) setNight(false);       // picking a color ends night mode
    mus.key = null; music();
    if (tell) toast("🎨 " + NAMES[th] + (th === "musica" ? " · cambia con cada canción y su tempo" : ""), th === "musica" ? 3600 : 2200);
  }

  const hsl2rgb = (h, s, l) => {
    s /= 100; l /= 100;
    const k = n => (n + h / 30) % 12, a = s * Math.min(l, 1 - l);
    const f = n => Math.round(255 * (l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))));
    return [f(0), f(8), f(4)];
  };
  const bpmNow = () => { const b = showBpm((sugg.current || {}).bpm); return b && b > 40 ? b : 0; };

  function paint(h){
    const st = html.style, H = x => ((x % 360) + 360) % 360;
    const c1 = hsl2rgb(H(h), 95, 62), c2 = hsl2rgb(H(h + 42), 90, 64), c3 = hsl2rgb(H(h + 20), 100, 86);
    st.setProperty("--acc", `rgb(${c1})`); st.setProperty("--acc2", `rgb(${c2})`);
    st.setProperty("--a1", c1.join(" ")); st.setProperty("--a2", c2.join(" ")); st.setProperty("--a3", c3.join(" "));
    st.setProperty("--tint1", `hsla(${H(h)},90%,50%,.42)`); st.setProperty("--tint2", `hsla(${H(h + 150)},85%,46%,.36)`);
    st.setProperty("--litebg", `hsl(${H(h)},55%,14%)`); st.setProperty("--litebg2", `hsl(${H(h)},45%,7%)`);
    st.setProperty("--beat", (60 / (bpmNow() || 100)).toFixed(3) + "s");
  }

  function music(){
    clearTimeout(mus.t);
    if (THEME !== "musica") return;
    if (html.classList.contains("night")){              // night mode wins: plain greys
      VARS.forEach(v => html.style.removeProperty(v)); mus.key = null; return;
    }
    const cam = String((sugg.current || {}).camelot || "");
    const key = (lastKey || "") + "|" + cam;
    if (mus.key !== key){                               // a new song (or its key just arrived)
      mus.key = key;
      const m = /^(\d{1,2})([AB])$/i.exec(cam);
      if (m) mus.hue = ((+m[1] - 1) * 30 + (m[2].toUpperCase() === "B" ? 12 : 0)) % 360;
      else { let x = 0; for (const ch of lastKey || "") x = (x * 31 + ch.charCodeAt(0)) % 360; mus.hue = x; }
    }
    paint(mus.hue);
    const bar = () => 4 * 60000 / (bpmNow() || 100);    // one bar of the song
    mus.t = setTimeout(function drift(){
      if (THEME !== "musica") return;
      if (S && S.state === "PLAYING"){
        const ups = document.querySelectorAll(".sat:not(.dim) .en.up").length;
        const downs = document.querySelectorAll(".sat:not(.dim) .en.down").length;
        mus.hue += ups > downs ? 14 : downs > ups ? 6 : 10;
        paint(mus.hue);
      }
      mus.t = setTimeout(drift, bar());
    }, bar());
  }

  window.VDColores = {
    set, current: () => THEME,
    onSong: () => { if (THEME === "musica") music(); },
    onNight: () => { if (THEME === "musica"){ mus.key = null; music(); } },
  };
  VDMenu.wire("#temas", "#tempop", "th", th => set(th, true), true);   // section "Colores" of the Temas menu
  set(THEME, false);
})();
