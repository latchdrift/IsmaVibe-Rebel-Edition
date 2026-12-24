/* IsmaVibe - Modo DJ.
   A pixel-art DJ fills the screen and plays the music for you, "I'm feeling
   lucky" style: you put on one song, the DJ follows its vibe (Auto-DJ
   "always" + "Mantener") until you leave. The DJ moves only to the beat of
   the song (its BPM), changes moves every 8 beats depending on the tempo,
   and stands still when the music stops.
   Light on purpose: a tiny canvas (about 150x90 real pixels, scaled up),
   redrawn only on each half beat (4-5 times a second at 120 BPM), and the
   deck behind it is hidden so the browser doesn't paint it. */
(() => {
  "use strict";
  const $ = s => document.querySelector(s);
  // the page keeps these as top-level "let", reachable by name but not on window
  const st = () => (typeof S !== "undefined" ? S : null);
  const sg = () => (typeof sugg !== "undefined" ? sugg : {});
  const flt = () => (typeof filter !== "undefined" ? filter : "all");

  const css = `
#djm{position:fixed;inset:0;z-index:19;display:none;background:#07070b;overflow:hidden;cursor:default}
#djm.on{display:block}
#djm canvas{position:absolute;left:0;top:0;image-rendering:pixelated;image-rendering:crisp-edges}
#djm .djc{position:absolute;right:max(1.6vw,10px);bottom:max(1.8vh,10px);display:flex;flex-direction:column;align-items:flex-end;
  gap:calc(var(--sc,4px) * .6);pointer-events:none;filter:drop-shadow(0 0 14px rgb(var(--a1) / .45))}
#djm .djc canvas,#djm .djmsg canvas,#djm .djlogo canvas{position:static;display:block}
#djm .djlogo{position:absolute;left:max(1.6vw,10px);bottom:max(1.8vh,10px);display:flex;align-items:center;
  gap:calc(var(--sc,4px) * 1.2);pointer-events:none;filter:drop-shadow(0 0 12px rgb(var(--a1) / .35))}
#djm .djlogo div{display:flex;flex-direction:column;gap:calc(var(--sc,4px) * .5)}
#djm .djc canvas[hidden],#djm .djlogo canvas[hidden]{display:none}
@media (max-width:639px){#djm .djc{bottom:calc(max(1.8vh,10px) + 60px)}}   /* phones: the clock sits above the logo */
#djm .djmsg{position:absolute;left:50%;top:calc(max(3vh,14px) + var(--sc,4px) * 22);transform:translateX(-50%);max-width:92vw;pointer-events:none;
  background:rgb(var(--a2) / .28);border:var(--sc,4px) solid rgb(var(--a1) / .7);padding:calc(var(--sc,4px) * 2) calc(var(--sc,4px) * 3)}
#djm .djmsg[hidden]{display:none}
#djm .djbar{position:absolute;left:0;right:0;top:max(3vh,14px);overflow:hidden;pointer-events:none;
  height:calc(var(--sc,4px) * 16);background:rgb(var(--a2) / .2);
  border-top:var(--sc,4px) solid rgb(var(--a1) / .75);border-bottom:var(--sc,4px) solid rgb(var(--a1) / .75)}
#djm .djbar[hidden]{display:none}
#djm .djbar canvas{position:absolute;left:0;top:0;image-rendering:pixelated;image-rendering:crisp-edges;will-change:transform;
  animation:djroll var(--dur,20s) steps(var(--steps,400)) infinite}
#djm.still .djbar canvas{animation-play-state:paused}
@keyframes djroll{from{transform:translateX(100vw)}to{transform:translateX(-100%)}}
#djx{position:absolute;top:calc(max(3vh,14px) + var(--sc,4px) * 21);right:max(1.6vw,10px);width:44px;height:44px;border-radius:50%;font-size:20px;
  border:1px solid rgba(255,255,255,.25);background:rgba(0,0,0,.35);color:#fff;opacity:.35;transition:opacity .3s}
#djx:hover,#djx:focus{opacity:1}
html.djon .app,html.djon #bg,html.djon #tint{visibility:hidden}
#djm.gloom{--a1:112 140 112;--a2:46 47 52;--a3:150 156 148;background:#060607}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${css}</style>`);
  document.body.insertAdjacentHTML("beforeend",
    `<div id="djm" role="dialog" aria-label="Modo DJ"><canvas id="djcv"></canvas>
      <div class="djbar" id="djbar" hidden><canvas id="djtx"></canvas></div>
      <div class="djmsg" id="djmsg" hidden><canvas id="djmsgc"></canvas></div>
      <div class="djlogo"><canvas id="djico"></canvas><div><canvas id="djword"></canvas><canvas id="djby"></canvas></div></div>
      <div class="djc"><canvas id="djbk"></canvas><canvas id="djt"></canvas><canvas id="djcity"></canvas></div>
      <button id="djx" title="Salir del Modo DJ" aria-label="Salir del Modo DJ">✕</button></div>`);

  const root = $("#djm"), cv = $("#djcv"), cx2 = cv.getContext("2d");
  let on = false, W = 160, H = 90, SC = 4, step = 0, spin = 0, timer = null, nextAt = 0, tickT = null;
  let col = {}, prev = null, lastPlaying = null, lastBpm = 0, barKey = "";
  const tx = $("#djtx"), tctx = tx.getContext("2d");

  /* ---------- where and what time ---------- */
  // time zone -> country, for the city line (the browser knows the zone, not the country)
  const TZC = {Bogota:"CO",Mexico_City:"MX",Monterrey:"MX",Merida:"MX",Cancun:"MX",Tijuana:"MX",Guatemala:"GT",
    El_Salvador:"SV",Tegucigalpa:"HN",Managua:"NI",Costa_Rica:"CR",Panama:"PA",Caracas:"VE",Lima:"PE",Guayaquil:"EC",
    La_Paz:"BO",Santiago:"CL",Buenos_Aires:"AR",Cordoba:"AR",Montevideo:"UY",Asuncion:"PY",Sao_Paulo:"BR",Fortaleza:"BR",
    Recife:"BR",Bahia:"BR",Manaus:"BR",Belem:"BR",Santo_Domingo:"DO",Puerto_Rico:"PR",Havana:"CU",Jamaica:"JM",
    New_York:"US",Chicago:"US",Denver:"US",Los_Angeles:"US",Phoenix:"US",Anchorage:"US",Detroit:"US",Honolulu:"US",
    Toronto:"CA",Vancouver:"CA",Montreal:"CA",Edmonton:"CA",Winnipeg:"CA",Halifax:"CA",Madrid:"ES",Canary:"ES",
    Lisbon:"PT",London:"GB",Dublin:"IE",Paris:"FR",Berlin:"DE",Rome:"IT",Amsterdam:"NL",Brussels:"BE",Zurich:"CH",
    Vienna:"AT",Stockholm:"SE",Oslo:"NO",Copenhagen:"DK",Helsinki:"FI",Warsaw:"PL",Prague:"CZ",Athens:"GR",
    Istanbul:"TR",Moscow:"RU",Kiev:"UA",Kyiv:"UA",Tokyo:"JP",Seoul:"KR",Shanghai:"CN",Hong_Kong:"HK",Singapore:"SG",
    Kolkata:"IN",Calcutta:"IN",Dubai:"AE",Sydney:"AU",Melbourne:"AU",Brisbane:"AU",Perth:"AU",Auckland:"NZ",
    Johannesburg:"ZA",Cairo:"EG",Lagos:"NG",Nairobi:"KE",Casablanca:"MA"};
  const CITY_ES = {Bogota:"Bogotá",Mexico_City:"Ciudad de México",Sao_Paulo:"São Paulo",New_York:"Nueva York",
    Los_Angeles:"Los Ángeles",Panama:"Panamá",Merida:"Mérida",Cancun:"Cancún",Asuncion:"Asunción",Cordoba:"Córdoba",
    Belem:"Belém",Havana:"La Habana",London:"Londres",Lisbon:"Lisboa",Rome:"Roma",Berlin:"Berlín",Brussels:"Bruselas",
    Zurich:"Zúrich",Vienna:"Viena",Stockholm:"Estocolmo",Copenhagen:"Copenhague",Warsaw:"Varsovia",Prague:"Praga",
    Athens:"Atenas",Istanbul:"Estambul",Moscow:"Moscú",Tokyo:"Tokio",Seoul:"Seúl",Shanghai:"Shanghái",Singapore:"Singapur",
    Calcutta:"Calcuta",Kolkata:"Calcuta",Dubai:"Dubái",Cairo:"El Cairo",Montreal:"Montreal",Canary:"Canarias"};
  function place(){
    let tz = ""; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch(e){}
    const k = tz.split("/").pop() || "";
    const city = (window.VDLANG !== "en" && CITY_ES[k]) || k.replace(/_/g, " ");
    let cc = TZC[k] || ((navigator.language || "").split("-")[1] || "").toUpperCase();
    let country = "";
    if (/^[A-Z]{2}$/.test(cc)){ try { country = new Intl.DisplayNames([window.VDLANG || "es"], {type:"region"}).of(cc) || cc; } catch(e){ country = cc; } }
    return [city, country].filter(Boolean).join(", ");
  }
  function clock(){
    const d = new Date(), h = d.getHours(), m = String(d.getMinutes()).padStart(2, "0");
    return [`${h % 12 || 12}:${m}`, h < 12 ? "am" : "pm"];
  }

  /* ---------- colors from the chosen theme ---------- */
  function readColors(){
    const s = getComputedStyle(root);                     // the DJ screen: a gloomy scene overrides the theme here
    const rgb = v => (s.getPropertyValue(v).trim().split(/[\s,]+/).map(Number).filter(n => !isNaN(n)));
    const a1 = rgb("--a1"), a2 = rgb("--a2"), a3 = rgb("--a3");
    const ok = a => a.length >= 3 ? a.slice(0, 3) : null;
    const c1 = ok(a1) || [255, 61, 127], c2 = ok(a2) || [124, 92, 255], c3 = ok(a3) || [207, 196, 255];
    const f = (c, k) => `rgb(${c.map(x => Math.round(x * k)).join(",")})`;
    col = {a1: f(c1, 1), a2: f(c2, 1), a3: f(c3, 1), a1d: f(c1, .55), a2d: f(c2, .55), a2dd: f(c2, .22), a1dd: f(c1, .18), a3d: f(c3, .35)};
  }

  /* ---------- the song ---------- */
  function song(){
    const s = st(), g = sg();
    const playing = !!(s && s.state === "PLAYING" && s.title);
    const k = s ? (s.tidal_id || (s.artist + "|" + s.title)) : "";
    const c = (g.current && g._key === k) ? g.current : {};
    const bpm = c.bpm ? Math.round(typeof showBpm === "function" ? showBpm(c.bpm) : c.bpm) : 0;
    return {playing, title: s && s.title, artist: s && s.artist, bpm, est: !!c.est, key: c.camelot || ""};
  }

  /* ---------- pixels ---------- */
  const P = (x, y, w, h, c) => { cx2.fillStyle = c; cx2.fillRect(x | 0, y | 0, w, h); };
  function line(x0, y0, x1, y1, t, c){            // thick pixel line
    x0 |= 0; y0 |= 0; x1 |= 0; y1 |= 0;
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let e = dx + dy;
    for (let i = 0; i < 200; i++){
      P(x0 - (t >> 1), y0 - (t >> 1), t, t, c);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * e;
      if (e2 >= dy){ e += dy; x0 += sx; }
      if (e2 <= dx){ e += dx; y0 += sy; }
    }
  }
  const FONT = {V:["10001","10001","01010","01010","00100"], I:["111","010","010","010","111"], B:["110","101","110","101","110"],
    E:["111","100","110","100","111"], D:["110","101","101","101","110"], C:["011","100","100","100","011"], K:["101","101","110","101","101"],
    L:["100","100","100","100","111"], A:["010","101","111","101","101"], T:["111","010","010","010","010"],
    H:["101","101","111","101","101"], R:["110","101","110","101","101"], F:["111","100","110","100","100"],
    P:["110","101","110","100","100"], S:["011","100","010","001","110"], M:["10001","11011","10101","10001","10001"]};
  const textW = s => [...s].reduce((w, ch) => w + (FONT[ch] ? FONT[ch][0].length + 1 : 0), -1);
  function text(s, x, y, c){
    [...s].forEach(ch => { const g = FONT[ch] || []; g.forEach((row, r) => [...row].forEach((b, j) => { if (b === "1") P(x + j, y + r, 1, 1, c); })); x += (g[0] || "").length + 1; });
  }
  const hash = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

  /* ---------- the moves (hand spots relative to the middle of the table top) ---------- */
  const Ld = [-20, -1], Ld2 = [-24, -2], Rd = [20, -1], Rd2 = [24, -2], Rm = [3, -1], Rm2 = [-1, -1], Lm = [-3, -1],
        Rear = [8, -21], Lup = [-15, -39], Rup = [14, -39], Lmid = [-14, -27], Rmid = [13, -27], Rpt = [9, -44], Rpt2 = [17, -36];
  const MOVES = {
    groove:  [{l:Ld, r:Rd, n:0}, {l:Ld, r:Rd, n:1}],
    scratch: [{l:Ld, r:Rm, n:0, s:1}, {l:Ld2, r:Rm, n:1, s:-1}, {l:Ld, r:Rm2, n:0, s:1}, {l:Ld2, r:Rm2, n:1, s:-1}],
    listen:  [{l:Ld, r:Rear, n:0}, {l:Ld, r:Rear, n:1}, {l:Ld2, r:Rear, n:0, s:-1}, {l:Ld, r:Rear, n:1}],
    fader:   [{l:Lm, r:Rd, n:0}, {l:Lm, r:Rd2, n:1, s:-1}],
    hands:   [{l:Lup, r:Rup, n:0}, {l:Lmid, r:Rmid, n:1}],
    point:   [{l:Ld, r:Rpt, n:0}, {l:Ld, r:Rpt2, n:1}],
  };
  // easter-egg moves: the right hand becomes a bigger sprite (h) so the gesture reads
  const Rhorn = [13, -41], Rhorn2 = [15, -38], Rfront = [7, -15], Rok = [10, -27];
  Object.assign(MOVES, {
    horns:    [{l:Ld, r:Rhorn, h:"horns", n:0}, {l:Ld2, r:Rhorn2, h:"horns", n:1, s:-1}],
    pointyou: [{l:Ld, r:Rfront, h:"point", n:0}, {l:Ld, r:Rfront, h:"point", n:1, push:1}],
    okay:     [{l:Ld, r:Rok, h:"okay", n:0}, {l:Ld, r:Rok, h:"okay", n:1}],
  });
  // hand sprites, anchored at their middle ("x" skin, "o" fingertip shine)
  const HANDS = {
    horns: ["x...x", "x...x", "xxxxx", "xxxxx", "xxxxx", ".xxx."],
    point: [".xxx.", "xxxxx", "xxoxx", "xxxxx", ".xxx."],
    okay:  ["...xxx", "...xxx", ".xxxxx", "x.xxxx", ".xxxx.", "..xx.."],
  };
  function sprite(name, x, y, skin){
    const g = HANDS[name], w = g[0].length, h = g.length;
    g.forEach((row, r) => [...row].forEach((b, j) => {
      if (b !== ".") P(x - (w >> 1) + j, y - (h >> 1) + r, 1, 1, b === "o" ? "#fff2e0" : skin);
    }));
  }

  /* ---------- easter eggs: a band, its moves and its scene ----------
     To add a band: one more entry. moves are names in MOVES, scene a name in SCENES. */
  const EGGS = [
    {band: /\bmetallica\b/i, moves: ["horns", "pointyou", "okay"], scene: "graveyard"},
  ];
  let egg = null, eggSong = "", eggInspired = "";
  let trip = "", tripSaid = "", scarf = null;           // the country the DJ is in (explore pick, or the artist's)
  const eggFor = artist => EGGS.find(e => e.band.test(artist || "")) || null;

  const IDLE = {l:Ld, r:Rm, n:0};
  // slow songs get calm moves, fast ones get the party moves
  const ROUTINE = bpm => bpm && bpm < 96 ? ["groove", "listen", "groove", "fader"]
    : bpm >= 124 ? ["scratch", "hands", "groove", "point", "scratch", "hands", "listen", "fader"]
    : ["groove", "scratch", "listen", "point", "groove", "fader"];
  function routine(){
    const base = ROUTINE(lastBpm);
    if (!egg) return base;
    const out = [];
    base.forEach((m, i) => out.push(egg.moves[i % egg.moves.length], m));
    return out;
  }
  const frame = (st, live) => {
    if (!live) return IDLE;
    const r = routine(), move = MOVES[r[Math.floor((st >> 1) / 8) % r.length]];
    return move[st % move.length];
  };

  /* ---------- the scene ---------- */
  function size(){
    const vw = innerWidth, vh = innerHeight;
    SC = Math.max(2, Math.floor(Math.min(vh / 92, vw / 100)));
    W = Math.ceil(vw / SC); H = Math.ceil(vh / SC);
    cv.width = W; cv.height = H; cv.style.width = W * SC + "px"; cv.style.height = H * SC + "px";
    root.style.setProperty("--sc", SC + "px");
    barKey = "";
    root.querySelectorAll(".djc canvas,#djmsgc,.djlogo canvas").forEach(c => c._key = "");
  }

  /* ---------- any text in bits ---------- */
  // drawn small with the system font, then cut to solid pixels (any letter works) with a dark bit shadow
  function bits(c, pieces, k){
    const key = JSON.stringify(pieces) + k;
    if (c._key === key) return;
    c._key = key;
    const g = c.getContext("2d"), fontOf = px => `bold ${px}px sans-serif`;
    let w = 2, big = 0;
    pieces.forEach(([t, px]) => { g.font = fontOf(px); w += Math.ceil(g.measureText(t).width); big = Math.max(big, px); });
    const h = Math.ceil(big * 1.25) + 2, base = Math.ceil(big * 1.02) + 1;
    c.width = w + 1; c.height = h;
    let x = 1;
    pieces.forEach(([t, px, color]) => { g.font = fontOf(px); g.fillStyle = color; g.fillText(t, x, base); x += Math.ceil(g.measureText(t).width); });
    const W2 = c.width, im = g.getImageData(0, 0, W2, h), d = im.data, out = g.createImageData(W2, h), o = out.data;
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 130){ o[i] = d[i] * 255 / d[i + 3]; o[i + 1] = d[i + 1] * 255 / d[i + 3]; o[i + 2] = d[i + 2] * 255 / d[i + 3]; o[i + 3] = 255; }
    for (let y = h - 1; y > 0; y--) for (let x2 = W2 - 1; x2 > 0; x2--){        // shadow one bit down-right
      const i = (y * W2 + x2) * 4, j = ((y - 1) * W2 + x2 - 1) * 4;
      if (!o[i + 3] && d[j + 3] > 130){ o[i] = 10; o[i + 1] = 8; o[i + 2] = 16; o[i + 3] = 230; }
    }
    g.putImageData(out, 0, 0);
    c.style.width = W2 * k + "px"; c.style.height = h * k + "px";
  }

  /* ---------- the banner: song and band rolling right to left, in bits ---------- */
  // the text is drawn small and then cut to solid pixels, so any letter (ñ, á, 日本) comes out as bits
  function banner(title, artist){
    const msg = artist ? `${title}  ·  ${artist}` : title;
    const key = msg + "|" + SC + "|" + col.a1 + col.a3;
    if (key === barKey) return;
    barKey = key;
    const h = 16, font = "bold 12px sans-serif";
    tctx.font = font;
    const tw = Math.ceil(tctx.measureText(msg).width) + 4, dot = 9, w = tw + dot * 2;
    tx.width = w; tx.height = h;
    tctx.font = font; tctx.textBaseline = "alphabetic"; tctx.clearRect(0, 0, w, h);
    tctx.fillStyle = "#fff"; tctx.fillText(msg, dot + 2, 13);
    const img = tctx.getImageData(0, 0, w, h), d = img.data;
    for (let i = 0; i < d.length; i += 4){
      const on = d[i + 3] > 130;
      d[i] = on ? 255 : 0; d[i + 1] = on ? 255 : 0; d[i + 2] = on ? 255 : 0; d[i + 3] = on ? 255 : 0;
    }
    // a dark shadow one bit down-right, so the letters stand out over the stars
    const out = tctx.createImageData(w, h), o = out.data;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++){
      const i = (y * w + x) * 4, sh = x > 0 && y > 0 && d[((y - 1) * w + x - 1) * 4 + 3];
      if (d[i + 3]){ o[i] = o[i + 1] = o[i + 2] = 255; o[i + 3] = 255; }
      else if (sh){ o[i] = 10; o[i + 1] = 8; o[i + 2] = 16; o[i + 3] = 230; }
    }
    tctx.putImageData(out, 0, 0);
    tctx.fillStyle = col.a1; tctx.fillRect(2, 7, 3, 3); tctx.fillRect(w - 5, 7, 3, 3);   // a bit on each end
    tx.style.width = w * SC + "px"; tx.style.height = h * SC + "px";
    const travel = Math.ceil(innerWidth / SC) + w;                     // in bits
    tx.style.setProperty("--steps", travel);
    tx.style.setProperty("--dur", (travel / 24).toFixed(1) + "s");    // about 24 bits a second
    tx.style.animation = "none"; void tx.offsetWidth; tx.style.animation = "";   // start again from the right
  }

  function draw(live){
    const half = step, beat = step >> 1, onBeat = live && (step & 1) === 0;
    const f = frame(half, live);
    const cx = W >> 1, floorY = Math.min(H - 6, Math.round(H * .5 + 38)), top = floorY - 22;

    let front = null;                       // a scene can hand back something to draw in front of the DJ
    if (egg && SCENES[egg.scene]) front = SCENES[egg.scene](cx, floorY, top, live, beat, onBeat);
    else if (trip && window.VDWorld && VDWorld.has(trip))      // the DJ travels to the song's country
      VDWorld.draw(trip, {P, line, hash, W, H, ctx: cx2}, {floorY, beat, live, onBeat,
        under: Math.ceil((Math.max(innerHeight * .03, 14) + SC * 18) / SC) + 2});
    else room(cx, floorY, top, live, beat, onBeat);
    dj(f, cx, floorY, top, live, beat, onBeat);
    if (typeof front === "function") front();
  }

  function room(cx, floorY, top, live, beat, onBeat){
    P(0, 0, W, H, "#07070b");
    // lights on the back wall: they blink to the beat
    const n = Math.round(W * (floorY - 4) / 70);
    for (let i = 0; i < n; i++){
      const x = Math.floor(hash(i, 7) * W), y = Math.floor(hash(i, 3) * (floorY - 30));
      const lit = live && hash(i, beat) < .22;
      P(x, y, 1, 1, lit ? [col.a1, col.a2, col.a3][i % 3] : "rgba(255,255,255,.08)");
    }
    // soft glow behind the DJ, it breathes with the beat
    const gy = top - 12, gr = 50 + (onBeat ? 3 : 0);
    for (let b = 3; b >= 1; b--){
      const r = gr * b / 3; cx2.globalAlpha = (live ? .09 : .05) * (4 - b);
      for (let y = Math.max(0, Math.ceil(gy - r)); y < Math.min(floorY, gy + r); y++){
        const w = Math.round(Math.sqrt(r * r - (y - gy) * (y - gy)) * 1.25); P(cx - w, y, 2 * w + 1, 1, col.a2);
      }
    }
    cx2.globalAlpha = 1;
    // dance floor
    for (let y = floorY, r = 0; y < H; y += 3, r++)
      for (let x = (r & 1) * 4 - 4, c = 0; x < W; x += 8, c++){
        const lit = live && hash(c * 31 + r, beat) < .12;
        P(x, y, 7, 2, lit ? col.a2d : (c + r) & 1 ? "#121119" : "#0d0c13");
      }
    // speakers, the cones kick on the beat
    [[cx - 54, 1], [cx + 42, -1]].forEach(([sx]) => {
      P(sx, floorY - 28, 13, 28, "#141219"); P(sx, floorY - 28, 13, 1, col.a2dd);
      const k = onBeat ? 1 : 0;
      P(sx + 4 - k, floorY - 24 - k, 5 + 2 * k, 5 + 2 * k, "#2b2834"); P(sx + 5, floorY - 23, 3, 3, col.a1d);
      P(sx + 3 - k, floorY - 15 - k, 7 + 2 * k, 7 + 2 * k, "#2b2834"); P(sx + 5, floorY - 13, 3, 3, onBeat ? col.a1 : col.a1d);
    });

  }

  function dj(f, cx, floorY, top, live, beat, onBeat){
    const gl = root.classList.contains("gloom");
    const skin = gl ? "#a3a89f" : "#c98b5f", neck = gl ? "#8d9289" : "#b97a50", hair = gl ? "#0b0b0d" : "#24180f";
    const mouth = gl ? (onBeat ? "#4a4d48" : "#5c605a") : (onBeat ? "#7a3f2a" : "#8e5236");
    const booth = gl ? "#101013" : "#18161f", boothTop = gl ? "#1d1d22" : "#2a2733";
    // the DJ (body first: the table covers the waist)
    const hy = top - 28 + (f.n || 0);
    P(cx - 8, top - 14, 17, 17, col.a2);                    // shirt
    P(cx - 8, top - 14, 17, 1, col.a3d);
    P(cx - 1, top - 10, 3, 3, col.a3);                      // a tiny badge on the shirt
    P(cx - 2, top - 16, 5, 2, neck);                        // neck
    scarf = !egg && trip && window.VDWorld ? VDWorld.colors(trip) : null;
    P(cx - 5, hy, 11, 11, skin);                            // head
    P(cx - 5, hy, 11, 3, hair); P(cx - 5, hy + 3, 1, 2, hair); P(cx + 5, hy + 3, 1, 2, hair);   // hair
    P(cx - 4, hy + 4, 4, 2, "#0b0b0f"); P(cx + 1, hy + 4, 4, 2, "#0b0b0f"); P(cx, hy + 4, 1, 1, "#0b0b0f");     // shades
    P(cx - 3, hy + 4, 1, 1, col.a3);                        // glint
    P(cx - 1, hy + 8, 3, 1, mouth);                         // mouth
    P(cx - 4, hy - 1, 9, 1, col.a1); P(cx - 5, hy, 1, 2, col.a1); P(cx + 5, hy, 1, 2, col.a1);   // headphones band
    P(cx - 7, hy + 3, 2, 5, col.a1d); P(cx + 6, hy + 3, 2, 5, col.a1d);                           // ear cups
    if (scarf && scarf.length){                             // a fan's scarf in the country's colors
      for (let r = 0; r < 3; r++) P(cx - 6, top - 16 + r, 13, 1, scarf[r % scarf.length]);
      for (let r = 0; r < 11; r++){                          // the end hanging down the chest, swinging a bit
        const x = cx + 2 + (r >> 2) + (live && onBeat && r > 6 ? 1 : 0);
        P(x, top - 13 + r, 3, 1, scarf[(r >> 1) % scarf.length]);
      }
      P(cx + 4, top - 2, 1, 1, scarf[0]); P(cx + 6, top - 2, 1, 1, scarf[0]);               // fringe
    }

    // the booth with two turntables and the mixer
    P(cx - 34, top, 69, floorY - top, booth);
    P(cx - 34, top, 69, 3, boothTop); P(cx - 34, top + 3, 69, 1, col.a2d);
    if (gl){                                                // cracks, and two candles that flicker
      line(cx - 30, top + 6, cx - 26, top + 12, 1, "#1c1c21"); line(cx + 24, top + 14, cx + 29, top + 9, 1, "#1c1c21");
      [cx - 33, cx + 31].forEach((x, i) => {
        P(x, top - 5, 2, 5, "#7d7a70");
        const fl = live ? hash(i, step) : .5;
        P(x, top - 7 - (fl > .6 ? 1 : 0), 2, 2, fl > .3 ? "#d8b25a" : "#b78a3c"); P(x + (fl > .5 ? 1 : 0), top - 8 - (fl > .6 ? 1 : 0), 1, 1, "#f1dc9a");
      });
    }
    text("ISMAVIBE", cx - (textW("ISMAVIBE") >> 1), top + 8, live ? col.a1 : col.a1d);
    for (let i = 0; i < 11; i++) P(cx - 30 + i * 6, floorY - 4, 4, 1, live && (i + beat) % 3 === 0 ? col.a3 : "#2b2834");
    const ring = [[-8, 0], [-6, -1], [0, -1], [6, -1], [8, 0], [6, 1], [0, 1], [-6, 1]];
    [-20, 20].forEach(dx => {
      const x = cx + dx;
      P(x - 11, top - 1, 23, 4, "#26232e");
      P(x - 8, top - 1, 17, 1, "#050507"); P(x - 10, top, 21, 1, "#050507"); P(x - 8, top + 1, 17, 1, "#050507");
      P(x - 1, top, 3, 1, col.a1);
      const [rx, ry] = ring[(spin + (dx > 0 ? 3 : 0)) & 7];
      P(x + rx, top + ry, 1, 1, "#6d6a78");
    });
    P(cx - 6, top - 2, 13, 4, "#3a3646");
    for (let i = 0; i < 4; i++) P(cx - 4 + i * 3, top - 2, 2, 1, live && hash(i, step) < .6 ? (i === 3 ? col.a1 : col.a3) : "#555161");

    // arms on top of everything
    [[-1, f.l, [cx - 8, top - 12]], [1, f.r, [cx + 8, top - 12]]].forEach(([side, h, sh]) => {
      const hx = cx + h[0], hyy = top + h[1] + (h === Rear ? f.n || 0 : 0);
      const ex = (sh[0] + hx) / 2 + side * (h[1] < -20 ? 4 : 3), ey = (sh[1] + hyy) / 2 + (h[1] < -20 ? 0 : 2);
      line(sh[0], sh[1], ex, ey, 3, col.a2);
      line(ex, ey, hx, hyy, 2, skin);
      if (side === 1 && f.h){
        sprite(f.h, hx, hyy, skin);
        if (f.push) [[-4, 0], [4, 0], [0, -4], [0, 4]].forEach(([dx, dy]) => P(hx + dx, hyy + dy, 1, 1, col.a3));   // a little "pow" when pointing
      } else P(hx - 1, hyy - 1, 3, 3, skin);
    });
  }

  /* ---------- easter-egg scenes ---------- */
  const SCENES = {
    // an original night graveyard: big moon, bats, fog, a few tombstones, a dead tree,
    // and LATCHDRIFT's own tombstone with a hand coming out to the beat
    graveyard(cx, floorY, top, live, beat, onBeat){
      for (let y = 0; y < H; y += 3) { const v = 6 + y / 9 | 0; P(0, y, W, 3, `rgb(${v},${v + 1},${v + 2})`); }   // near-black sky
      for (let i = 0, n = W * floorY / 220 | 0; i < n; i++){                                                  // a few dim stars
        const x = hash(i, 11) * W | 0, y = hash(i, 5) * (floorY - 30) | 0;
        P(x, y, 1, 1, live && hash(i, beat) < .08 ? "rgba(220,224,220,.7)" : "rgba(200,204,200,.22)");
      }
      const mx = Math.round(W * .78), my = Math.round(floorY * .25), mr = 10;                                 // a pale moon
      for (let y = -mr; y <= mr; y++){ const w = Math.round(Math.sqrt(mr * mr - y * y)); P(mx - w, my + y, 2 * w + 1, 1, "#8d8f8a"); }
      [[-3, -2, 2], [4, 3, 2], [-1, 5, 1]].forEach(([x, y, r]) => P(mx + x - r, my + y - r, 2 * r, 2 * r, "#7a7c77"));
      const drift = live ? beat : 0;                                                                         // clouds crossing it
      [[0, -2, 30], [22, 4, 26], [48, -6, 22]].forEach(([o, dy, w]) => {
        const x = ((o + drift) % (W + 60)) - 30 + (mx - W * .5 | 0);
        P(x, my + dy, w, 2, "#121316"); P(x + 4, my + dy - 1, w - 8, 1, "#121316");
      });
      for (let b = 0; b < 3; b++){                                                                            // bats
        const x = W - ((beat * 2 + b * 47) % (W + 20)) + 10, y = Math.round(floorY * (.15 + b * .1) + Math.sin(beat + b) * 2);
        const up = live ? (beat + b) & 1 : 0;
        P(x, y, 1, 1, "#000");
        P(x - 2, y + (up ? -1 : 1), 2, 1, "#000"); P(x + 1, y + (up ? -1 : 1), 2, 1, "#000");
      }
      const hill = x => floorY - 8 - Math.round(3 * Math.sin(x / 19) + 2 * Math.sin(x / 7 + 1));
      for (let x = 0; x < W; x++){ const hy = hill(x); P(x, hy, 1, H - hy, x % 11 === 0 ? "#0e0e11" : "#0b0b0d"); }
      const tx = Math.round(W * .9), ty = hill(tx) + 2;                                                       // dead tree
      line(tx, ty, tx, ty - 28, 3, "#050506"); line(tx, ty - 15, tx - 10, ty - 25, 2, "#050506");
      line(tx, ty - 21, tx + 8, ty - 31, 2, "#050506"); line(tx - 6, ty - 20, tx - 9, ty - 29, 1, "#050506");

      // the stones: scattered over the hill, all different (rounded, square, slanted, broken)
      const stone = (x, y, w, h, kind, far) => {
        const c = far ? "#24252a" : "#34353b", hi = far ? "#2c2d33" : "#43444b", dk = far ? "#1b1c20" : "#26272c";
        const yy = kind === 2 ? y + 1 : y;
        P(x, yy + 2, w, h - 2, c); P(x + 1, yy, w - 2, 2, kind === 1 ? "transparent" : c);
        if (kind === 1) P(x, yy, w, 2, c);                                                               // square top
        if (kind === 3){ P(x + w - 3, yy, 3, 3, "#0b0b0d"); P(x + w - 2, yy + 3, 2, 1, "#0b0b0d"); }   // broken corner
        P(x + 1, yy + 2, 1, h - 3, hi); P(x + 2, yy + 4, w - 4, 1, dk);
        if (kind === 2) P(x + w - 1, yy + 1, 1, h - 1, dk);                                             // slanted
      };
      const stones = [];
      for (let i = 0, n = Math.max(6, W / 13 | 0); i < n; i++){
        const x = Math.round((i + .3 + hash(i, 21) * .5) * W / n), far = hash(i, 9) < .45;
        const w = far ? 6 + (hash(i, 3) * 4 | 0) : 8 + (hash(i, 4) * 7 | 0), h = far ? 6 + (hash(i, 6) * 4 | 0) : 9 + (hash(i, 7) * 7 | 0);
        stones.push([x - (w >> 1), hill(x) - h + (far ? -2 : 2), w, h, hash(i, 13) * 4 | 0, far]);
      }
      stones.sort((a, b) => b[5] - a[5]).forEach(st => stone(...st));     // far ones first

      // LATCHDRIFT's own stone: same grey, name carved small in two lines; left of the booth, or left on narrow screens
      const sw = 25, sh = 19, wide = W >= 150;
      const sx = wide ? Math.max(15, cx - 34 - sw - 4) : 15;          // room on its left for the hand
      const sy = wide ? hill(sx + 12) - sh + 3 : Math.min(H - sh - 14, floorY + 8);
      stone(sx, sy, sw, sh, 0, false);
      text("LATCH", sx + 3, sy + 4, "#22232a"); text("DRIFT", sx + 3, sy + 11, "#22232a");
      if (live && onBeat){ cx2.globalAlpha = .35; text("LATCH", sx + 3, sy + 4, col.a1); text("DRIFT", sx + 3, sy + 11, col.a1); cx2.globalAlpha = 1; }   // a faint glow on the beat

      // the zombie hand: drawn bit by bit (outline, two greens, claws, a wound), out of a dirt mound
      // by the stone's left side, in front of everything; it opens, claws, clenches and throws horns to the beat
      const hx = sx - 12, gy = sy + sh + 2;                              // on the stone's left, away from the DJ
      const ZC = {o: "#121a14", d: "#2d4a36", g: "#4c7c5c", l: "#78a785", r: "#6e1d20", s: "#2e2b34", t: "#423e4a"};
      const ZH = {
        open:  ["..o.o.o....", ".odododo...", ".olololo.o.", ".olololoolo", ".oggggggglo", ".ogggggggo.", "..ogggggo..", "..oggdggo..", "...ogggo..."],
        claw:  ["...........", "..o.o.o....", ".odododo...", ".olololo.o.", ".ogggggoolo", ".ogggggggo.", "..ogggggo..", "..ogggggo..", "...ogggo..."],
        fist:  ["...........", "...........", "...........", "..ooooo....", ".olllllooo.", ".ogdgdgglo.", ".ogggggggo.", "..ogggggo..", "...ogggo..."],
        horns: [".o.....o...", "olo...olo..", "olo...olo..", "olooooolo..", "ogddddggoo.", "ogggggggglo", ".ogggggggo.", "..ogggggo..", "...ogggo..."],
      };
      const POSES = ["open", "claw", "fist", "horns"];
      const pose = live ? POSES[beat & 3] : "claw";
      const front = () => {
        const arm = live ? (onBeat ? 9 : 7) : 2;                    // the forearm rises a little on each beat
        const g = ZH[pose], x0 = hx, top0 = gy - arm - g.length;
        const put = (row, y) => [...row].forEach((ch, c) => { if (ch !== ".") P(x0 + c, y, 1, 1, ZC[ch]); });
        g.forEach((row, r) => put(row, top0 + r));
        for (let r = 0; r < arm; r++){
          const y = top0 + g.length + r;
          put(r === 2 ? "...ogrgo..." : r >= arm - 3 ? "..otssst.." : r % 3 === 1 ? "...oglgo..." : "...ogggo...", y);   // forearm, wound, torn sleeve
        }
        // the dirt mound it comes out of
        P(x0 - 1, gy - 2, 13, 2, "#3b2a1f"); P(x0 + 1, gy - 3, 9, 1, "#4a3527"); P(x0 - 3, gy, 17, 2, "#2c2018");
        P(x0 + 2, gy - 3, 2, 1, "#5a4231"); P(x0 + 8, gy - 2, 2, 1, "#5a4231");
      };
      // thick fog rolling along the ground
      cx2.globalAlpha = .14;
      for (let i = 0; i < 8; i++){ const fx = ((i * 41 + (live ? beat * 2 : 0)) % (W + 70)) - 50; P(fx, floorY - 10 + (i % 4) * 4, 40 + (i % 3) * 16, 3, "#9a9ea0"); }
      cx2.globalAlpha = 1;
      return front;
    },
  };

  /* ---------- the beat clock ---------- */
  function loop(){
    if (!on) return;
    const s = song();
    if (!s.playing){ timer = null; draw(false); return; }   // music stopped: the DJ stands still
    step++;
    const f = frame(step, true);
    spin = (spin + ((f && f.s) || 2) + 8) & 7;
    draw(true);
    const ms = 30000 / (lastBpm || 100);                  // half a beat
    nextAt = Math.max(nextAt + ms, performance.now() + ms * .5);
    timer = setTimeout(loop, nextAt - performance.now());
  }
  function kick(){ if (!timer && on){ nextAt = performance.now(); loop(); } }

  let sayText = "", sayUntil = 0, sayQ = [];
  // messages wait their turn: each one shows 4.5 s, with 2.5 s of quiet before the next
  const sayLater = text => sayQ.push(text);
  const T = m => (window.t ? window.t(m) : m);
  function corner(s){
    const big = Math.max(2, Math.round(SC * .45)), small = Math.max(2, Math.round(SC * .25));
    const [hm, ap] = clock();
    bits($("#djt"), [[hm, 16, "#fff"], [" " + ap, 8, col.a3 || "#cfc4ff"]], big);
    bits($("#djcity"), [[place(), 12, "rgb(200,198,210)"]], small);
    const bk = s.title ? `${s.bpm ? (s.est ? "~" : "") + s.bpm : "—"} BPM${s.key ? " · " + (s.est ? "~" : "") + s.key : ""}` : "";
    $("#djbk").hidden = !bk;
    if (bk) bits($("#djbk"), [[bk, 12, col.a3 || "#cfc4ff"]], small);
  }
  // IsmaVibe's logo in bits: the record icon in the theme's colors, and the name
  function logo(){
    const k = Math.max(2, Math.round(SC * .3)), c = $("#djico"), key = col.a1 + col.a2 + k;
    if (c._key !== key){
      c._key = key;
      const n = 24, g = c.getContext("2d"), m = (n - 1) / 2;
      const [p1, p2] = [col.a1, col.a2].map(v => v.match(/\d+/g).map(Number));
      c.width = c.height = n; g.clearRect(0, 0, n, n);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++){
        const dx = Math.max(0, Math.abs(x - m) - (m - 5)), dy = Math.max(0, Math.abs(y - m) - (m - 5));
        if (dx * dx + dy * dy > 26) continue;                        // rounded corners
        const r = Math.hypot(x - m, y - m), t = (x + y) / (2 * n - 2);
        let col2 = "#0b0b10";
        if (r >= 7.1 && r < 9) col2 = `rgb(${p1.map((v, i) => Math.round(v + (p2[i] - v) * t)).join(",")})`;
        else if (r >= 3.7 && r < 4.8) col2 = "#2a2a35";
        else if (r < 1.9) col2 = `rgb(${p1.join(",")})`;
        g.fillStyle = col2; g.fillRect(x, y, 1, 1);
      }
    }
    c.style.width = c.style.height = 24 * k + "px";
    const ed = document.querySelector(".logo .ed"), t = Math.max(2, Math.round(SC * .25));
    bits($("#djword"), [["Isma", 13, "#fff"], ["Vibe", 13, col.a1]], t);
    $("#djby").hidden = innerWidth < 640;                              // phones: icon and name only, so it doesn't hit the clock
    bits($("#djby"), [[(ed ? ed.textContent + " · " : "") + "by latchdrift", 11, "rgb(170,168,182)"]], t);
  }
  function tick(){            // once a second: clock, song data, colors
    if (!on) return;
    const s = song();
    corner(s); logo();
    const say = Date.now() < sayUntil ? sayText : (s.title ? "" : T("Pon una canción y el DJ sigue con esa vibra"));
    $("#djmsg").hidden = !say;
    if (say){
      const c = $("#djmsgc"); let k = Math.max(2, Math.round(SC * .4));
      bits(c, [[say, 12, "#fff"]], k);
      while (k > 1 && c.width * k > innerWidth * .86) k--;           // narrow phones: smaller bits so it fits
      c.style.width = c.width * k + "px"; c.style.height = c.height * k + "px";
    }
    $("#djbar").hidden = !s.title;
    if (s.title) banner(s.title, s.artist);
    root.classList.toggle("still", !s.playing);
    if (s.bpm) lastBpm = s.bpm;
    const e = eggFor(s.artist);
    // where's the DJ? the country picked in "explore", else the playing artist's country
    const picked = typeof country !== "undefined" ? country : "";
    const here = picked || ((sg().current || {}).country) || "";
    if (here !== trip){
      trip = here; draw(s.playing);
      if (trip && trip !== tripSaid && window.VDWorld && VDWorld.has(trip)){
        tripSaid = trip;
        let name = trip;
        try { name = new Intl.DisplayNames([window.VDLANG || "es"], {type: "region"}).of(trip) || trip; } catch(err){}
        sayLater(window.VDLANG === "en" ? `The DJ is now in ${name}` : `El DJ ahora está en ${name}`);
      }
    }
    // easter egg: each new song of the band gets its own announcement, in bits
    if (e && s.title && s.title !== eggSong){
      eggSong = s.title;
      const t = s.title.length > 42 ? s.title.slice(0, 40) + "…" : s.title;
      const msg = window.VDLANG === "en" ? `The DJ is now in ${t} mode` : `El DJ ahora está en modo ${t}`;
      sayLater(msg);
    }
    // around 30% into the song, the DJ lets you know it's inspiring him
    if (e && s.playing && eggSong && eggInspired !== eggSong){
      const st0 = st(), dur = st0 && st0.duration;
      const pos = typeof posBase !== "undefined" && typeof posAt !== "undefined" ? posBase + (performance.now() - posAt) / 1000 : 0;
      if (dur > 20 && pos >= dur * .3 && pos < dur * .9){
        eggInspired = eggSong;
        const msg = window.VDLANG === "en" ? "The DJ feels inspired by this one" : "El DJ se siente inspirado con este tema";
        sayLater(msg);
      }
    }
    if (!e && eggSong){ eggSong = ""; sayQ = []; }
    if (sayQ.length && Date.now() >= sayUntil + 2500){ sayText = sayQ.shift(); sayUntil = Date.now() + 4500; }
    if (e !== egg){
      egg = e; step = 0;
      root.classList.toggle("gloom", !!(egg && egg.scene === "graveyard"));
      readColors(); barKey = ""; draw(s.playing);
    }
    if (tick.n++ % 3 === 0) readColors();
    if (s.playing !== lastPlaying){ lastPlaying = s.playing; if (s.playing) kick(); else draw(false); }
    tickT = setTimeout(tick, 1000);
  }
  tick.n = 0;

  /* ---------- in and out ---------- */
  async function trustTheDJ(){
    // "I'm feeling lucky": the DJ picks every next song, staying in the vibe of the first one
    const s = st();
    prev = {mode: s && s.autodj ? s.autodj.mode : null, filter: flt()};
    try {
      if (prev.mode !== "always"){ const a = await api("/api/autodj", {mode: "always"}); if (window.renderAdj) renderAdj(a); }
      if (prev.filter !== "keep" && window.setFilter) setFilter("keep", true);
    } catch(e){}
  }
  async function giveBack(){
    if (!prev) return;
    const p = prev; prev = null;
    try {
      if (p.mode && p.mode !== "always"){ const a = await api("/api/autodj", {mode: p.mode}); if (window.renderAdj) renderAdj(a); }
      if (p.filter !== "keep" && window.setFilter) setFilter(p.filter, true);
    } catch(e){}
  }

  function open(){
    if (on) return;
    on = true; lastPlaying = null; step = 0; barKey = "";
    readColors(); size();
    document.documentElement.classList.add("djon");
    root.classList.add("on");
    const s = song(); if (s.bpm) lastBpm = s.bpm;
    if (st() && st().title){ sayText = T("El DJ toma el control: sigue la vibra de lo que suena"); sayUntil = Date.now() + 3500; }
    draw(false); tick();
    trustTheDJ();
    if (window.wake) wake();
    if (document.body.classList.contains("kb")) $("#djx").focus();
  }
  function close(){
    if (!on) return false;
    on = false; clearTimeout(timer); clearTimeout(tickT); timer = null;
    root.classList.remove("on");
    document.documentElement.classList.remove("djon");
    giveBack();
    if (window.toast) toast("⚡ Saliste del Modo DJ");
    const b = $("#djbtn"); if (b) b.focus({preventScroll: true});
    return true;
  }

  $("#djx").onclick = close;
  addEventListener("resize", () => { if (on){ size(); draw(lastPlaying); } });
  document.addEventListener("visibilitychange", () => {
    if (!on) return;
    if (document.hidden){ clearTimeout(timer); timer = null; } else { lastPlaying = null; }
  });
  const btn = $("#djbtn"); if (btn) btn.onclick = open;

  window.VDDJ = {open, close, isOpen: () => on, el: root};
})();
