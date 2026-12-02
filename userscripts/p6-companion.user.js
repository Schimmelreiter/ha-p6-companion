// ==UserScript==
// @name         P6 Companion
// @namespace    https://github.com/Schimmelreiter/ha-p6-companion
// @version      1.0.0
// @description  Marks profiles on adult classified sites as "Interessant" / "Besucht" and adds houses as searches – with the Home Assistant integration P6 Companion, or on its own.
// @author       Schimmelreiter
// @license      MIT
// @match        https://www.kaufmich.com/p/*
// @match        https://kaufmich.com/p/*
// @match        https://*.6profis.de/*
// @match        https://www.kinky.nl/*
// @match        https://kinky.nl/*
// @match        https://www.ladies.de/sex-anzeigen/*
// @match        https://erobella.com/*
// @match        https://www.erobella.com/*
// @match        https://www.eronity.com/profil.php*
// @match        https://eronity.com/profil.php*
// @require      https://cdnjs.cloudflare.com/ajax/libs/js-yaml/4.1.0/js-yaml.min.js
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_registerMenuCommand
// @grant        GM_xmlhttpRequest
// @connect      *
// @run-at       document-idle
// @downloadURL  https://raw.githubusercontent.com/Schimmelreiter/ha-p6-companion/main/userscripts/p6-companion.user.js
// @updateURL    https://raw.githubusercontent.com/Schimmelreiter/ha-p6-companion/main/userscripts/p6-companion.user.js
// ==/UserScript==

