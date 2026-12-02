// ==UserScript==
// @name         P6 Companion
// @namespace    https://github.com/Schimmelreiter/ha-p6-companion
// @version      1.6.0
// @description  Marks profiles on adult classified sites as "Interessant" / "Besucht" and adds houses as searches – with the Home Assistant integration P6 Companion, or on its own.
// @author       Schimmelreiter
// @license      MIT
// @icon         data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAABmJLR0QA/wD/AP+gvaeTAAALaklEQVR4nNWbeXRU1RnAf/fNkpA9ZCVh3wKigBtLUgRMSlXgsNhK0aOAuCGKQqXQYrUFbbVgD4pCCy4oVIRUFAHlgEAQE0KwISwSIAtICCSThUzIPsvrH0wGJvNmeRMS0985OZn57ne/+91v7vLu8gQe2BI7KkqPZQIwHpn+QAwQ7Snfz4QBKEXmjCyxUyvpd0y8lFbuLoNwlbA9YmS8VctfZMRMQNMm7rY9ZmC9sIhXJ5WnX1JSUAzAl7Ej5yKL5UCnNnexfaiTZV6aYshY0zLBIQD7GaM1xjauQhbPtKt77YQQrAkp0c8bS5q5Waa9UaE6tukdNZXXBgcSPymZkAG9sTQ0Up6ejSEtC2T5ZvvugF9UZwJ7dcUvMhzZZKa+pIya/AtY6hvc5pNl5hijm2QMzG2W2VuArdm/660TkUl3cNfaZfhFhDnIKzJzODJ7CY0VVWrr5RZNJ396zZxC/OQUwgYngHDsvZaGRsoOHOH8hm2Ufpvh1pYs82xzdxAA2yKT4mSNnAcEeONMUJ9ujN79EdpA5SGi4vBx0qfMRbZava+hG+Im3stty17APzbSK/3yQ0fJWfAGtecuulKpt2gt/R8sPnxRArBq5GXeVh6g/wszXFYeIGL4YGKSR3przjVCMHDxU9y9dqnXlQeIHHk793yzjshf3OlKpZPGrHkFQNoSOypKwGNq/IoYOdSzE6NcFu41CfNn0v/FGU7N3Rv0YSGM2PB3Qm9LcKUya2v8sAitn2yeKCO0rrRaIul0nF35MUNXLHLrmDagdTNoTPJIBiyc7VanPOMoFZk51J4vRuPvR1DvbsRPSsa/SxTYxo3hn7zB/tGPYqqucXJRY9FN0EwL7vayQAz01jG/qHCwytRdLCEy6Q6XekVbvuFK9ilvzTogtBqGf/Im+s5hiulNV4xkzfoDp99cR3l6NtU/5lN17DSGtCwKP0glMvEOArrGAqALDgSg7OAPzoZkzJKQRT81zuk7h9Fr1lTO/GM9l7bvU9QxGWu4uHW3GrMOxE9OIahPd8U02Wwh8+GXrk23gC40iJ6PTiJhwSxixyWBLGOurXPI0/vJh9CFBjsbE/TVAl3UOKcPDyF+cgrl6dlkv/A6QX17EDKwjz3d2thE9nNLaao0qjHrQNz4MS7Tir/ay5Wj11qWf0wEo3autf/aAMYTZ526psbfj5iUkVz83OlHidMCEWqc84sMB2DI8t8T0K0LxpN59gA0VRrJevyPVGTmqDHpgJAkokff7SS3msyceetDirfttcs6xcdwfv0X9u9B/XrQfdoDinajxwxXCkCU5G5BpITeFoCGknIK1m5GSNL1tM6hjNi4nFuXzkMb5PWs6mg/PASNwgB66at9nF35scPcfiX7FHnvbrT/CTeDckA3xYbu/ejfTHMLyFu1gcbyK0h+Ood0bVAAfZ6aRmTSnRyavoBGQ4U6+1GdFeVdHriH5PRN7E2abpelZG5BHx5yvWzbgKfGruoA6DuHAmBIOwy2aVGJ0EF9GfTyHLLnvabKvulqraJctlg5tmiFgyxn/t8QumtV6PnYZOImuB47zDXKdlUHoLnJN5Rc22eQ9MoBAIi+dwTa4EDMLiqlRKOh8tpiqkVzLtn9PfVFl5H0OqxNJgCqTxeiCwlEaDVEjBji1m6zvy2RFKXusDlmrq2/ZsBNAPwiw0k++CmRibd7bd5qMlF17LSTvOvUcaQcTqXPM7+1y4ITepGcsZnk9M/sXdPS0EhjWaVT/sojJxTLUx2A5oFG8tNf++8mAAD+sZEkpr5Dj0cmel3G5V0HXab1eeI39gG2IjOHrJmLKT90lJqCIi5t30dayiyqjp9xtvnNd4r2VHeB5kfK4H49MJ7M8xgAAKGRGLpiEdYmE0Wpuzzq//TpDvo9/6jigssvOoK71y4ja/YSLPUNlOxJp2RPult7hn2Z1BRcUExT3QJqfyoGIOqea3O1pwDIFtuSWAiGrlhEyC19PZbRaKigYM0ml+nR945gbNoGes6YTHBCLzT+fuhCgggbnMCgV+YSMWywQ/k/vua0E2ZHfBmTqGr7JnRQX8bs/ZjiL7+lqaqaHtMn2LuDEoXrthA1ehjB/XuCrS8enOh500nS6UhMXUnECM8rT3ec/PMqCv75mct01QFACEIG9OZq3nnuO7kDfViIS1XZYuW7B57EUt/AmL3r7VNm+pTnKD901GNRfhFhJKa+7VWrUaLw/VROvLzSrY76WUCWqc4tQDZbKN3tvu+den0NVcdOc/Xsec59uNUuj5s41quiGiuqODjxGS7tSFPlorXJxPHFb3msPD4F4AYqso67TDvxp7fJX/2p/XvRf64PfqG3er8ANdfWc+SJJRx6+HcYTziP7jdiNZm5+Plu9iZN59z6rW51m1E9C9yI8WSeojx/zSYK121xkNVduNyaojDsy8SwL5PA3t2IHZdEYPc4OsVFY66rp9FQSdXxM5TuzcBkdNr4cEurAlB/yeAkk61W8t7+xEne7aH77Z/dzfOeqC0scjuoqaVVXcA/2nmBIYRw2g2O/WUSg155FoCqnFwK309tTbE3lVYFIPa+Uc5CIejz9PXH1V6PP8iw9W8g6XTUF5eSNXuJ/Vm+I+BzF9D4+9Fr1oOKaf3nz6A6Nx9tYACD/7oAbAuXQ9MX0HC5zHdv2wCfW0D36ROcToWaEZLEne+9SkNpOVU5uVz++gAHJzzd4SqPTw9Ctqe0lMzNdIqPcavXdMVIxkPzMZ482+bnhb7iUwuImzjWY+UB9OGhDF2+ECGpP9hoL3wLgJudl5aEDR1Il/tH+1JMu+BTAMJvv0WVfuy4JF+KaRd8CoCrDUZXNB9VdUTU7whpNQituitDFtv2WUdEdQA0/n6qC6krLlWdp71Q3wI06ntNTb7ydlRHQHVtLHWNinJrY5PLPFXHctUW026oDoDVZLq+z3cDRam77FvlDvpNJpfL5o6AT7OA0m0sw4EjVB4+5iSvPpXfoRY/LfEpALLF0kIgU5GZQ9n3/3XS7ci/Pq1dDjdz9ex5GssqKVcIQPXpwptRRJvhWwtosbApz8gG269tqXMcB66eOdca/9ocnwIghGO20r2ZYNsOq25R4ZrCotb41+aoDoCk06ILuX4Ob66td7iAVJ3r2ORNVdWt9bFNUR0A/5hIh6Pr0j3pDs8A1bkFDvodeQbAlwCEDHI8pWm5wVl9Kt+xADfHZh0BCVC1VdP5rlvtnysyj1H5w0mH9OrcAofdn05dOurLJQDIkgC3r5S0pMv999g/56/+t1N6U6XRoRtEJ49orZNtiUGSEV4f2QQn9CKobw8AavJ/ovTbQ8pWbZcYsV157bAILkkI2etHtRsvMOat2ujyOrxh/2H754gRQ9GFBLXW1bZBFvmSDDu81W9u/g2Xy7i4dY9LvYrMY9fvEOm0N+XmeFsgy/J2SSvpd9jernJLQLcu9lPdgrWbsZpcT29Wk8n+dAgQm5J4s3y+mZhknflryfZe3UeetPvPnwlCYDLWcH7jVx6tG/Zd7wZdf/0res6Y3HqXbyZC/mBqcVaFBCAs4s8gu7zMN2DhE/R4eAIAhv2ZXt37u7zrO/sYIel0DHlzIUPfWuzVpaq2R661mLVLaX4h8rO6oqvTArtfEYLxLVVj7xtF37mPYDJexWS8ipAEFzbt9FiEuaaO0EH9kPR6e96A7nGEDUmgLC0Lq8ljr2szZMTzU8vSD9DyovS22MTVssycn82z9kAW7002pD/X/NXhUTikRD9PCFzfKft/R2Z1qEH34o0ixUO7L6IT5wjBCjVvknVs5FoZsWBKacbalimKi6Ephow1wiL6Aeu8mSI7MGYQ/7JYtP2UKo83L0tsjR8WobHoJsgy44EEkGNsr9B3REoFlIB8RpbZadVZdk4tznL7wsL/AAEqCrTh0/eDAAAAAElFTkSuQmCC
// @match        https://www.kaufmich.com/p/*
// @match        https://kaufmich.com/p/*
// @match        https://*.6profis.de/*
// @match        https://beisara.de/*
// @match        https://*.beisara.de/*
// @match        https://ac-erotica.de/*
// @match        https://*.ac-erotica.de/*
// @match        https://www.kinky.nl/*
// @match        https://kinky.nl/*
// @match        https://www.ladies.de/*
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
  const VER = '1.4.0';
  const gm = (k, d) => { try { const v = GM_getValue(k); return v === undefined ? d : v; } catch (e) { return d; } };
  const gs = (k, v) => { try { GM_setValue(k, v); } catch (e) { /* ignore */ } };

  // ------------------------------------------------------------------ texts (defaults; texte.yaml overrides)
  const DEFAULT_TEXTS = {
    name: 'P6 Companion',
    'status.besucht': 'Besucht',
    'status.besucht_am_datum': 'besucht am {datum}',
    'skript.interessant': 'Interessant',
    'skript.uninteressant': 'Uninteressant',
    'skript.besucht_knopf': 'Besucht …',
    'skript.kommentar': 'Kommentar',
    'skript.unbekannt': 'Noch nicht erfasst',
    'skript.suche_aufnehmen': 'Als Suche aufnehmen',
    'skript.suche_entfernen': 'Suche entfernen',
    'skript.suche_ist': 'Suche „{name}“',
    'skript.suche_uebernehmen': 'In P6 Companion übernehmen',
    'skript.suche_in': 'In P6 Companion: {name}',
    'skript.suche_name': 'Name der Suche in P6 Companion',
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
      new TextEncoder().encode(JSON.stringify({ format: 'p6-companion', v: 1, script: VER, ua: navigator.userAgent, ...obj })));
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
      if (H === '6profis.de' && /^\/__dein-suchergebnis\.php$/.test(P)) return { type: 'liste', sixprofis: true };
      return null;
    }
    if (H === 'beisara.de' || H === 'ac-erotica.de') return (P === '/' || P === '' || P === '/index.html') ? { type: 'haus' } : null;
    if (H === 'kinky.nl') return /\/advertenties\/|\/\d{4,}/.test(P) ? { type: 'profil' } : null;
    if (H === 'ladies.de') {
      const m = /^\/sex-anzeigen\/([a-z0-9-]+)\/[a-z0-9-]+-\d{5,}/.exec(P);
      if (!m) return /\/sex-anzeigen(\/|$)/.test(P) ? { type: 'liste', ladies: true } : null;
      return { type: m[1] === 'bordelle-laufhaeuser' ? 'haus' : 'profil' };
    }
    if (H === 'erobella.com') {
      if (/^\/(?:[a-z]{2}\/)?bordell\/[^/]+\/[^/]+\/?$/.test(P)) return { type: 'haus' };
      const type = [...document.scripts].map((s) => /var pageType = '(\w+)'/.exec(s.textContent || '')).find(Boolean);
      return type && type[1] === 'profile' ? { type: 'profil' } : type && type[1] === 'search' ? { type: 'liste' } : null;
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
  function pageUrl() {
    if (H === 'eronity.com') return `${location.origin}${location.pathname}?n=${encodeURIComponent(new URLSearchParams(location.search).get('n'))}`;
    if (INFO && INFO.type === 'liste') {
      // a search: keep its filters, drop the page number (the integration reads all pages)
      const q = new URLSearchParams(location.search);
      q.delete('page');
      const qs = q.toString();
      return location.origin + location.pathname.replace(/\/seite-\d+\/?$/, '') + (qs ? '?' + qs : '');
    }
    return location.origin + location.pathname;
  }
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
    const cur = all[k] || { name, interessant: false, besucht: false, uninteressant: false, besucht_am: null, kommentar: null };
    const neu = { ...cur, ...patch };
    if (!neu.interessant && !neu.besucht && !neu.uninteressant && !neu.kommentar) delete all[k]; else all[k] = neu;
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
  // 1.6.0: eroNity profile photo (the integration never loads eroNity profiles itself – every load is a visit)
  function ernBild() {
    if (!INFO || !INFO.eronity) return '';
    const im = document.querySelector('.content_box img.modalbox_trigger');
    const u = im && (im.getAttribute('href') || im.getAttribute('src')) || '';
    if (!/\/content\/amateur\//.test(u)) return '';
    try { return new URL(u, location.href).href.replace('/content/amateur/tn240/', '/content/amateur/nity/'); } catch (e) { return ''; }
  }
  async function setState(url, name, patch) {
    try {
      const bild = ernBild();
      const ans = await ha({ kind: 'set', url, name, ...patch, ...(bild ? { bild } : {}) });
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
  // Swinger Companion shares the Fickliste status per eroNity nick ("sc_fl_status", Swinger Companion 0.8.20)
  function scStatus(nick) {
    try { return (JSON.parse(localStorage.getItem('sc_fl_status') || '{}') || {})[String(nick).toLowerCase()] || null; } catch (e) { return null; }
  }

  // ------------------------------------------------------------------ UI
  // icons: p6:nutte, p6:penis_geld, p6:puff (tools/icons/gen_icons.py); pencil from Material Design Icons (Apache 2.0)
  const ICON = {"nutte": "M4.1 2.5A2 2 0 1 1 8.1 2.5A2 2 0 1 1 4.1 2.5ZM4.1 2.3C4 4.6 3.5 6.6 4.1 8.4L5.4 7.9L5.5 4ZM5.2 4.4L7 4.4C8.2 4.8 8.8 5.5 8.6 6.4C8.5 7.2 9.1 7.6 8.8 8.4C8.5 9.1 7.5 9.4 7.4 10.3C7.3 11.3 9.4 12.2 9.4 13.8C9.4 15.6 8.5 17.2 8.7 19.6L9.4 22L10.9 23.2L8.4 23.2L8.1 22.3L7.4 19.8C7.2 18.2 6.8 16.6 6.5 15.6C6.1 17 5.9 18.6 5.1 20L3.9 22.6L4.1 23.2L2.1 23.2L3.1 22.1L3.9 19.6C4.4 17.6 3.9 15.4 4.1 13.6C4.3 12 5.4 11.2 5.3 10C5.2 8.6 4.4 7.6 4.5 6.2C4.5 5.2 4.8 4.7 5.2 4.4ZM8.4 5.9C10.1 6.8 11.1 8.3 11.1 9.6C11 10.6 9.9 11.4 9 12.1L8.4 11.4C9.1 10.8 10 10.2 9.9 9.6C9.8 8.6 9 7.8 8.2 7.2ZM14 5.2A4.6 4.6 0 1 1 23.2 5.2A4.6 4.6 0 1 1 14 5.2ZM20.87 7.47V6.41Q20.58 6.68 20.27 6.82Q19.96 6.95 19.62 6.95Q19.19 6.95 18.89 6.74Q18.59 6.53 18.42 6.12H19.45L19.75 5.45H18.28Q18.28 5.39 18.28 5.34Q18.28 5.29 18.28 5.24Q18.28 5.12 18.28 5.06Q18.28 5 18.29 4.94H19.97L20.26 4.28H18.42Q18.58 3.87 18.88 3.66Q19.19 3.45 19.62 3.45Q19.96 3.45 20.28 3.59Q20.59 3.72 20.87 3.99V2.93Q20.54 2.75 20.19 2.65Q19.83 2.55 19.45 2.55Q18.56 2.55 17.95 3Q17.34 3.44 17.08 4.28H16.63L16.33 4.94H16.97Q16.97 4.99 16.96 5.05Q16.96 5.1 16.96 5.2Q16.96 5.3 16.96 5.35Q16.97 5.4 16.97 5.45H16.63L16.33 6.12H17.08Q17.33 6.95 17.94 7.4Q18.56 7.84 19.45 7.84Q19.83 7.84 20.19 7.75Q20.54 7.65 20.87 7.47Z", "geld": "M5.88 21L5.88 9.88C6.62 9.44 9.38 9.44 10.12 9.88L10.12 21ZM5 9.38C4.62 6.5 6 4.38 8 4.38C10 4.38 11.38 6.5 11 9.38C9.62 8.81 6.38 8.81 5 9.38ZM7.85 5.88L8.15 5.88L8.22 4.44L7.78 4.44ZM3 21.38A2.62 2.62 0 1 1 8.25 21.38A2.62 2.62 0 1 1 3 21.38ZM7.75 21.38A2.62 2.62 0 1 1 13 21.38A2.62 2.62 0 1 1 7.75 21.38ZM13.8 6A4.6 4.6 0 1 1 23 6A4.6 4.6 0 1 1 13.8 6ZM20.67 8.27V7.21Q20.38 7.48 20.07 7.62Q19.76 7.75 19.42 7.75Q18.99 7.75 18.69 7.54Q18.39 7.33 18.22 6.92H19.25L19.55 6.25H18.08Q18.08 6.19 18.08 6.14Q18.08 6.09 18.08 6.04Q18.08 5.92 18.08 5.86Q18.08 5.8 18.09 5.74H19.77L20.06 5.08H18.22Q18.38 4.67 18.68 4.46Q18.99 4.25 19.42 4.25Q19.76 4.25 20.08 4.39Q20.39 4.52 20.67 4.79V3.73Q20.34 3.55 19.99 3.45Q19.63 3.36 19.25 3.36Q18.36 3.36 17.75 3.8Q17.14 4.24 16.88 5.08H16.43L16.13 5.74H16.77Q16.77 5.79 16.76 5.85Q16.76 5.9 16.76 6Q16.76 6.1 16.76 6.15Q16.77 6.2 16.77 6.25H16.43L16.13 6.92H16.88Q17.13 7.75 17.74 8.2Q18.36 8.64 19.25 8.64Q19.63 8.64 19.99 8.55Q20.34 8.45 20.67 8.27Z", "puff": "M17.8 2.4L23.9 8.4L23.9 9.6L23 9.6L23 23.2L12.6 23.2L12.6 9.6L11.7 9.6L11.7 8.4ZM19.77 15.77V14.85Q19.52 15.09 19.25 15.2Q18.98 15.32 18.69 15.32Q18.32 15.32 18.06 15.14Q17.8 14.96 17.65 14.6H18.53L18.8 14.02H17.53Q17.52 13.97 17.52 13.92Q17.52 13.88 17.52 13.84Q17.52 13.73 17.52 13.68Q17.52 13.62 17.53 13.58H18.99L19.25 13H17.65Q17.78 12.65 18.05 12.46Q18.31 12.28 18.69 12.28Q18.98 12.28 19.26 12.4Q19.53 12.52 19.77 12.75V11.83Q19.49 11.67 19.18 11.58Q18.87 11.5 18.54 11.5Q17.76 11.5 17.23 11.88Q16.7 12.27 16.47 13H16.09L15.83 13.58H16.38Q16.38 13.62 16.38 13.67Q16.38 13.72 16.38 13.8Q16.38 13.88 16.38 13.93Q16.38 13.98 16.38 14.02H16.09L15.83 14.6H16.47Q16.7 15.32 17.23 15.71Q17.76 16.1 18.54 16.1Q18.87 16.1 19.18 16.02Q19.49 15.93 19.77 15.77ZM17.3 18.6A1 1 0 0 0 16.3 19.6V22.2A1 1 0 0 0 17.3 23.2H18.3A1 1 0 0 0 19.3 22.2V19.6A1 1 0 0 0 18.3 18.6ZM16.7 6.9A1.1 1.1 0 1 0 18.9 6.9A1.1 1.1 0 1 0 16.7 6.9ZM3.55 3.5A1.84 1.84 0 1 1 7.23 3.5A1.84 1.84 0 1 1 3.55 3.5ZM3.55 3.32C3.46 5.43 3 7.27 3.55 8.93L4.75 8.47L4.84 4.88ZM4.56 5.25L6.22 5.25C7.32 5.62 7.88 6.26 7.69 7.09C7.6 7.82 8.15 8.19 7.88 8.93C7.6 9.57 6.68 9.85 6.59 10.68C6.5 11.6 8.43 12.42 8.43 13.9C8.43 15.55 7.6 17.02 7.78 19.23L8.43 21.44L9.81 22.54L7.51 22.54L7.23 21.72L6.59 19.42C6.4 17.94 6.04 16.47 5.76 15.55C5.39 16.84 5.21 18.31 4.47 19.6L3.37 21.99L3.55 22.54L1.71 22.54L2.63 21.53L3.37 19.23C3.83 17.39 3.37 15.37 3.55 13.71C3.74 12.24 4.75 11.5 4.66 10.4C4.56 9.11 3.83 8.19 3.92 6.9C3.92 5.98 4.2 5.52 4.56 5.25ZM7.51 6.63C9.07 7.46 9.99 8.84 9.99 10.03C9.9 10.95 8.89 11.69 8.06 12.33L7.51 11.69C8.15 11.14 8.98 10.58 8.89 10.03C8.8 9.11 8.06 8.38 7.32 7.82Z", "stift": "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"};
  // thumb down (Material Design Icons, Apache 2.0)
  ICON.daumen = 'M19,15V3H23V15H19M15,3A2,2 0 0,1 17,5V15C17,15.55 16.78,16.05 16.41,16.41L9.83,23L8.77,21.94C8.5,21.67 8.33,21.3 8.33,20.88L8.36,20.57L9.31,16H3C1.89,16 1,15.1 1,14V12C1,11.74 1.05,11.5 1.14,11.27L4.16,4.22C4.46,3.5 5.17,3 6,3H15M15,5H5.97L3,12V14H11.78L10.65,19.32L15,14.97V5Z';
  const svg = (name, size, color) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" style="flex:none" aria-hidden="true"><path fill="${color || 'currentColor'}" d="${ICON[name]}"/></svg>`;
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
    #p6c-box.p6c-ern { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin: 6px 0 10px; padding: 8px 12px; max-width: none;
      background: #24262b; color: #e4e4e7; border: 1px solid #3a3d44; border-left: 4px solid #d81b60; border-radius: 8px; box-shadow: none;
      font: 14px Roboto, Arial, sans-serif; position: static; }
    #p6c-box.p6c-ern .p6c-schild { font: bold 11px Roboto, Arial, sans-serif; padding: 2px 6px; border-radius: 3px; background: #d81b60; color: #fff; white-space: nowrap; }
    #p6c-box.p6c-ern .p6c-stand { margin: 0; }
    #p6c-box.p6c-ern .p6c-fehler { margin: 0; flex-basis: 100%; }
    #p6c-box.p6c-ern button { display: inline-flex; align-items: center; gap: 7px; padding: 5px 12px; margin: 0; background: #2d3036; color: #e4e4e7;
      border: 1px solid #3a3d44; border-radius: 6px; font: 14px Roboto, Arial, sans-serif; white-space: nowrap; }
    #p6c-box.p6c-ern button:hover { border-color: #faa900; color: #fff; }
    #p6c-box.p6c-ern button.p6c-an { border-color: #d81b60; background: #3a2230; color: #fff; }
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

  // a choice of several buttons: resolves with the value of the button (null: cancelled)
  function dialogChoice(title, lines, buttons) {
    return new Promise((resolve) => {
      const wrap = el('div', { id: 'p6c-dlg' });
      const close = (v) => { wrap.remove(); resolve(v); };
      const form = el('form', { onsubmit: (e) => e.preventDefault() },
        el('strong', { text: title }), ...lines.map((t) => el('p', { text: t, style: 'margin:8px 0' })),
        el('div', { class: 'p6c-knoepfe' }, ...buttons.map((b) => el('button', { type: 'button', text: b.text, onclick: () => close(b.value) }))));
      wrap.addEventListener('click', (e) => { if (e.target === wrap) close(null); });
      wrap.append(form);
      document.body.append(wrap);
    });
  }

  const INFO = pageInfo();
  let URL_ = '';
  let NAME = '';
  function knopf(icon, text, on, onclick) {
    const b = el('button', { type: 'button', class: on ? 'p6c-an' : '', onclick });
    b.innerHTML = svg(icon, 16, on ? '#ff5c7a' : null);
    b.append(el('span', { text }));
    return b;
  }
  function render() {
    if (!INFO) return;
    let box = document.getElementById('p6c-box');
    if (!box) {
      box = el('div', { id: 'p6c-box' });
      const scBox = INFO.eronity && document.querySelector('.ern-fl-profil');
      const h3 = INFO.eronity && document.querySelector('.content_box h3');
      if (scBox || h3) { box.classList.add('p6c-inline'); (scBox || h3).after(box); } else document.body.append(box);
    }
    // on eroNity a row like the Swinger Companion's (Opa-Schutz, Fickliste)
    const row = !!INFO.eronity;
    box.classList.toggle('p6c-ern', row);
    const s = STATE || { known: false };
    const onHa = !!haAddress(gm('p6c_ha', ''));
    const marked = !!(s.interessant || s.besucht);
    const kids = [];
    if (row) {
      const ic = el('span', { style: 'display:inline-flex' });
      ic.innerHTML = svg(INFO.type === 'haus' ? 'puff' : 'nutte', 26, marked || s.search ? '#e0244f' : '#c9cbd1');
      kids.push(ic, el('span', { class: 'p6c-schild', text: T('name') + (onHa ? '' : ' · ' + T('skript.ohne_ha')) }));
    } else {
      kids.push(el('div', { class: 'p6c-kopf' }, el('span', { text: T('name') }), onHa ? null : el('small', { text: T('skript.ohne_ha') })));
      if (!box.classList.contains('p6c-inline')) kids.push(el('span', { class: 'p6c-zu', text: '×', title: 'ausblenden', onclick: () => box.remove() }));
    }
    if (ERR) kids.push(el('div', { class: 'p6c-fehler', text: ERR }));
    if (INFO.type === 'liste') {
      if (!onHa) { box.remove(); return; }  // searches need Home Assistant
      if (INFO.ladies && placeLadiesButton(s)) { box.remove(); return; }
      if (INFO.sixprofis && placeSixprofisButton(s)) { box.remove(); return; }
      kids.push(el('div', { class: 'p6c-stand', text: s.search ? T('skript.suche_ist', { name: s.search }) : '' }));
      kids.push(knopf('puff', s.search ? T('skript.suche_entfernen') : T('skript.suche_uebernehmen'), !!s.search, toggleSearch));
    } else if (INFO.type === 'haus') {
      kids.push(el('div', { class: 'p6c-stand', text: s.search ? T('skript.suche_ist', { name: s.search }) : '' }));
      if (onHa) kids.push(knopf('puff', s.search ? T('skript.suche_entfernen') : T('skript.suche_aufnehmen'), !!s.search, toggleSearch));
    } else {
      const parts = [];
      if (!s.known) parts.push(T('skript.unbekannt'));
      if (s.interessant) parts.push(T('skript.interessant'));
      if (s.uninteressant) parts.push(T('skript.uninteressant'));
      if (s.besucht) parts.push(s.besucht_am ? T('status.besucht_am_datum', { datum: new Date(s.besucht_am).toLocaleDateString('de-DE') }) : T('status.besucht'));
      if (s.kommentar) parts.push('„' + s.kommentar + '“');
      kids.push(el('div', { class: 'p6c-stand', text: parts.join(' · ') }));
      kids.push(knopf('nutte', T('skript.interessant'), !!s.interessant, () => change({ interessant: !s.interessant })));
      kids.push(knopf('geld', T('skript.besucht_knopf'), !!s.besucht, visit));
      kids.push(knopf('stift', T('skript.kommentar'), !!s.kommentar, comment));
      kids.push(knopf('daumen', T('skript.uninteressant'), !!s.uninteressant, () => change({ uninteressant: !s.uninteressant })));
    }
    box.replaceChildren(...kids);
  }
  async function change(patch) {
    const before = STATE;
    // eroNity: newly marked here while on the Swinger Companion Fickliste -> keep in both lists / move / cancel
    let sc;
    const marks = (patch.interessant || patch.besucht) && !isMarked(before);
    const st = INFO.eronity && marks && scStatus(NAME);
    if (st) {
      sc = await dialogChoice(T('name'), [`${NAME} steht auf der Fickliste des Swinger Companion.`,
        `„Verschieben“ markiert ${NAME} hier und nimmt sie von der Fickliste.`],
      [{ text: 'In beiden Listen führen', value: 'beide' }, { text: 'Verschieben', value: 'verschieben' }, { text: T('skript.abbrechen'), value: null }]);
      if (!sc) return;
    }
    STATE = await setState(URL_, NAME, patch);
    afterChange(before, sc);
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
  function placeLadiesButton(s) {
    // ladies.de: next to its own "Suche speichern", in the same style
    const save = document.getElementById('save-filter-options-button');
    if (!save) return false;
    let b = document.getElementById('p6c-suche');
    if (!b) {
      b = el('button', { id: 'p6c-suche', type: 'button', class: save.className.replace(/\bsave-filter-button\b/, '').trim(), style: 'margin-right:8px', onclick: toggleSearch });
      save.before(b);
    }
    b.textContent = s.search ? T('skript.suche_in', { name: s.search }) : T('skript.suche_uebernehmen');
    b.title = s.search ? T('skript.suche_entfernen') : '';
    return true;
  }
  function placeSixprofisButton(s) {
    // 6profis search result: left of its "Filter" link, looking like it
    const filter = [...document.querySelectorAll('.suche_top a')].find((a) => /Filter/.test(a.textContent));
    if (!filter) return false;
    let b = document.getElementById('p6c-suche');
    if (!b) {
      b = el('button', { id: 'p6c-suche', type: 'button', onclick: toggleSearch });
      const cs = getComputedStyle(filter);
      for (const k of ['color', 'backgroundColor', 'font', 'padding', 'borderRadius', 'border', 'lineHeight', 'textTransform', 'letterSpacing']) b.style[k] = cs[k];
      b.style.marginRight = '8px';
      b.style.cursor = 'pointer';
      filter.before(b);
    }
    b.textContent = s.search ? T('skript.suche_in', { name: s.search }) : T('skript.suche_uebernehmen');
    b.title = s.search ? T('skript.suche_entfernen') : '';
    return true;
  }

  // 6profis: the filters of an (old, saved) detail search are not shown by the page any more -> chips.
  // Codes found by comparing results with known sedcards (12/2026). A range (alter, groesse, koerbchen, konfektion)
  // only counts with <name>_auswahl=1; alter in years, groesse in cm, koerbchen 1=A, konfektion 1=30 (8=44).
  const SIXP = {
    pelo: { pe_0: 'Girls', pe_1: 'Trans', pe_2: 'Boys', pe_3: 'Paare', i_alle: 'Alle', l_alle: 'Locations & Agenturen' },
    inra: { 0: 'komplett rasiert', 1: 'teilrasiert', 2: 'nicht rasiert', 3: 'keine Angabe' },
    haty: { 1: 'europäisch', 2: 'südländisch', 3: 'asiatisch', 4: 'afrikanisch', 6: 'keine Angabe' },
    koerbchen: (n) => 'ABCDEFGHIJK'[Number(n) - 1] || n,
    konfektion: (n) => (Number(n) > 0 ? String(28 + 2 * Number(n)) : n),
  };
  // Ranges: a checked range is sent with <name>_auswahl=1 (6profis ignores it otherwise), an unchecked one is dropped.
  const SIXP_BEREICHE = [
    { name: 'alter', label: 'Alter', min: 18, max: 70, einheit: 'Jahre' },
    { name: 'groesse', label: 'Größe', min: 140, max: 200, einheit: 'cm' },
    { name: 'koerbchen', label: 'Körbchen', min: 1, max: 11, wert: SIXP.koerbchen },
    { name: 'konfektion', label: 'Konfektion', min: 1, max: 16, wert: SIXP.konfektion },
  ];
  // the search address from the panel's values (page number dropped)
  function sixprofisUrl(form, href = location.href) {
    const u = new URL(href);
    u.searchParams.delete('page');
    for (const b of SIXP_BEREICHE) {
      for (const k of ['_auswahl', '_von', '_bis']) u.searchParams.delete(b.name + k);
      if (!form[b.name] || !form[b.name].an) continue;
      const lo = Math.min(form[b.name].von, form[b.name].bis), hi = Math.max(form[b.name].von, form[b.name].bis);
      u.searchParams.set(b.name + '_auswahl', '1');
      u.searchParams.set(b.name + '_von', String(lo));
      u.searchParams.set(b.name + '_bis', String(hi));
    }
    if (form.inra != null) u.searchParams.set('inra', form.inra);
    if (form.haty) {
      for (const k of Object.keys(SIXP.haty)) {
        if (form.haty.includes(k)) u.searchParams.set('haty_' + k, '1'); else u.searchParams.delete('haty_' + k);
      }
    }
    return u.href;
  }
  // "Filter anwenden": a P6 search with the old address moves to the new one (same name), then the page loads it
  async function sixprofisApply(form) {
    const old = pageUrl();
    const neu = sixprofisUrl(form);
    if (gm('p6c_ha', '')) {
      try {
        const st = (await ha({ kind: 'status', urls: [old] })).results[old];
        if (st && st.search && sixprofisUrl(form, old) !== old) {
          await ha({ kind: 'search', url: old, action: 'remove' });
          await ha({ kind: 'search', url: sixprofisUrl(form, old), name: st.search, action: 'add' });
        }
      } catch (e) { toast(e.message); }
    }
    (window.p6cGo || ((u) => location.assign(u)))(neu); // p6cGo: test hook
  }
  // Controls for the filters 6profis no longer offers, in its own filter list (section.search_vorlieben, shown and
  // hidden by its "Filter" button) and in its style: heading + entries. Every change is also written into the
  // page's search form (#form1) as hidden fields, so 6profis' own search button keeps them too.
  function sixprofisPanel() {
    const list = document.querySelector('section.search_vorlieben');
    if (!list || document.getElementById('p6c-filter')) return null;
    const q = new URLSearchParams(location.search);
    const state = { inra: q.get('inra') ?? '-1', haty: Object.keys(SIXP.haty).filter((k) => q.get('haty_' + k) === '1') };
    const ranges = {};
    const sel = 'background:transparent;color:inherit;color-scheme:dark;border:1px solid rgba(127,127,127,.6);border-radius:14px;padding:3px 8px;margin:0 4px 6px 0;font:inherit';
    const wrap = el('div', { id: 'p6c-filter' });
    for (const b of SIXP_BEREICHE) {
      const has = q.get(b.name + '_von') || q.get(b.name + '_bis');
      const values = [];
      for (let n = b.min; n <= b.max; n += (b.name === 'groesse' ? 5 : 1)) values.push(n);
      const pick = (key, dflt) => {
        const s = el('select', { style: sel, 'data-p6c': b.name + key });
        s.append(el('option', { value: '', text: key === '_von' ? 'ab egal' : 'bis egal' }));
        for (const n of values) s.append(el('option', { value: String(n), text: (key === '_von' ? 'ab ' : 'bis ') + (b.wert ? b.wert(n) : n) + (b.einheit ? ' ' + b.einheit : '') }));
        const v = q.get(b.name + key);
        if (has && v != null) {
          if (!values.includes(Number(v))) s.append(el('option', { value: v, text: (key === '_von' ? 'ab ' : 'bis ') + (b.wert ? b.wert(v) : v) }));
          s.value = v;
        }
        s.addEventListener('change', sync);
        return s;
      };
      const von = pick('_von'), bis = pick('_bis');
      ranges[b.name] = () => ({ an: !!(von.value || bis.value), von: Number(von.value || b.min), bis: Number(bis.value || ({ alter: 99, groesse: 250 }[b.name] || b.max)) });
      wrap.append(el('div', {}, el('h4', { text: b.label }), von, bis));
    }
    // one of several (Intimrasur) / several (Hauttyp): entries like 6profis' own
    const entry = (text, on, click) => {
      const a = el('a', { href: '#', text, class: on ? 'search_vorlieben_active' : '' });
      a.addEventListener('click', (e) => { e.preventDefault(); click(); });
      return a;
    };
    const inraBox = el('div', {}, el('h4', { text: 'Intimrasur' }));
    const drawInra = () => inraBox.replaceChildren(el('h4', { text: 'Intimrasur' }), ...Object.entries(SIXP.inra).map(([k, v]) =>
      entry(v, state.inra === k, () => { state.inra = state.inra === k ? '-1' : k; drawInra(); sync(); })));
    const hatyBox = el('div');
    const drawHaty = () => hatyBox.replaceChildren(el('h4', { text: 'Hauttyp' }), ...Object.entries(SIXP.haty).map(([k, v]) =>
      entry(v, state.haty.includes(k), () => {
        state.haty = state.haty.includes(k) ? state.haty.filter((x) => x !== k) : [...state.haty, k];
        drawHaty(); sync();
      })));
    drawInra(); drawHaty();
    const apply = entry('Filter anwenden', true, () => sixprofisApply(form()));
    apply.id = 'p6c-anwenden';
    wrap.append(inraBox, hatyBox, el('div', {}, apply));
    function form() {
      const f = { inra: state.inra, haty: state.haty };
      for (const b of SIXP_BEREICHE) f[b.name] = ranges[b.name]();
      return f;
    }
    // hidden fields in 6profis' search form
    function sync() {
      const f1 = document.getElementById('form1');
      if (!f1) return;
      f1.querySelectorAll('input.p6c-feld').forEach((x) => x.remove());
      const target = new URL(sixprofisUrl(form())).searchParams;
      const names = [...SIXP_BEREICHE.flatMap((b) => ['_auswahl', '_von', '_bis'].map((k) => b.name + k)), 'inra', ...Object.keys(SIXP.haty).map((k) => 'haty_' + k)];
      for (const n of names) {
        f1.querySelectorAll(`input[name="${n}"]:not(.p6c-feld)`).forEach((x) => x.remove());
        if (target.has(n)) f1.append(el('input', { type: 'hidden', class: 'p6c-feld', name: n, value: target.get(n) }));
      }
    }
    list.prepend(wrap);
    sync();
    return wrap;
  }
  function sixprofisFilters() {
    const q = new URLSearchParams(location.search);
    const chips = [];
    const add = (text, aktiv = true) => chips.push({ text, aktiv });
    if (q.get('suche')) add('Ort: ' + q.get('suche'));
    if (q.get('umkreis')) add('Umkreis: ' + q.get('umkreis') + ' km');
    for (const p of (q.get('pelo') || '').split(',').filter(Boolean)) add(SIXP.pelo[p] || p.replace(/^l_/, ''));
    if (q.get('sonder')) add(q.get('sonder'));
    const haty = [...q.keys()].filter((k) => /^haty_\d+$/.test(k) && q.get(k) === '1').map((k) => SIXP.haty[k.slice(5)] || 'Code ' + k.slice(5));
    if (haty.length) add('Hauttyp: ' + haty.join(', '));
    const inra = q.get('inra');
    if (inra != null && inra !== '-1') add('Intimrasur: ' + (SIXP.inra[inra] || 'Code ' + inra));
    for (const k of [...q.keys()].filter((k) => k.startsWith('s_'))) add(k.slice(2));
    const range = (name, label, unit = '', wert = (x) => x) => {
      const a = q.get(name + '_von'), b = q.get(name + '_bis');
      if (a || b) add(`${label}: ${a ? wert(a) : '…'}–${b ? wert(b) : '…'}${unit}`, q.get(name + '_auswahl') === '1');
    };
    range('alter', 'Alter'); range('groesse', 'Größe', ' cm');
    range('koerbchen', 'Körbchen', '', SIXP.koerbchen); range('konfektion', 'Konfektion', '', SIXP.konfektion);
    for (const k of ['tattoos', 'piercings', 'sprache', 'raucher']) if (q.get(k) && q.get(k) !== 'egal') add(`${k}: ${q.get(k)}`);
    return chips;
  }
  function showSixprofisFilters() {
    const bar = document.querySelector('section.search_chips');
    if (!bar || document.getElementById('p6c-chips')) return;
    const chips = sixprofisFilters();
    const wrap = el('div', { id: 'p6c-chips', style: 'display:flex;flex-wrap:wrap;gap:6px;margin:6px 0' });
    for (const c of chips) {
      wrap.append(el('span', {
        text: c.text, title: c.aktiv ? '' : 'Steht in der Adresse, wirkt aber nicht: unter „Filter“ prüfen und mit „Filter anwenden“ übernehmen',
        style: `display:inline-block;padding:3px 10px;border-radius:14px;font-size:13px;border:1px solid ${c.aktiv ? '#d81b60' : '#777'};`
          + `color:${c.aktiv ? '#fff' : '#999'};background:${c.aktiv ? '#d81b60' : 'transparent'};${c.aktiv ? '' : 'text-decoration:line-through;'}`,
      }));
    }
    bar.prepend(wrap);
    sixprofisPanel();
  }
  async function toggleSearch() {
    try {
      const add = !(STATE && STATE.search);
      let name = NAME;
      if (add && INFO.type === 'liste') {
        name = prompt(T('skript.suche_name'), NAME);
        if (name === null || !name.trim()) return;
      } else if (!add && INFO.type === 'liste' && !confirm(`${T('skript.suche_entfernen')}: ${STATE.search}?`)) return;
      const ans = await ha({ kind: 'search', url: URL_, name: name.trim(), action: add ? 'add' : 'remove' });
      STATE = { ...(STATE || {}), search: ans.result.search };
      toast(STATE.search ? T('skript.suche_ist', { name: STATE.search }) : T('skript.suche_entfernen'));
    } catch (e) { toast(e.message); }
    render();
  }
  function afterChange(before, sc) {
    if (!INFO.eronity) return;
    const marked = isMarked(STATE);
    eronityNicks(NAME, marked);
    if (marked && !isMarked(before)) document.dispatchEvent(new CustomEvent('p6c-markiert', { detail: JSON.stringify({ nick: NAME, sc }) }));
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
    if (INFO.sixprofis) showSixprofisFilters();
    URL_ = pageUrl();
    NAME = pageName(INFO);
    syncTexts().catch(() => {}).then(render);
    STATE = await loadState(URL_);
    if (INFO.eronity) eronityNicks(NAME, isMarked(STATE));
    // known on eroNity: send the profile photo (Home Assistant keeps it only while it has no other picture)
    if (INFO.eronity && STATE && STATE.known && ernBild() && gm('p6c_ha', '')) {
      ha({ kind: 'set', url: URL_, bild: ernBild() }).catch(() => {});
    }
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
        // Swinger Companion 0.8.20 asks itself (keep in both lists / move / cancel) and says what was chosen
        if (d.p6 === 'beide') return;
        if (d.p6 === 'verschieben' || confirm(`${NAME} ist jetzt auf der Fickliste. Aus den P6-Listen (Interessant/Besucht) nehmen?`)) await change({ interessant: false, besucht: false });
      });
    }
  }
  start();
})();
