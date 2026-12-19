// P6 Companion dashboard card: filter + model cards with slideshow, detail dialog and full-screen photo.
// Served by the integration (no resource needed). Card type: custom:p6-companion-card
//
//   type: custom:p6-companion-card
//   entity: sensor.p6_companion_auswahl     # or sensor.p6_companion_besuchte_models
//   attribute: karten                      # "models" for the visited list
//   filter: true                           # show the filter card as first cell
//   columns: 4                             # maximum number of columns
//   image_height: 420                      # photo area on the cards in px
(() => {
  const VERSION = "2.0.0";
  if (customElements.get("p6-companion-card")) return;
  // texts from texte.yaml (attribute "texte" of the sensors); neutral defaults until the first state arrives
  const TX = { "status.besucht": "Besucht", "status.besucht_am": "Besucht am" };

  const ROW_STYLE = "state-badge { display: none; } .info { margin-left: 0 !important; }";

  const CARD_CSS = `
    :host { display: block; }
    .grid { display: grid; gap: 8px; align-items: start; }
    .card, .filter { background: var(--ha-card-background, var(--card-background-color, #1c1c1c));
      border-radius: var(--ha-card-border-radius, 12px); border: var(--ha-card-border-width, 1px) solid
      var(--ha-card-border-color, var(--divider-color, #333)); box-shadow: var(--ha-card-box-shadow, none);
      color: var(--primary-text-color); overflow: hidden; }
    .filter { padding: 8px 8px 4px; }
    .filter h2 { font-size: 20px; font-weight: 400; margin: 4px 8px 8px; }
    .frow { display: flex; align-items: center; gap: 4px; min-height: 48px; }
    .fcell { flex: 1 1 0; min-width: 0; }
    .lock, .gap { flex: 0 0 40px; height: 40px; display: flex; align-items: center; justify-content: center;
      cursor: pointer; color: var(--secondary-text-color); border-radius: 50%; }
    .gap { cursor: default; }
    .lock.on { color: var(--warning-color, #ffc107); }
    .lock:hover { background: var(--secondary-background-color, rgba(127,127,127,.15)); }
    .hint { padding: 10px 14px 0; line-height: 1.4; }
    .text { padding: 4px 14px 0; line-height: 1.45; font-size: 14px; }
    .text h3 { font-size: 20px; font-weight: 500; margin: 8px 0 4px; }
    .text .where { color: var(--secondary-text-color); }
    .text .period, .text .present { margin-top: 4px; }
    table.pairs { width: 100%; table-layout: fixed; border-collapse: collapse; margin: 8px 0 4px; }
    table.pairs td { width: 50%; vertical-align: top; padding: 1px 6px 1px 0; overflow-wrap: anywhere; }
    .long, .vor { margin: 8px 0; }
    .tabu { margin-top: 8px; padding: 3px 8px; border-left: 3px solid #ff6b6b; color: #ff8a8a;
      background: rgba(255, 90, 90, .1); border-radius: 0 4px 4px 0; }
    .status { margin: 8px 0 4px; color: var(--secondary-text-color); }
    .warn { color: var(--warning-color, #ffc107); font-weight: 600; }
    code { background: var(--secondary-background-color, rgba(127,127,127,.2)); padding: 1px 4px; border-radius: 4px;
      font-size: 12px; color: var(--primary-text-color); }
    .controls { display: grid; grid-template-columns: 1fr 1fr; gap: 0 12px; padding: 4px 8px 8px; }
    .ctl { display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 0 6px; min-width: 0; }
    .ctl > span.l { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .ctl ha-icon { color: var(--state-icon-color, var(--secondary-text-color)); flex: 0 0 24px; }
    .ctl.on ha-icon { color: var(--state-active-color, var(--primary-color)); }
    .toggle { flex: 0 0 34px; height: 14px; border-radius: 7px; background: var(--switch-unchecked-track-color, #555);
      position: relative; cursor: pointer; }
    .toggle::after { content: ""; position: absolute; top: -3px; left: -2px; width: 20px; height: 20px; border-radius: 50%;
      background: var(--switch-unchecked-button-color, #bbb); transition: left .15s; box-shadow: 0 1px 2px rgba(0,0,0,.4); }
    .on .toggle { background: var(--switch-checked-track-color, rgba(3,169,244,.55)); }
    .on .toggle::after { left: 16px; background: var(--switch-checked-button-color, var(--primary-color)); }
    button.open { margin-left: auto; border: none; background: rgba(3,169,244,.15); color: var(--primary-color);
      font: inherit; font-weight: 500; padding: 6px 14px; border-radius: 16px; cursor: pointer; }
    .ctl.date > span.l { flex: 0 0 auto; }
    .ctl.date > ha-icon { display: none; }
    input[type=date] { background: transparent; color: var(--primary-text-color); border: none;
      border-bottom: 1px solid var(--divider-color, #555); font: inherit; color-scheme: dark light; min-width: 0; flex: 1 1 auto; max-width: 9.5em; }
    .hidden { display: none !important; }
    .ctl ha-icon.note { flex: 0 0 20px; --mdc-icon-size: 20px; color: var(--primary-color); }
    .comment { margin: 4px 0 8px; }
    .comment textarea { width: 100%; box-sizing: border-box; min-height: 5em; resize: vertical; font: inherit;
      color: var(--primary-text-color); background: var(--secondary-background-color, rgba(127,127,127,.15));
      border: 1px solid var(--divider-color, #555); border-radius: 6px; padding: 6px 8px; }
    .comment .row { display: flex; align-items: center; gap: 10px; margin-top: 6px; }
    .comment .row button.open { margin-left: 0; }
    .comment .saved { color: var(--secondary-text-color); font-size: 13px; }
    /* slideshow */
    .show { position: relative; background: rgba(0,0,0,.25); user-select: none; touch-action: pan-y; }
    .show img { display: block; width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; }
    .show .nav { position: absolute; top: 50%; transform: translateY(-50%); width: 40px; height: 64px; border: none;
      background: rgba(0,0,0,.35); color: #fff; cursor: pointer; display: flex; align-items: center; justify-content: center; }
    .show .nav.prev { left: 0; border-radius: 0 8px 8px 0; } .show .nav.next { right: 0; border-radius: 8px 0 0 8px; }
    .show .nav:hover { background: rgba(0,0,0,.6); }
    .count { text-align: center; font-size: 12px; color: var(--secondary-text-color); padding: 4px 0 0; min-height: 16px; }
    .empty { display: flex; align-items: center; justify-content: center; color: var(--secondary-text-color); }
  `;

  const DIALOG_CSS = CARD_CSS + `
    .backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.6); z-index: 9998; display: flex;
      align-items: center; justify-content: center; }
    .dialog { width: min(1400px, 96vw); height: 94vh; background: var(--ha-card-background, var(--card-background-color, #1c1c1c));
      border-radius: 12px; display: flex; flex-direction: column; overflow: hidden; color: var(--primary-text-color); }
    .head { display: flex; align-items: center; gap: 12px; padding: 10px 14px; border-bottom: 1px solid var(--divider-color, #333); }
    .head .title { font-size: 20px; flex: 1; }
    .head button { border: none; background: none; color: inherit; cursor: pointer; padding: 6px; border-radius: 50%; }
    .body { overflow: auto; flex: 1; padding-bottom: 16px; }
    .col { max-width: 760px; margin: 0 auto; padding: 0 16px; }
    table.sedcard { width: 100%; border-collapse: collapse; margin: 8px 0; }
    table.sedcard th, table.sedcard td { text-align: left; padding: 3px 8px; border-bottom: 1px solid var(--divider-color, #333);
      font-weight: 400; vertical-align: top; }
    table.sedcard th { width: 38%; color: var(--secondary-text-color); }
    h4 { margin: 16px 0 6px; font-size: 15px; }
    .text { padding: 0; }
    .controls { padding: 8px 0; }
    a { color: var(--primary-color); }
  `;

  const LIGHTBOX_CSS = `
    .lb { position: fixed; inset: 0; z-index: 9999; background: #000; display: flex;
      align-items: center; justify-content: center; user-select: none; touch-action: pan-y; }
    .lb img { max-width: 100vw; max-height: 100vh; width: auto; height: auto; object-fit: contain; cursor: zoom-out; }
    .lb .nav { position: fixed; top: 50%; transform: translateY(-50%); width: 56px; height: 96px; border: none;
      background: rgba(255,255,255,.08); color: #fff; cursor: pointer; display: flex; align-items: center; justify-content: center; }
    .lb .nav:hover { background: rgba(255,255,255,.2); }
    .lb .prev { left: 0; } .lb .next { right: 0; }
    .lb .count { position: fixed; bottom: 10px; left: 0; right: 0; text-align: center; color: #ddd; font: 14px sans-serif; }
  `;

  const el = (tag, cls, html) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html !== undefined) e.innerHTML = html;
    return e;
  };
  const icon = (name) => {
    const i = document.createElement("ha-icon");
    i.icon = name;
    i.setAttribute("icon", name);
    return i;
  };

  // ------------------------------------------------------------------ full-screen photo
  function openLightbox(urls, index, onClose) {
    const host = document.createElement("div");
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${LIGHTBOX_CSS}</style>`;
    const lb = el("div", "lb");
    const img = el("img");
    const prev = el("button", "nav prev");
    const next = el("button", "nav next");
    prev.append(icon("mdi:chevron-left"));
    next.append(icon("mdi:chevron-right"));
    const count = el("div", "count");
    lb.append(img);
    if (urls.length > 1) lb.append(prev, next, count);
    root.append(lb);
    let i = index;
    const show = () => {
      img.src = urls[i];
      count.textContent = `${i + 1} / ${urls.length}`;
    };
    const go = (d) => {
      i = (i + d + urls.length) % urls.length;
      show();
    };
    const close = () => {
      document.removeEventListener("keydown", key, true);
      host.remove();
      if (onClose) onClose(i);
    };
    const key = (ev) => {
      if (ev.key === "Escape") close();
      else if (ev.key === "ArrowLeft") go(-1);
      else if (ev.key === "ArrowRight") go(1);
      else return;
      ev.stopPropagation();
      ev.preventDefault();
    };
    prev.addEventListener("click", (ev) => { ev.stopPropagation(); go(-1); });
    next.addEventListener("click", (ev) => { ev.stopPropagation(); go(1); });
    let sx = null;
    lb.addEventListener("pointerdown", (ev) => { sx = ev.clientX; });
    lb.addEventListener("pointerup", (ev) => {
      if (ev.target.closest && ev.target.closest(".nav")) return;
      const dx = sx === null ? 0 : ev.clientX - sx;
      sx = null;
      if (Math.abs(dx) > 40 && urls.length > 1) go(dx < 0 ? 1 : -1);
      else close();
    });
    document.addEventListener("keydown", key, true);
    show();
    document.body.append(host);
  }

  // ------------------------------------------------------------------ slideshow
  class Slideshow {
    constructor(height) {
      this.root = el("div", "slides");
      this.frame = el("div", "show");
      this.frame.style.height = height;
      this.img = el("img");
      this.img.alt = "";
      this.img.draggable = false;
      this.prev = el("button", "nav prev");
      this.next = el("button", "nav next");
      this.prev.append(icon("mdi:chevron-left"));
      this.next.append(icon("mdi:chevron-right"));
      this.count = el("div", "count");
      this.frame.append(this.img, this.prev, this.next);
      this.root.append(this.frame, this.count);
      this.urls = [];
      this.i = 0;
      this.prev.addEventListener("click", (ev) => { ev.stopPropagation(); this.go(-1); });
      this.next.addEventListener("click", (ev) => { ev.stopPropagation(); this.go(1); });
      let sx = null;
      this.frame.addEventListener("pointerdown", (ev) => { sx = ev.clientX; });
      this.frame.addEventListener("pointerup", (ev) => {
        if (ev.target.closest && ev.target.closest(".nav")) return;
        const dx = sx === null ? 0 : ev.clientX - sx;
        sx = null;
        if (Math.abs(dx) > 40 && this.urls.length > 1) this.go(dx < 0 ? 1 : -1);
        else if (this.urls.length) openLightbox(this.urls, this.i, (i) => this.set(i));
      });
    }
    setImages(urls) {
      urls = urls || [];
      if (urls.join("|") === this.urls.join("|")) return;
      const current = this.urls[this.i];
      this.urls = urls;
      const keep = urls.indexOf(current);
      this.set(keep >= 0 ? keep : 0);
    }
    set(i) {
      const n = this.urls.length;
      this.root.classList.toggle("hidden", n === 0);
      this.prev.classList.toggle("hidden", n < 2);
      this.next.classList.toggle("hidden", n < 2);
      if (!n) return;
      this.i = ((i % n) + n) % n;
      if (this.img.getAttribute("src") !== this.urls[this.i]) this.img.src = this.urls[this.i];
      this.count.textContent = n > 1 ? `${this.i + 1} / ${n}` : "";
      if (n > 1) new Image().src = this.urls[(this.i + 1) % n]; // preload the next one
    }
    go(d) {
      this.set(this.i + d);
    }
  }

  // ------------------------------------------------------------------ flags / visit date
  function controls(card) {
    const box = el("div", "controls");
    const mk = (label, ic) => {
      const c = el("div", "ctl");
      c.append(icon(ic), el("span", "l", label), el("span", "toggle"));
      return c;
    };
    const inter = mk("Interessant", "mdi:star");
    const visited = mk(TX["status.besucht"], "mdi:check-decagram");
    const details = el("div", "ctl");
    const note = icon("mdi:comment-text-outline");
    note.className = "note hidden";
    details.append(icon("mdi:image-multiple"), el("span", "l", "Details"), note);
    const open = el("button", "open", "Öffnen");
    details.append(open);
    const date = el("div", "ctl date");
    const input = el("input");
    input.type = "date";
    date.append(icon("mdi:calendar-check"), el("span", "l", TX["status.besucht_am"]), input);
    box.append(inter, visited, details, date);
    inter.addEventListener("click", () => card.toggle("interessant"));
    visited.addEventListener("click", () => card.toggle("besucht"));
    input.addEventListener("change", () => card.setDate(input.value));
    return { box, inter, visited, details, note, open, date, input };
  }

  function updateControls(c, hass, item, withDetails, comment) {
    const on = (id) => hass.states[id] && hass.states[id].state === "on";
    c.note.classList.toggle("hidden", !comment);
    c.note.title = comment || "";
    c.inter.classList.toggle("on", on(item.interessant));
    c.visited.classList.toggle("on", on(item.besucht));
    c.details.classList.toggle("hidden", !withDetails);
    const d = hass.states[item.besucht_am];
    c.date.classList.toggle("hidden", !on(item.besucht));
    const value = d && /^\d{4}-\d{2}-\d{2}$/.test(d.state) ? d.state : "";
    if (c.input !== c.input.getRootNode().activeElement && c.input.value !== value) c.input.value = value;
  }

  // ------------------------------------------------------------------ one model card
  class ModelCard {
    constructor(owner, uid) {
      this.owner = owner;
      this.uid = uid;
      this.root = el("div", "card");
      this.hint = el("div", "hint hidden");
      this.slides = new Slideshow(`${owner.imageHeight}px`);
      this.text = el("div", "text");
      this.ctl = controls(this);
      this.ctl.open.addEventListener("click", (ev) => { ev.stopPropagation(); owner.openDetails(this.uid); });
      this.root.append(this.hint, this.slides.root, this.text, this.ctl.box);
      this.html = null;
    }
    update(hass, item) {
      this.item = item;
      const st = hass.states[item.profil];
      const a = (st && st.attributes) || {};
      const parts = [];
      if (item.exakt === false) parts.push(`⚠️ <b>${esc(item.treffer)}</b>`
        + (item.fehlt ? ` – fehlt: ${esc(item.fehlt)}` : "") + (item.tabu ? ` – Tabu: ${esc(item.tabu)}` : ""));
      // 2.14: weighted features (bonus she has, penalty for what she lacks)
      if (item.plus) parts.push(`⭐ ${esc(item.plus)}`);
      if (item.minus) parts.push(`➖ ohne ${esc(item.minus)}`);
      const hint = parts.join("<br>");
      if (this.hint.innerHTML !== hint) this.hint.innerHTML = hint;
      this.hint.classList.toggle("hidden", !hint);
      this.slides.setImages(item.bilder || a.bilder || []);
      const html = a.karte_html || `<h3>${esc(a.name || item.name || item.uid)}</h3>`;
      if (html !== this.html) {
        this.text.innerHTML = html;
        this.html = html;
      }
      updateControls(this.ctl, hass, item, true, a.kommentar);
    }
    toggle(flag) {
      const id = this.item && this.item[flag];
      if (id) this.owner._hass.callService("switch", "toggle", { entity_id: id });
    }
    setDate(value) {
      if (value && this.item) this.owner._hass.callService("date", "set_value", { entity_id: this.item.besucht_am, date: value });
    }
  }

  const esc = (s) => String(s === undefined || s === null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  // ------------------------------------------------------------------ detail dialog
  class DetailDialog {
    constructor(owner, uid) {
      this.owner = owner;
      this.uid = uid;
      this.host = document.createElement("div");
      const root = this.host.attachShadow({ mode: "open" });
      root.innerHTML = `<style>${DIALOG_CSS}</style>`;
      this.backdrop = el("div", "backdrop");
      const dlg = el("div", "dialog");
      const head = el("div", "head");
      this.title = el("div", "title", esc(uid));
      const close = el("button");
      close.append(icon("mdi:close"));
      head.append(close, this.title);
      const body = el("div", "body");
      this.head = el("div", "col text");
      this.slides = new Slideshow("min(70vh, 900px)");
      this.details = el("div", "col text");
      const cc = el("div", "col");
      this.ctl = controls(this);
      // own comment (any model), saved in the database
      this.comment = el("div", "comment");
      this.comment.append(el("h4", "", "Kommentar"));
      this.area = el("textarea");
      this.area.placeholder = "Eigener Kommentar …";
      const row = el("div", "row");
      const save = el("button", "open", "Speichern");
      this.saved = el("span", "saved");
      row.append(save, this.saved);
      this.comment.append(this.area, row);
      save.addEventListener("click", () => this.saveComment());
      this.area.addEventListener("input", () => { this.saved.textContent = "nicht gespeichert"; });
      cc.append(this.ctl.box, this.comment);
      body.append(this.head, this.slides.root, this.details, cc);
      dlg.append(head, body);
      this.backdrop.append(dlg);
      root.append(this.backdrop);
      close.addEventListener("click", () => this.close());
      this.backdrop.addEventListener("click", (ev) => { if (ev.target === this.backdrop) this.close(); });
      this.key = (ev) => {
        if (ev.key === "Escape") this.close();  // the full-screen photo catches Escape first
      };
      document.addEventListener("keydown", this.key);
      document.body.append(this.host);
      this.htmlHead = this.htmlBody = null;
    }
    update(hass, item) {
      this.item = item;
      const a = (hass.states[item.profil] || {}).attributes || {};
      this.title.textContent = item.uid;
      const h = a.kopf_html || "", b = a.details_html || "";
      if (h !== this.htmlHead) { this.head.innerHTML = h; this.htmlHead = h; }
      if (b !== this.htmlBody) { this.details.innerHTML = b; this.htmlBody = b; }
      this.slides.setImages(item.bilder || a.bilder || []);
      updateControls(this.ctl, hass, item, false);
      const text = a.kommentar || "";
      if (this.stored !== text) {  // new value from the database; keep unsaved typing otherwise
        if (this.area.value === (this.stored || "") || this.stored === undefined) this.area.value = text;
        this.stored = text;
        if (this.area.value === text) this.saved.textContent = "";
      }
    }
    saveComment() {
      this.owner._hass.callService("p6_companion", "set_comment", { uid: this.uid, kommentar: this.area.value })
        .then(() => { this.saved.textContent = "gespeichert"; })
        .catch((err) => { this.saved.textContent = `Fehler: ${err.message || err}`; });
    }
    toggle(flag) {
      const id = this.item && this.item[flag];
      if (id) this.owner._hass.callService("switch", "toggle", { entity_id: id });
    }
    setDate(value) {
      if (value && this.item) this.owner._hass.callService("date", "set_value", { entity_id: this.item.besucht_am, date: value });
    }
    close() {
      document.removeEventListener("keydown", this.key);
      this.host.remove();
      this.owner.dialog = null;
    }
  }

  // ------------------------------------------------------------------ the card
  class P6CompanionKarten extends HTMLElement {
    setConfig(config) {
      if (!config || !config.entity) throw new Error("entity fehlt");
      this.config = { attribute: "karten", filter: false, columns: 4, image_height: 420, min_width: 340, ...config };
      this.imageHeight = Number(this.config.image_height) || 420;
      if (!this.shadowRoot) {
        const root = this.attachShadow({ mode: "open" });
        root.innerHTML = `<style>${CARD_CSS}</style>`;
        this.grid = el("div", "grid");
        root.append(this.grid);
        this.cards = new Map();
        this.ro = new ResizeObserver(() => this._layout());
        this.ro.observe(this);
      }
      this._layout();
    }
    set hass(hass) {
      this._hass = hass;
      this._render();
    }
    get hass() {
      return this._hass;
    }
    getCardSize() {
      return 12;
    }
    getGridOptions() {
      return { columns: "full" };
    }
    connectedCallback() {
      this._layout();
    }
    disconnectedCallback() {
      if (this.dialog) this.dialog.close();
    }
    _layout() {
      if (!this.grid) return;
      const width = this.clientWidth || this.getBoundingClientRect().width || 1200;
      const n = Math.max(1, Math.min(Number(this.config.columns) || 4, Math.floor(width / this.config.min_width) || 1));
      if (this._cols !== n) {
        this._cols = n;
        this.grid.style.gridTemplateColumns = `repeat(${n}, minmax(0, 1fr))`;
      }
    }
    _items() {
      const st = this._hass && this._hass.states[this.config.entity];
      if (st && st.attributes && st.attributes.texte) Object.assign(TX, st.attributes.texte);
      return (st && st.attributes && st.attributes[this.config.attribute]) || [];
    }
    _render() {
      if (!this._hass || !this.grid) return;
      const hass = this._hass;
      const order = [];
      if (this.config.filter) {
        this._filter();
        if (this.filterEl) order.push(this.filterEl);
      }
      const items = this._items();
      const seen = new Set();
      for (const item of items) {
        if (!item || !item.uid) continue;
        seen.add(item.uid);
        let card = this.cards.get(item.uid);
        if (!card) {
          card = new ModelCard(this, item.uid);
          this.cards.set(item.uid, card);
        }
        card.update(hass, item);
        order.push(card.root);
      }
      for (const [uid, card] of this.cards) {
        if (!seen.has(uid)) {
          card.root.remove();
          this.cards.delete(uid);
        }
      }
      // put the elements in order, moving only what is out of place (keeps images loaded)
      order.forEach((node, i) => {
        if (this.grid.children[i] !== node) this.grid.insertBefore(node, this.grid.children[i] || null);
      });
      while (this.grid.children.length > order.length) this.grid.lastChild.remove();
      if (this.dialog) {
        const item = items.find((x) => x.uid === this.dialog.uid) || this.dialog.item;
        this.dialog.update(hass, item);
      }
    }
    openDetails(uid) {
      if (this.dialog) this.dialog.close();
      const item = this._items().find((x) => x.uid === uid);
      if (!item) return;
      this.dialog = new DetailDialog(this, uid);
      this.dialog.update(this._hass, item);
    }
    // ---------------------------------------------------------------- filter
    async _helpers() {
      if (!this._helperPromise) this._helperPromise = window.loadCardHelpers ? window.loadCardHelpers() : Promise.resolve(null);
      return this._helperPromise;
    }
    _filter() {
      const st = this._hass.states[this.config.entity];
      const rows = (st && st.attributes && st.attributes.filter_zeilen) || [];
      const key = JSON.stringify(rows);
      if (key !== this._filterKey) {
        this._filterKey = key;
        this._buildFilter(rows);
      }
      if (this.filterEl) {
        for (const r of this.filterRows) r.hass = this._hass;
        for (const [entity, lock] of this.locks) {
          const s = this._hass.states[entity];
          const on = !!s && s.state === "on";
          lock.classList.toggle("on", on);
          const ic = (s && s.attributes.icon) || (on ? "mdi:lock" : "mdi:lock-open-variant-outline");
          if (lock.firstChild.icon !== ic) { lock.firstChild.icon = ic; lock.firstChild.setAttribute("icon", ic); }
        }
      }
    }
    _buildFilter(rows) {
      const box = this.filterEl || el("div", "filter");
      box.innerHTML = "";
      box.append(el("h2", "", "Filter"));
      this.filterEl = box;
      this.filterRows = [];
      this.locks = new Map();
      const pending = [];
      for (const row of rows) {
        const line = el("div", "frow");
        for (const cell of row) {
          if (cell.leer) {
            line.append(el("div", "gap"));
          } else if (cell.schloss) {
            const lock = el("div", "lock");
            lock.title = "Pflicht";
            lock.append(icon("mdi:lock-open-variant-outline"));
            lock.addEventListener("click", () => this._hass.callService("switch", "toggle", { entity_id: cell.entity }));
            this.locks.set(cell.entity, lock);
            line.append(lock);
          } else {
            const slot = el("div", "fcell");
            line.append(slot);
            pending.push([slot, cell]);
          }
        }
        box.append(line);
      }
      this._helpers().then((helpers) => {
        for (const [slot, cell] of pending) {
          const conf = { entity: cell.entity, name: cell.name, card_mod: { style: { "hui-generic-entity-row $": ROW_STYLE } } };
          const row = helpers ? helpers.createRowElement(conf) : el("div", "", esc(cell.name));
          row.hass = this._hass;
          this.filterRows.push(row);
          slot.append(row);
        }
      });
    }
  }

  customElements.define("p6-companion-card", P6CompanionKarten);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "p6-companion-card",
    name: "P6 Companion Karten",
    description: "Filter und Model-Karten mit Diashow und Detailfenster",
  });
  console.info(`%c P6-COMPANION-CARD %c ${VERSION} `, "background:#333;color:#fff", "background:#03a9f4;color:#fff");
})();