/* global jsyaml */
(() => {
  'use strict';
  if (window.top !== window) return;
  const VER = '1.0.0';
  const gm = (k, d) => { try { const v = GM_getValue(k); return v === undefined ? d : v; } catch (e) { return d; } };
  const gs = (k, v) => { try { GM_setValue(k, v); } catch (e) { /* ignore */ } };

  // ------------------------------------------------------------------ texts (defaults; texte.yaml overrides)
  const DEFAULT_TEXTS = {
    name: 'P6 Companion',
    'status.besucht': 'Besucht',
    'status.besucht_am_datum': 'besucht am {datum}',
    'skript.interessant': 'Interessant',
    'skript.besucht_knopf': 'Besucht …',
    'skript.kommentar': 'Kommentar',
    'skript.unbekannt': 'Noch nicht erfasst',
    'skript.suche_aufnehmen': 'Als Suche aufnehmen',
    'skript.suche_entfernen': 'Suche entfernen',
    'skript.suche_ist': 'Suche „{name}“',
    'skript.datum_frage': 'Datum des Besuchs',
    'skript.notiz_frage': 'Notiz (optional)',
    'skript.speichern': 'Speichern',
    'skript.abbrechen': 'Abbrechen',
    'skript.ohne_ha': 'ohne Home Assistant',
  };
  const flat = (o, p = '', out = {}) => {
    if (!o || typeof o !== 'object') return out;
    for (const [k, v] of Object.entries(o)) {
      if (v && typeof v === 'object' && !Array.isArray(v)) flat(v, p + k + '.', out);
      else if (v != null && k !== 'version') out[p + k] = String(v);
    }
    return out;
  };
  let TEXTS = { ...DEFAULT_TEXTS };
  function loadTexts() {
    const t = gm('p6c_texts', null);
    TEXTS = { ...DEFAULT_TEXTS };
    if (t && t.texte) { try { Object.assign(TEXTS, flat(jsyaml.load(t.texte))); } catch (e) { /* keep defaults */ } }
  }
  const T = (k, kw = {}) => (TEXTS[k] || DEFAULT_TEXTS[k] || k).replace(/\{(\w+)\}/g, (m, n) => (n in kw ? kw[n] : m));

  // ------------------------------------------------------------------ Home Assistant (encrypted webhook, like the Swinger Companion)
  const haAddress = (v) => {
    const m = /^(https?:\/\/[^#\s]+\/api\/webhook\/[A-Za-z0-9_-]+)#([A-Za-z0-9_-]{43})$/.exec(String(v || '').trim());
    return m ? { url: m[1], key: m[2] } : null;
  };
  const b64 = (u8) => { let x = ''; const v = new Uint8Array(u8); for (let i = 0; i < v.length; i += 0x8000) x += String.fromCharCode.apply(null, v.subarray(i, i + 0x8000)); return btoa(x); };
  const unb64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
  const b64url = (t) => unb64(t.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (t.length % 4)) % 4));
  const post = (url, body) => new Promise((resolve, reject) => GM_xmlhttpRequest({
    method: 'POST', url, headers: { 'Content-Type': 'application/json' }, data: JSON.stringify(body), timeout: 30000,
    onload: resolve, onerror: () => reject(new Error('Home Assistant nicht erreichbar')), ontimeout: () => reject(new Error('Zeitüberschreitung')),
  }));
  async function ha(obj) {
    const a = haAddress(gm('p6c_ha', ''));
    if (!a) return null;
    const key = await crypto.subtle.importKey('raw', b64url(a.key), 'AES-GCM', false, ['encrypt', 'decrypt']);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key,
      new TextEncoder().encode(JSON.stringify({ format: 'p6-companion', v: 1, script: VER, ...obj })));
    const res = await post(a.url, { v: 1, iv: b64(iv), data: b64(ct) });
    if (res.status === 403) throw new Error('Schlüssel passt nicht – Adresse in Home Assistant neu kopieren');
    if (res.status === 404) throw new Error('Adresse unbekannt – P6 Companion in Home Assistant eingerichtet?');
    let ans = {};
    try { const env = JSON.parse(res.responseText || '{}'); if (env.iv) ans = JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(env.iv) }, key, unb64(env.data)))); } catch (e) { /* no answer */ }
    if (res.status < 200 || res.status >= 300) throw new Error(ans.error ? `Home Assistant: ${ans.error}` : `Home Assistant antwortet mit ${res.status}`);
    return ans;
  }

  // ------------------------------------------------------------------ texts: Home Assistant first, file as fallback; the last loaded wins
  async function syncTexts(force = false) {
    if (!haAddress(gm('p6c_ha', ''))) return;
    const last = gm('p6c_texts_check', 0);
    if (!force && Date.now() - last < 10 * 60000) return;
    gs('p6c_texts_check', Date.now());
    const local = gm('p6c_texts', null);
    const remote = await ha({ kind: 'texts_get' });
    if (!remote) return;
    const remoteAt = (remote.stand || 0) * 1000;
    if (local && local.pending && local.stand > remoteAt) {
      const r = await ha({ kind: 'texts_put', texte: local.texte, ersetzungen: local.ersetzungen });
      gs('p6c_texts', { ...local, pending: false, stand: (r.stand || 0) * 1000 || local.stand, quelle: 'ha' });
    } else if ((remote.texte || remote.ersetzungen) && (!local || remoteAt > (local.stand || 0))) {
      gs('p6c_texts', { texte: remote.texte, ersetzungen: remote.ersetzungen, stand: remoteAt, quelle: 'ha' });
    }
    loadTexts();
  }
  function pickFile(kind) {
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = '.yaml,.yml,text/yaml';
    inp.addEventListener('change', async () => {
      const f = inp.files && inp.files[0];
      if (!f) return;
      const text = await f.text();
      try { const d = jsyaml.load(text); if (!d || typeof d !== 'object') throw new Error('keine Zuordnung'); } catch (e) { toast(`${f.name}: ungültiges YAML (${e.message})`); return; }
      const cur = gm('p6c_texts', null) || {};
      const neu = { texte: cur.texte || null, ersetzungen: cur.ersetzungen || null, [kind]: text, stand: Date.now(), quelle: 'datei', pending: true };
      gs('p6c_texts', neu);
      loadTexts();
      if (haAddress(gm('p6c_ha', ''))) {
        try {
          const r = await ha({ kind: 'texts_put', [kind]: text });
          gs('p6c_texts', { ...neu, pending: false, stand: (r.stand || 0) * 1000 || neu.stand });
          toast(`${f.name} geladen und an Home Assistant übergeben`);
        } catch (e) { toast(`${f.name} geladen; Home Assistant: ${e.message} (wird später übergeben)`); }
      } else toast(`${f.name} geladen`);
      render();
    });
    inp.click();
  }

  // ------------------------------------------------------------------ which page is this?
  const H = location.hostname.replace(/^www\./, '');
  const P = location.pathname;
  function pageInfo() {
    const q = new URLSearchParams(location.search);
    if (H === 'kaufmich.com' && /^\/p\/[^/]+/.test(P)) return { type: 'profil', name: decodeURIComponent(P.split('/')[2]) };
    if (H.endsWith('6profis.de')) {
      if (/^model-/.test(H) || (/\.html$/.test(P) && H === '6profis.de')) return { type: 'profil' };
      if (H !== '6profis.de' && (P === '/' || P === '')) return { type: 'haus' };
      return null;
    }
    if (H === 'kinky.nl') return /\/advertenties\/|\/\d{4,}/.test(P) ? { type: 'profil' } : null;
    if (H === 'ladies.de') {
      const m = /^\/sex-anzeigen\/([a-z0-9-]+)\/[a-z0-9-]+-\d{5,}/.exec(P);
      if (!m) return null;
      return { type: m[1] === 'bordelle-laufhaeuser' ? 'haus' : 'profil' };
    }
    if (H === 'erobella.com') {
      if (/^\/(?:[a-z]{2}\/)?bordell\/[^/]+\/[^/]+\/?$/.test(P)) return { type: 'haus' };
      const isProfile = [...document.scripts].some((s) => /var pageType = 'profile'/.test(s.textContent || ''));
      return isProfile ? { type: 'profil' } : null;
    }
    if (H === 'eronity.com' && q.get('n')) return { type: 'profil', name: q.get('n'), eronity: true };
    return null;
  }
  function pageName(info) {
    if (info.name) return info.name;
    const og = document.querySelector('meta[property="og:title"]');
    const h1 = document.querySelector('h1');
    const t = (h1 && h1.textContent.trim()) || (og && og.content) || document.title;
    return t.replace(/\s+/g, ' ').trim().slice(0, 80);
  }
  const pageUrl = () => location.origin + location.pathname + (H === 'eronity.com' ? `?n=${encodeURIComponent(new URLSearchParams(location.search).get('n'))}` : '');
  const normUrl = (u) => { try { const x = new URL(u); return 'https://' + x.hostname.toLowerCase().replace(/^www\./, '') + (x.pathname.replace(/\/+$/, '') || '/') + x.search; } catch (e) { return u; } };

  // ------------------------------------------------------------------ state: Home Assistant or local
  const local = () => gm('p6c_local', {});
  function localState(url) {
    const r = local()[normUrl(url)];
    return r ? { known: true, ...r } : { known: false, search: null };
  }
  function localSet(url, name, patch) {
    const all = local();
    const k = normUrl(url);
    const cur = all[k] || { name, interessant: false, besucht: false, besucht_am: null, kommentar: null };
    const neu = { ...cur, ...patch };
    if (!neu.interessant && !neu.besucht && !neu.kommentar) delete all[k]; else all[k] = neu;
    gs('p6c_local', all);
    return localState(url);
  }
  let STATE = null;
  let ERR = '';
  async function loadState(url) {
    ERR = '';
    try {
      const ans = await ha({ kind: 'status', urls: [url] });
      if (ans) return ans.results[url];
    } catch (e) { ERR = e.message; }
    return localState(url);
  }
  async function setState(url, name, patch) {
    try {
      const ans = await ha({ kind: 'set', url, name, ...patch });
      if (ans) return ans.result;
    } catch (e) { ERR = e.message; toast(e.message); }
    return localSet(url, name, patch);
  }

  // ------------------------------------------------------------------ eroNity: shared with the Swinger Companion
  // localStorage of the page (both scripts can read it): nicks marked in P6 -> protection reason "P6" in the Opa-Schutz.
  // Events on document with a JSON string as detail: "p6c-markiert" (P6 -> SC) and "sc-fickliste" (SC -> P6).
  function eronityNicks(nick, marked) {
    let m = {};
    try { m = JSON.parse(localStorage.getItem('p6c_nicks') || '{}'); } catch (e) { m = {}; }
    const n = nick.toLowerCase();
    if (marked) m[n] = Date.now(); else delete m[n];
    try { localStorage.setItem('p6c_nicks', JSON.stringify(m)); } catch (e) { /* full */ }
  }
  const isMarked = (s) => !!(s && (s.interessant || s.besucht));

  // ------------------------------------------------------------------ UI
  const CSS = `
    #p6c-box { position: fixed; right: 14px; bottom: 14px; z-index: 2147483000; background: #1f1f23; color: #eee; font: 14px/1.35 system-ui, sans-serif;
      border: 1px solid #b0173a; border-radius: 10px; padding: 10px 12px; box-shadow: 0 6px 24px rgba(0,0,0,.45); max-width: 340px; }
    #p6c-box.p6c-inline { position: static; margin: 8px 0; max-width: none; box-shadow: none; }
    #p6c-box .p6c-kopf { display: flex; gap: 8px; align-items: center; font-weight: 700; margin-bottom: 6px; }
    #p6c-box .p6c-kopf small { font-weight: 400; opacity: .7; }
    #p6c-box .p6c-stand { margin-bottom: 8px; }
    #p6c-box .p6c-fehler { color: #ff9a9a; font-size: 12px; margin-bottom: 6px; }
    #p6c-box button { background: #2d2d33; color: #eee; border: 1px solid #55555c; border-radius: 6px; padding: 4px 9px; margin: 0 6px 6px 0; cursor: pointer; font: inherit; }
    #p6c-box button.p6c-an { background: #b0173a; border-color: #b0173a; color: #fff; }
    #p6c-box .p6c-zu { position: absolute; top: 4px; right: 8px; cursor: pointer; opacity: .6; }
    #p6c-dlg { position: fixed; inset: 0; background: rgba(0,0,0,.55); z-index: 2147483001; display: flex; align-items: center; justify-content: center; }
    #p6c-dlg form { background: #1f1f23; color: #eee; padding: 16px; border-radius: 10px; min-width: 280px; font: 14px system-ui, sans-serif; }
    #p6c-dlg label { display: block; margin: 8px 0 4px; }
    #p6c-dlg input, #p6c-dlg textarea { width: 100%; box-sizing: border-box; background: #2d2d33; color: #eee; border: 1px solid #55555c; border-radius: 6px; padding: 5px; font: inherit; }
    #p6c-dlg .p6c-knoepfe { margin-top: 12px; text-align: right; }
    #p6c-dlg button { margin-left: 8px; background: #2d2d33; color: #eee; border: 1px solid #55555c; border-radius: 6px; padding: 5px 12px; cursor: pointer; }
    #p6c-dlg button[type=submit] { background: #b0173a; border-color: #b0173a; }
    #p6c-toast { position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%); background: #1f1f23; color: #eee; padding: 8px 14px; border-radius: 8px;
      z-index: 2147483002; font: 14px system-ui, sans-serif; box-shadow: 0 4px 16px rgba(0,0,0,.4); }`;
  function el(tag, attrs = {}, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === 'text') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v);
    }
    for (const k of kids) if (k != null) e.append(k);
    return e;
  }
  let toastTimer = 0;
  function toast(text) {
    let t = document.getElementById('p6c-toast');
    if (!t) { t = el('div', { id: 'p6c-toast' }); document.body.append(t); }
    t.textContent = text;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.remove(), 4500);
  }
  function dialogVisit(cur) {
    return new Promise((resolve) => {
      const today = new Date();
      const iso = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
      const datum = el('input', { type: 'date', value: (cur && cur.besucht_am) || iso, required: 'required' });
      const notiz = el('textarea', { rows: '3' });
      notiz.value = (cur && cur.kommentar) || '';
      const wrap = el('div', { id: 'p6c-dlg' });
      const close = (v) => { wrap.remove(); resolve(v); };
      const form = el('form', { onsubmit: (e) => { e.preventDefault(); close({ besucht_am: datum.value, kommentar: notiz.value }); } },
        el('strong', { text: T('status.besucht') }),
        el('label', { text: T('skript.datum_frage') }), datum,
        el('label', { text: T('skript.notiz_frage') }), notiz,
        el('div', { class: 'p6c-knoepfe' },
          el('button', { type: 'button', text: T('skript.abbrechen'), onclick: () => close(null) }),
          el('button', { type: 'submit', text: T('skript.speichern') })));
      wrap.addEventListener('click', (e) => { if (e.target === wrap) close(null); });
      wrap.append(form);
      document.body.append(wrap);
      datum.focus();
    });
  }

  const INFO = pageInfo();
  let URL_ = '';
  let NAME = '';
  function render() {
    if (!INFO) return;
    let box = document.getElementById('p6c-box');
    if (!box) {
      box = el('div', { id: 'p6c-box' });
      const scBox = INFO.eronity && document.querySelector('.ern-fl-profil');
      const h3 = INFO.eronity && document.querySelector('.content_box h3');
      if (scBox || h3) { box.classList.add('p6c-inline'); (scBox || h3).after(box); } else document.body.append(box);
    }
    const s = STATE || { known: false };
    const onHa = !!haAddress(gm('p6c_ha', ''));
    const kids = [el('div', { class: 'p6c-kopf' }, el('span', { text: T('name') }), onHa ? null : el('small', { text: T('skript.ohne_ha') }))];
    if (!box.classList.contains('p6c-inline')) kids.push(el('span', { class: 'p6c-zu', text: '×', title: 'ausblenden', onclick: () => box.remove() }));
    if (ERR) kids.push(el('div', { class: 'p6c-fehler', text: ERR }));
    if (INFO.type === 'haus') {
      kids.push(el('div', { class: 'p6c-stand', text: s.search ? T('skript.suche_ist', { name: s.search }) : '' }));
      if (onHa) kids.push(el('button', { text: s.search ? T('skript.suche_entfernen') : T('skript.suche_aufnehmen'), onclick: toggleSearch }));
    } else {
      const parts = [];
      if (!s.known) parts.push(T('skript.unbekannt'));
      if (s.interessant) parts.push(T('skript.interessant'));
      if (s.besucht) parts.push(s.besucht_am ? T('status.besucht_am_datum', { datum: new Date(s.besucht_am).toLocaleDateString('de-DE') }) : T('status.besucht'));
      kids.push(el('div', { class: 'p6c-stand', text: parts.join(' · ') }));
      if (s.kommentar) kids.push(el('div', { class: 'p6c-stand', text: '📝 ' + s.kommentar }));
      kids.push(el('button', { class: s.interessant ? 'p6c-an' : '', text: '⭐ ' + T('skript.interessant'), onclick: () => change({ interessant: !s.interessant }) }));
      kids.push(el('button', { class: s.besucht ? 'p6c-an' : '', text: '✔ ' + T('skript.besucht_knopf'), onclick: visit }));
      kids.push(el('button', { text: '📝 ' + T('skript.kommentar'), onclick: comment }));
    }
    box.replaceChildren(...kids);
  }
  async function change(patch) {
    const before = STATE;
    STATE = await setState(URL_, NAME, patch);
    afterChange(before);
    render();
  }
  async function visit() {
    const s = STATE || {};
    if (s.besucht) {
      const again = await dialogVisit(s);
      if (again) await change({ besucht: true, ...again });
      return;
    }
    const v = await dialogVisit(s);
    if (v) await change({ besucht: true, ...v });
  }
  async function comment() {
    const t = prompt(T('skript.kommentar'), (STATE && STATE.kommentar) || '');
    if (t !== null) await change({ kommentar: t });
  }
  async function toggleSearch() {
    try {
      const ans = await ha({ kind: 'search', url: URL_, name: NAME, action: STATE && STATE.search ? 'remove' : 'add' });
      STATE = { ...(STATE || {}), search: ans.result.search };
      toast(STATE.search ? T('skript.suche_ist', { name: STATE.search }) : T('skript.suche_entfernen'));
    } catch (e) { toast(e.message); }
    render();
  }
  function afterChange(before) {
    if (!INFO.eronity) return;
    const marked = isMarked(STATE);
    eronityNicks(NAME, marked);
    if (marked && !isMarked(before)) document.dispatchEvent(new CustomEvent('p6c-markiert', { detail: JSON.stringify({ nick: NAME }) }));
  }

  // ------------------------------------------------------------------ menu
  GM_registerMenuCommand('Home-Assistant-Adresse …', () => {
    const v = prompt('Adresse aus den Optionen der Integration P6 Companion (leer: ohne Home Assistant)', gm('p6c_ha', ''));
    if (v === null) return;
    if (v.trim() && !haAddress(v)) { alert('Das ist keine gültige Adresse (…/api/webhook/<id>#<Schlüssel>).'); return; }
    gs('p6c_ha', v.trim());
    gs('p6c_texts_check', 0);
    start();
  });
  GM_registerMenuCommand('Texte laden (texte.yaml) …', () => pickFile('texte'));
  GM_registerMenuCommand('Ersetzungen laden (ersetzungen.yaml) …', () => pickFile('ersetzungen'));

  // ------------------------------------------------------------------ start
  async function start() {
    loadTexts();
    if (!INFO) return;
    URL_ = pageUrl();
    NAME = pageName(INFO);
    syncTexts().catch(() => {}).then(render);
    STATE = await loadState(URL_);
    if (INFO.eronity) eronityNicks(NAME, isMarked(STATE));
    render();
    if (INFO.eronity) {
      // the Swinger Companion may draw its Fickliste box later: share its place (directly below it)
      const mo = new MutationObserver(() => {
        const sc = document.querySelector('.ern-fl-profil');
        const box = document.getElementById('p6c-box');
        if (sc && box && sc.nextElementSibling !== box) sc.after(box);
      });
      mo.observe(document.body, { childList: true, subtree: true });
      setTimeout(() => mo.disconnect(), 15000);
    }
  }
  if (INFO) {
    document.head.append(el('style', { text: CSS }));
    if (INFO.eronity) {
      // the Swinger Companion changed its Fickliste for this person: offer to take her out of the P6 lists
      document.addEventListener('sc-fickliste', async (e) => {
        let d = {};
        try { d = JSON.parse(e.detail || '{}'); } catch (err) { return; }
        if (!d.status || String(d.nick || '').toLowerCase() !== NAME.toLowerCase() || !isMarked(STATE)) return;
        if (confirm(`${NAME} ist jetzt auf der Fickliste. Aus den P6-Listen (Interessant/Besucht) nehmen?`)) await change({ interessant: false, besucht: false });
      });
    }
    start();
  }
})();
