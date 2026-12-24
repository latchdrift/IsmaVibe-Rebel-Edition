/* IsmaVibe · Estilos (cómo se acomodan los discos)
   ---------------------------------------------------------------
   orbit  Original: el tocadiscos al centro y los discos alrededor
          (más cerca = mejor vibra). It is the page's own geom().
   row    Fila: tocadiscos más grande y los discos en una fila abajo,
          el mejor a la izquierda (two rows on narrow screens).
   list   Lista: los discos en columna a la derecha, el mejor arriba;
          the vibe ring moves to the end of each row.
   The choice is kept per screen (localStorage "vdLayout").

   Load after vd-menu.js. Uses from the page: $, geom, satBox, toast.
   The page's layout() calls VDEstilos.layout() when this file is
   loaded (lyrics mode keeps its own layout). */
(() => {
  const NAMES = {orbit: "Estilo original", row: "Estilo fila", list: "Estilo lista"};
  let LAY = "orbit";
  try { LAY = localStorage.getItem("vdLayout") || "orbit"; } catch(e){}
  if (!NAMES[LAY]) LAY = "orbit";

  function geomRow(n){
    const st = $("#stage"), W = st.clientWidth, H = st.clientHeight, gap = 12;
    let rows = 1, per = Math.max(n, 1);
    let sat = Math.min(170, (W - 8 - (per - 1) * gap) / (1.5 * per), H * 0.28);
    if (sat < 72 && n > 3){                       // narrow screen: two rows
      rows = 2; per = Math.ceil(n / 2);
      sat = Math.min(150, (W - 8 - (per - 1) * gap) / (1.5 * per), H * 0.2);
    }
    sat = Math.max(48, sat);
    const {label, bw, bh} = satBox(sat), rowsH = rows * bh + (rows - 1) * 8;
    const D = Math.max(110, Math.min(H - rowsH - 18, W * 0.62));
    const pts = [];
    for (let r = 0, i = 0; r < rows; r++){
      const k = Math.min(per, n - i), total = k * bw + (k - 1) * gap;
      const y = H - rowsH + r * (bh + 8) + bh / 2;
      for (let j = 0; j < k; j++, i++) pts.push([(W - total) / 2 + bw / 2 + j * (bw + gap), y]);
    }
    return {W, H, D, sat, label, pts, lx: (W - D) / 2, ly: Math.max(0, (H - rowsH - 12 - D) / 2)};
  }

  function geomList(n){
    const st = $("#stage"), W = st.clientWidth, H = st.clientHeight, gap = 8;
    // the column always goes on the right; on a narrow screen it simply takes more of the width
    const narrow = W < 700;
    const colW = narrow ? Math.max(190, W * 0.6) : Math.max(250, Math.min(480, W * 0.36));
    const cx = W - colW / 2 - 4, top = 0, avail = H, Wl = W - colW - 12;
    const D = Math.max(narrow ? 90 : 110, Math.min(H * 0.94, Wl * (narrow ? 0.96 : 0.88)));
    const lx = Math.max(0, (Wl - D) / 2), ly = (H - D) / 2;
    let sat = Math.min(100, (avail - (n - 1) * gap) / Math.max(n, 1) - 14, colW * 0.3);
    sat = Math.max(26, sat);
    const rowH = sat + 14, total = n * rowH + (n - 1) * gap;     // 6 px padding + 1 px border, top and bottom
    const y0 = top + Math.max(0, (avail - total) / 2);
    const pts = [];
    for (let i = 0; i < n; i++) pts.push([cx, y0 + i * (rowH + gap) + rowH / 2]);
    return {W, H, D, sat, pts, lx, ly, list: true, rowW: colW, rowH};
  }

  function layout(){
    const sats = [...document.querySelectorAll(".sat")];
    $("#stage").classList.toggle("lay-list", LAY === "list");
    const g = LAY === "row" ? geomRow(sats.length) : LAY === "list" ? geomList(sats.length) : geom(sats.length);
    const lp = $("#lp");
    lp.style.width = lp.style.height = g.D + "px";
    lp.style.left = (g.lx ?? (g.W - g.D) / 2) + "px";
    lp.style.top = (g.ly ?? (g.H - g.D) / 2) + "px";
    sats.forEach((el, i) => {
      const [cx, cy] = g.pts[i];
      if (g.list){
        const bs = Math.max(30, Math.min(48, g.sat * 0.55));
        el.style.width = g.rowW + "px";
        el.style.left = cx - g.rowW / 2 + "px";
        el.style.top = cy - g.rowH / 2 + "px";
        el.style.setProperty("--sd", g.sat + "px");
        el.style.setProperty("--gap", Math.max(8, g.sat * 0.16) + "px");
        el.style.setProperty("--bs", bs + "px");
        el.style.setProperty("--rw", g.rowW + "px");
        el.style.setProperty("--bf", Math.max(10, bs * 0.34) + "px");
        el.style.setProperty("--ef", Math.max(10, g.sat * 0.13) + "px");
        el.style.setProperty("--tf", Math.max(12, Math.min(20, g.sat * 0.22)) + "px");
        el.style.setProperty("--af", Math.max(11, Math.min(16, g.sat * 0.17)) + "px");
        return;
      }
      // same sizes as the page's original layout()
      ["--sd", "--bs", "--rw"].forEach(v => el.style.removeProperty(v));
      el.style.width = g.sat + "px";
      el.style.left = cx - g.sat / 2 + "px";
      el.style.top = cy - (g.sat * 1.1 + g.label) / 2 + g.sat * 0.05 + "px";
      el.style.setProperty("--bf", Math.max(10, g.sat * 0.13) + "px");
      el.style.setProperty("--ef", Math.max(10, g.sat * 0.12) + "px");
      el.style.setProperty("--tf", Math.max(11, Math.min(20, g.sat * 0.115)) + "px");
      el.style.setProperty("--af", Math.max(10, Math.min(16, g.sat * 0.095)) + "px");
    });
  }

  function set(l, tell){
    if (!NAMES[l]) l = "orbit";
    LAY = l;
    try { localStorage.setItem("vdLayout", l); } catch(e){}
    document.querySelectorAll(".opt[data-lay]").forEach(b => b.classList.toggle("on", b.dataset.lay === l));
    window.layout();                              // the page's layout(): it keeps lyrics mode as it is
    if (tell) toast(NAMES[l]);
  }

  window.VDEstilos = {layout, set, current: () => LAY};
  VDMenu.wire("#temas", "#tempop", "lay", l => set(l, true), true);   // section "Estilos" of the Temas menu
  set(LAY, false);
})();
