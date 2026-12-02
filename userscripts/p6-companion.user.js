// ==UserScript==
// @name         P6 Companion
// @namespace    https://github.com/Schimmelreiter/ha-p6-companion
// @version      1.2.0
// @description  Marks profiles on adult classified sites as "Interessant" / "Besucht" and adds houses as searches – with the Home Assistant integration P6 Companion, or on its own.
// @author       Schimmelreiter
// @license      MIT
// @icon         data:image/png;base64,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
// @match        https://www.kaufmich.com/p/*
// @match        https://kaufmich.com/p/*
// @match        https://*.6profis.de/*
// @match        https://beisara.de/*
// @match        https://*.beisara.de/*
// @match        https://ac-erotica.de/*
// @match        https://*.ac-erotica.de/*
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
  const VER = '1.2.0';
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
    if (typeof loadReplacements === 'function') { loadReplacements(); if (document.body) replaceIn(document.body); }
  }
  const T = (k, kw = {}) => (TEXTS[k] || DEFAULT_TEXTS[k] || k).replace(/\{(\w+)\}/g, (m, n) => (n in kw ? kw[n] : m));

  // ------------------------------------------------------------------ replacements on the page (ersetzungen.yaml)
  // Rules as in Home Assistant, applied by context like the old page script:
  //  - Vorlieben blocks: a heading that is a known category, followed by its entries (<h4>…</h4><ul><li>…, or
  //    <b>Kategorie</b><span>…</span>…, or ladies .column-group). Heading -> kategorien, entries -> eintraege,
  //    "streichen" hides entries, "kategorien_ausblenden" / "kategorien_nur_wenn" / all entries struck hide the block.
  //  - sedcard field labels (also other spellings like "BH", with or without ":") -> felder; the value right
  //    next to the label -> werte (also the parts of a comma list).
  //  - kinky.nl options: shown label -> [category, entry] from Home Assistant, shown as "entry (category)".
  // Nothing is touched while Google Translate works on the page. Field names are never hidden.
  const CATS = ['Französisch', 'Stellungen', 'Kleidung', 'Massage', 'AV', 'Sekt und Kaviar', 'SM', 'Escort',
    'Zärtlichkeiten', 'Cumshot', 'Zielgruppe', 'Sonstiges', 'Online', 'Tabus', 'Sonstiges (nicht zugeordnet)'];
  const CAT_ALIAS = { franzoesisch: 'Französisch', anal: 'AV', sektundkaviar: 'Sekt und Kaviar', 'sekt & kaviar': 'Sekt und Kaviar', zaertlichkeiten: 'Zärtlichkeiten' };
  const FIELD_ALIAS = { bh: 'Körbchengröße', 'körbchen': 'Körbchengröße', 'körbchengröße': 'Körbchengröße', cupmaat: 'Körbchengröße',
    herkunft: 'Herkunftsland', 'nationalität': 'Herkunftsland', 'konfektionsgröße': 'Konfektion', 'körperbehaarung': 'Körperbehaarung' };
  const FIELDS = ['Alter', 'Geschlecht', 'Körbchengröße', 'Konfektion', 'Größe', 'Gewicht', 'Figur', 'Hauttyp', 'Haarfarbe',
    'Haarlänge', 'Tattoos', 'Piercings', 'Intimrasur', 'Brüste', 'Körperbehaarung', 'Geschlechtsidentität', 'Herkunftsland',
    'Sprachen', 'Temperament', 'Orientierung', 'Raucher', 'Empfang', 'Kategorie'];
  let REPL = null;
  const norm = (t) => String(t || '').replace(/[\s ]+/g, ' ').trim();
  const lc = (t) => norm(t).toLowerCase();
  function loadReplacements() {
    const t = gm('p6c_texts', null);
    REPL = null;
    if (!t || !t.ersetzungen) return;
    let d;
    try { d = jsyaml.load(t.ersetzungen) || {}; } catch (e) { return; }
    const low = (o) => Object.fromEntries(Object.entries(o || {}).map(([k, v]) => [lc(k), String(v)]));
    const sch = t.schema || {};
    const cats = new Map([...CATS, ...(sch.kategorien || [])].map((c) => [lc(c), c]));
    for (const [a, c] of Object.entries({ ...CAT_ALIAS, ...(sch.kategorie_alias || {}) })) cats.set(lc(a), c);
    const fields = new Map([...FIELDS, ...(sch.felder || [])].map((f) => [lc(f), f]));
    for (const [a, f] of Object.entries(FIELD_ALIAS)) fields.set(a, f);
    REPL = {
      felder: low(d.felder), werte: low(d.werte), kategorien: low(d.kategorien), eintraege: low(d.eintraege),
      streichen: (d.streichen || []).map(lc), aus: new Set((d.kategorien_ausblenden || []).map(lc)),
      nurWenn: low(d.kategorien_nur_wenn), cats, fields, kinky: sch.kinky || {},
    };
  }
  const struck = (t) => REPL.streichen.some((r) => (r.endsWith('*') ? lc(t).startsWith(r.slice(0, -1).trim()) : lc(t) === r));
  const catOf = (t) => (REPL.cats.get(lc(t)) || null);
  const SKIP = '.notranslate, .skiptranslate, [translate="no"], script, style, textarea, select, option, input, #p6c-box, #p6c-dlg, #p6c-toast';
  const translated = () => /translated-(ltr|rtl)/.test(document.documentElement.className);
  const origOf = (el) => (el.dataset.p6cOrig != null ? el.dataset.p6cOrig : norm(el.textContent));
  function setText(el, text) {
    // keep the original once, write into the text nodes only (no markup changes)
    if (el.dataset.p6cOrig == null) el.dataset.p6cOrig = norm(el.textContent);
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (tw.nextNode()) if (tw.currentNode.nodeValue.trim()) nodes.push(tw.currentNode);
    if (!nodes.length) return;
    const lead = nodes[0].nodeValue.match(/^\s*/)[0];
    const trail = nodes[nodes.length - 1].nodeValue.match(/\s*$/)[0];
    nodes.forEach((n, i) => { const v = i === 0 ? lead + text + (nodes.length === 1 ? trail : '') : (i === nodes.length - 1 ? trail : ''); if (n.nodeValue !== v) n.nodeValue = v; });
  }
  const hide = (el) => { if (el) el.classList.add('p6c-aus'); };

  function blocks(root) {
    const out = [];
    for (const head of root.querySelectorAll('h2, h3, h4, h5, h6, b, strong, dt, .attribute-heading')) {
      if (head.dataset.p6cBlock || head.children.length > 1 || head.closest(SKIP)) continue;
      const text = origOf(head);
      if (text.length > 40) continue;
      const cat = catOf(text);
      if (!cat) continue;
      let items = [];
      const next = (head.closest('.attribute-heading') || head).nextElementSibling;
      const group = head.closest('.column-group');
      if (group) items = [...group.querySelectorAll('.attribute-item')];
      else if (next && /^(UL|OL)$/.test(next.tagName)) items = [...next.querySelectorAll('li')];
      else {
        for (let s = next; s && /^(SPAN|I|EM|A|LI)$/.test(s.tagName); s = s.nextElementSibling) items.push(s);
      }
      if (!items.length) continue;
      out.push({ head, cat, items, box: group || (next && /^(UL|OL)$/.test(next.tagName) && head.parentElement && head.parentElement.children.length <= 3 ? head.parentElement : null) });
    }
    return out;
  }
  function applyBlock(b) {
    b.head.dataset.p6cBlock = '1';
    const key = lc(b.cat);
    const names = b.items.map((el) => origOf(el));
    const need = REPL.nurWenn[key];
    const all = REPL.aus.has(key) || (need && !names.some((n) => lc(n) === lc(need)));
    let shown = 0;
    b.items.forEach((el, i) => {
      el.dataset.p6cItem = '1';
      if (all || struck(names[i])) { hide(el); return; }
      shown++;
      const r = REPL.eintraege[lc(names[i])];
      if (r != null && norm(el.textContent) !== r) setText(el, r);
    });
    if (all || !shown) { hide(b.box || b.head); hide(b.head); b.items.forEach(hide); return; }
    const rc = REPL.kategorien[key];
    if (rc != null && norm(b.head.textContent) !== rc) setText(b.head, rc);
  }
  function applyFields(root) {
    for (const el of root.querySelectorAll('span, b, strong, td, th, dt, label, p, div')) {
      if (el.dataset.p6cField || el.children.length || el.closest(SKIP) || el.closest('[data-p6c-item], [data-p6c-block]')) continue;
      const text = origOf(el);
      if (!text || text.length > 40) continue;
      const colon = /:\s*$/.test(text);
      const canon = REPL.fields.get(lc(text.replace(/\s*:\s*$/, '')));
      if (!canon) continue;
      el.dataset.p6cField = canon;
      const r = REPL.felder[lc(canon)];
      if (r != null) setText(el, r + (colon ? ':' : ''));
      const val = el.nextElementSibling;
      if (val && !val.children.length && !val.closest(SKIP)) {
        const v = origOf(val);
        const parts = v.split(', ');
        const neu = parts.map((x) => REPL.werte[lc(x)] ?? x).join(', ');
        if (neu !== v) setText(val, neu);
      }
    }
  }
  function applyKinky(root) {
    if (!/kinky\.nl$/.test(location.hostname)) return;
    for (const el of root.querySelectorAll('.mogelijkheden b.service_value, #sex-options p, .ad-sex-options p, .contact-options li')) {
      if (el.dataset.p6cItem) continue;
      el.dataset.p6cItem = '1';
      const t = REPL.kinky[lc(origOf(el))];
      if (!t) continue;
      const [cat, item] = t;
      if (REPL.aus.has(lc(cat)) || struck(item)) { hide(el.closest('div') || el); continue; }
      setText(el, `${REPL.eintraege[lc(item)] ?? item} (${REPL.kategorien[lc(cat)] ?? cat})`);
    }
  }
  let replBusy = false;
  function replaceIn(root) {
    if (!REPL || !root || replBusy || translated()) return;
    replBusy = true;
    try {
      if (!document.getElementById('p6c-aus-css')) (document.head || document.documentElement).append(Object.assign(document.createElement('style'), { id: 'p6c-aus-css', textContent: '.p6c-aus{display:none!important}' }));
      blocks(root).forEach(applyBlock);
      applyFields(root);
      applyKinky(root);
    } finally { replBusy = false; }
  }
  let replTimer = 0;
  let replWatching = false;
  function watchReplacements() {
    if (!document.body || replWatching) return;
    replWatching = true;
    replaceIn(document.body);
    new MutationObserver(() => { clearTimeout(replTimer); replTimer = setTimeout(() => replaceIn(document.body), 200); })
      .observe(document.body, { childList: true, subtree: true });
  }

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
    let local = gm('p6c_texts', null);
    const remote = await ha({ kind: 'texts_get' });
    if (!remote) return;
    if (remote.schema && local) { local = { ...local, schema: remote.schema }; gs('p6c_texts', local); }
    const remoteAt = (remote.stand || 0) * 1000;
    if (local && local.pending && local.stand > remoteAt) {
      const r = await ha({ kind: 'texts_put', texte: local.texte, ersetzungen: local.ersetzungen });
      gs('p6c_texts', { ...local, pending: false, stand: (r.stand || 0) * 1000 || local.stand, quelle: 'ha' });
    } else if ((remote.texte || remote.ersetzungen) && (!local || remoteAt > (local.stand || 0))) {
      gs('p6c_texts', { texte: remote.texte, ersetzungen: remote.ersetzungen, stand: remoteAt, quelle: 'ha', schema: remote.schema || null });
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
    if (H === 'beisara.de' || H === 'ac-erotica.de') return (P === '/' || P === '' || P === '/index.html') ? { type: 'haus' } : null;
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
    watchReplacements();
    if (!INFO) { syncTexts().catch(() => {}); return; }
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
  }
  start();
})();
