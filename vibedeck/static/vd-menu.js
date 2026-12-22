/* VibeDeck · menús desplegables (los usan Estilos y Colores)
   ---------------------------------------------------------------
   Load after the page's main <script>. Uses from it: $, kbMode.
   A menu is a .pop element that opens under its header button.
   VDMenu.open("#tempop", button)  toggles it
   VDMenu.close(refocus)           closes any open menu, true if one was open
   VDMenu.isOpen()                 the open .pop element, or null
   The page's layer() returns VDMenu.isOpen() first, so the remote's
   arrows stay inside the menu, and vdBack() / Escape close it. */
(() => {
  let from = null;
  const isOpen = () => document.querySelector(".pop.on");

  function close(refocus){
    const open = isOpen();
    document.querySelectorAll(".pop.on").forEach(p => p.classList.remove("on"));
    document.querySelectorAll(".ib.tx.on").forEach(b => b.classList.remove("on"));
    if (open && refocus && kbMode && from) from.focus();
    return !!open;
  }

  function open(id, btn){
    const p = $(id);
    const was = p.classList.contains("on");
    close(false);
    if (was) return;                                  // second press on the same button closes it
    const r = btn.getBoundingClientRect();
    p.classList.add("on"); btn.classList.add("on");
    p.style.top = r.bottom + 8 + "px";
    p.style.maxHeight = Math.max(160, innerHeight - r.bottom - 16) + "px";   // scrolls on short screens
    p.style.left = Math.max(8, Math.min(r.right - p.offsetWidth, innerWidth - p.offsetWidth - 8)) + "px";
    from = btn;
    if (kbMode) (p.querySelector(".opt.on") || p.querySelector(".opt")).focus();
  }

  // a menu button: opens its menu; picking an option calls pick(value).
  // Several sections can share one menu (Temas: Estilos + Colores): each
  // one only answers to options with its own data attribute. keepOpen
  // leaves the menu open so both sections can be set in one go.
  function wire(btnSel, popSel, attr, pick, keepOpen){
    const btn = $(btnSel), pop = $(popSel);
    btn.onclick = e => { e.stopPropagation(); open(popSel, btn); };
    pop.addEventListener("click", e => {
      const b = e.target.closest(".opt");
      if (!b || b.dataset[attr] === undefined) return;
      pick(b.dataset[attr]);
      if (!keepOpen) close(true);
    });
  }

  document.addEventListener("click", e => { if (!e.target.closest(".pop")) close(false); });
  addEventListener("resize", () => close(false));

  window.VDMenu = {open, close, isOpen, wire};
})();
