// Run: npm i jsdom js-yaml@4.1.0 && node tests/js/p6-userscript.test.mjs
// Mock test of userscripts/p6-companion.user.js in jsdom: local mode, Home Assistant mode (fake encrypted webhook),
// house search, texts (HA first, file upload goes to HA), eroNity events.
import { JSDOM } from 'jsdom';
import fs from 'node:fs';
import crypto from 'node:crypto';
import jsyaml from 'js-yaml';
import assert from 'node:assert/strict';

const SRC = fs.readFileSync(new URL('../../userscripts/p6-companion.user.js', import.meta.url), 'utf8');
const KEY = crypto.randomBytes(32);
const KEY_B64U = KEY.toString('base64url');
const HA = `https://ha.example/api/webhook/abc123#${KEY_B64U}`;

function fakeHa(db) {
  const dec = (body) => {
    const iv = Buffer.from(body.iv, 'base64'); const data = Buffer.from(body.data, 'base64');
    const d = crypto.createDecipheriv('aes-256-gcm', KEY, iv); d.setAuthTag(data.subarray(-16));
    return JSON.parse(Buffer.concat([d.update(data.subarray(0, -16)), d.final()]).toString());
  };
  const enc = (obj) => {
    const iv = crypto.randomBytes(12); const c = crypto.createCipheriv('aes-256-gcm', KEY, iv);
    const ct = Buffer.concat([c.update(JSON.stringify(obj)), c.final(), c.getAuthTag()]);
    return { v: 1, iv: iv.toString('base64'), data: ct.toString('base64') };
  };
  return (req) => {
    const p = dec(JSON.parse(req.data));
    db.calls.push(p.kind);
    assert.equal(p.format, 'p6-companion');
    assert.ok(p.ua && p.ua.length > 5, 'User-Agent sent along');
    let ans;
    const st = (u) => db.models[u] ? { known: true, ...db.models[u], search: db.searches[u] || null } : { known: false, search: db.searches[u] || null };
    if (p.kind === 'status') ans = { results: Object.fromEntries(p.urls.map((u) => [u, st(u)])) };
    else if (p.kind === 'set') { db.models[p.url] = { ...(db.models[p.url] || { interessant: false, besucht: false }), ...Object.fromEntries(Object.entries(p).filter(([k]) => ['interessant', 'besucht', 'besucht_am', 'kommentar'].includes(k))) }; if (p.bild) db.bilder.push(p.bild); ans = { result: st(p.url) }; }
    else if (p.kind === 'search') { if (p.action === 'add') db.searches[p.url] = p.name; else delete db.searches[p.url]; ans = { result: { known: false, search: db.searches[p.url] || null } }; }
    else if (p.kind === 'texts_get') ans = { stand: db.textStand, texte: db.texte, ersetzungen: null };
    else if (p.kind === 'texts_put') { db.texte = p.texte || db.texte; db.textStand = Math.floor(Date.now() / 1000) + 1; ans = { stand: db.textStand }; }
    setTimeout(() => req.onload({ status: 200, responseText: JSON.stringify(enc({ ok: true, ...ans })) }), 0);
  };
}

async function page(url, html, { store = {}, ha = null, prompts = [], confirms = [] } = {}) {
  const dom = new JSDOM(html, { url, runScripts: 'outside-only', pretendToBeVisual: true });
  const w = dom.window;
  const menu = {};
  Object.assign(w, {
    jsyaml, crypto: globalThis.crypto, TextEncoder, TextDecoder,
    GM_getValue: (k) => store[k], GM_setValue: (k, v) => { store[k] = JSON.parse(JSON.stringify(v)); },
    GM_registerMenuCommand: (n, f) => { menu[n] = f; },
    GM_xmlhttpRequest: (req) => { if (!ha) return req.onerror(); ha(req); },
    prompt: () => prompts.shift() ?? null, confirm: () => confirms.shift() ?? false, alert: () => {},
  });
  Object.defineProperty(w, 'crypto', { value: globalThis.crypto, configurable: true });
  w.eval(SRC);
  await new Promise((r) => setTimeout(r, 60));
  return { w, d: w.document, store, menu };
}
const tick = () => new Promise((r) => setTimeout(r, 40));
const box = (d) => d.getElementById('p6c-box');
const btn = (d, t) => [...box(d).querySelectorAll('button')].find((b) => b.textContent.includes(t));

const LADIES = 'https://www.ladies.de/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222';
const PROFILE_HTML = '<html><head><title>x</title></head><body><h1>Bella</h1></body></html>';

// 1) local mode (no Home Assistant): mark, visit dialog, comment
{
  const { d, store, w } = await page(LADIES, PROFILE_HTML, { prompts: ['sehr nett'] });
  assert.ok(box(d), 'badge shown');
  assert.match(box(d).textContent, /ohne Home Assistant/);
  assert.match(box(d).textContent, /Noch nicht erfasst/);
  btn(d, 'Interessant').click(); await tick();
  assert.equal(store.p6c_local['https://ladies.de/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222'].interessant, true);
  btn(d, 'Uninteressant').click(); await tick();
  assert.equal(store.p6c_local['https://ladies.de/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222'].uninteressant, true);
  assert.match(box(d).textContent, /Uninteressant/);
  btn(d, 'Uninteressant').click(); await tick();
  btn(d, 'Besucht').click(); await tick();
  const dlg = d.getElementById('p6c-dlg');
  dlg.querySelector('input[type=date]').value = '2026-11-30';
  dlg.querySelector('form').dispatchEvent(new w.Event('submit', { cancelable: true })); await tick();
  const r = Object.values(store.p6c_local)[0];
  assert.deepEqual([r.besucht, r.besucht_am, r.name], [true, '2026-11-30', 'Bella']);
  assert.match(box(d).textContent, /besucht am 30\.11\.2026/);
  btn(d, 'Kommentar').click(); await tick();
  assert.equal(Object.values(store.p6c_local)[0].kommentar, 'sehr nett');
  console.log('ok local mode');
}

// 2) Home Assistant mode: status from HA, marking goes to HA, texts come from HA
{
  const db = { models: {}, searches: {}, calls: [], texte: 'skript:\n  interessant: Will ich\n', textStand: 1000 };
  const { d, store } = await page(LADIES, PROFILE_HTML, { store: { p6c_ha: HA }, ha: fakeHa(db) });
  await tick();
  await tick(); await tick();
  assert.ok(db.calls.includes('status') && db.calls.includes('texts_get'), db.calls.join() + ' | ' + (box(d)||{}).textContent);
  assert.ok(btn(d, 'Will ich'), 'button text from the texts of Home Assistant');
  btn(d, 'Will ich').click(); await tick();
  assert.equal(db.models[LADIES].interessant, true);
  assert.equal(store.p6c_local, undefined, 'nothing stored locally with Home Assistant');
  console.log('ok ha mode');
}

// 3) house page: add / remove as search
{
  const db = { models: {}, searches: {}, calls: [], texte: null, textStand: 0 };
  const HOUSE = 'https://erobella.com/bordell/deutschland/haus-am-see/';
  const { d } = await page(HOUSE, '<html><body><h1>Haus am See</h1></body></html>', { store: { p6c_ha: HA }, ha: fakeHa(db) });
  btn(d, 'Als Suche aufnehmen').click(); await tick();
  assert.equal(db.searches[HOUSE], 'Haus am See');
  assert.match(box(d).textContent, /Suche „Haus am See“/);
  btn(d, 'Suche entfernen').click(); await tick();
  assert.deepEqual(db.searches, {});
  console.log('ok house search');
}

// 4) file upload (fallback) is passed to Home Assistant and wins
{
  const db = { models: {}, searches: {}, calls: [], texte: 'skript:\n  interessant: Alt\n', textStand: 1000 };
  const { d, menu, w, store } = await page(LADIES, PROFILE_HTML, { store: { p6c_ha: HA }, ha: fakeHa(db) });
  await tick();
  // simulate the file picker
  const origCreate = d.createElement.bind(d);
  d.createElement = (tag) => {
    const e = origCreate(tag);
    if (tag === 'input') e.click = () => {
      Object.defineProperty(e, 'files', { value: [{ name: 'texte.yaml', text: async () => 'skript:\n  interessant: Neu\n' }] });
      e.dispatchEvent(new w.Event('change'));
    };
    return e;
  };
  menu['Texte laden (texte.yaml) …'](); await tick(); await tick();
  assert.match(db.texte, /Neu/);
  assert.ok(btn(d, 'Neu'), 'new texts in use');
  assert.equal(store.p6c_texts.pending, false);
  console.log('ok texts upload');
}

// 5) eroNity: inline after the Swinger Companion box, nick list for the Opa-Schutz, events both ways
{
  const db = { models: {}, searches: {}, calls: [], texte: null, textStand: 0, bilder: [] };
  const html = '<html><body><div class="content_box"><h3>Anna_1</h3><img class="modalbox_trigger" src="/content/amateur/tn240/abcdef123.jpg" href="/content/amateur/nity/abcdef123.jpg"><div class="ern-fl-profil">SC</div></div></body></html>';
  const URL = 'https://www.eronity.com/profil.php?n=Anna_1';
  const { d, w } = await page(URL, html, { store: { p6c_ha: HA }, ha: fakeHa(db), confirms: [true] });
  assert.equal(d.querySelector('.ern-fl-profil').nextElementSibling.id, 'p6c-box', 'inline after the SC box');
  let seen = null;
  d.addEventListener('p6c-markiert', (e) => { seen = JSON.parse(e.detail); });
  btn(d, 'Interessant').click(); await tick();
  assert.deepEqual(seen, { nick: 'Anna_1' });
  assert.equal(db.bilder[0], 'https://www.eronity.com/content/amateur/nity/abcdef123.jpg', '1.6.0: profile photo sent along');
  assert.ok(JSON.parse(w.localStorage.getItem('p6c_nicks')).anna_1);
  d.dispatchEvent(new w.CustomEvent('sc-fickliste', { detail: JSON.stringify({ nick: 'Anna_1', status: 'want' }) })); await tick();
  assert.equal(db.models[URL].interessant, false, 'taken out after confirming');
  assert.ok(!JSON.parse(w.localStorage.getItem('p6c_nicks')).anna_1);
  // Swinger Companion 0.8.20 asks itself: "beide" keeps the P6 mark, "verschieben" removes it without asking again
  btn(d, 'Interessant').click(); await tick();
  d.dispatchEvent(new w.CustomEvent('sc-fickliste', { detail: JSON.stringify({ nick: 'Anna_1', status: 'want', p6: 'beide' }) })); await tick();
  assert.equal(db.models[URL].interessant, true, 'kept in both lists');
  d.dispatchEvent(new w.CustomEvent('sc-fickliste', { detail: JSON.stringify({ nick: 'Anna_1', status: 'want', p6: 'verschieben' }) })); await tick();
  assert.equal(db.models[URL].interessant, false, 'moved');
  // she is on the Swinger Companion Fickliste: P6 asks first (keep in both / move / cancel)
  w.localStorage.setItem('sc_fl_status', JSON.stringify({ anna_1: 'want' }));
  const choose = async (text) => { await tick(); [...d.querySelectorAll('#p6c-dlg button')].find((x) => x.textContent === text).click(); await tick(); await tick(); };
  seen = null;
  btn(d, 'Interessant').click(); await choose('Abbrechen');
  assert.equal(db.models[URL].interessant, false, 'cancelled: not marked');
  assert.equal(seen, null);
  btn(d, 'Interessant').click(); await choose('Verschieben');
  assert.equal(db.models[URL].interessant, true);
  assert.deepEqual(seen, { nick: 'Anna_1', sc: 'verschieben' }, 'Swinger Companion takes her off its list');
  // 1.6.0: a known profile sends its photo when the page is opened
  const db2 = { models: { [URL]: { interessant: true, besucht: false } }, searches: {}, calls: [], texte: null, textStand: 0, bilder: [] };
  await page(URL, html, { store: { p6c_ha: HA }, ha: fakeHa(db2) }); await tick();
  assert.deepEqual(db2.bilder, ['https://www.eronity.com/content/amateur/nity/abcdef123.jpg']);
  console.log('ok eronity');
}

// 6) pages that are not profiles stay untouched
{
  const { d } = await page('https://www.ladies.de/aachen/sex-anzeigen/huren-hostessen', '<html><body></body></html>');
  assert.equal(box(d), null);
  console.log('ok no badge on lists');
}

// 7) replacements on the page, by context (invented words only)
{
  const ERS = [
    'felder:', '  Haarfarbe: Feld H', '  Körbchengröße: Feld K', 'werte:', '  komplett rasiert: Wert R', '  englisch: Wert E',
    'kategorien:', '  Französisch: Kategorie F', '  Stellungen: Kategorie S', 'eintraege:', '  Französisch: Eintrag F', '  Spanisch: Eintrag S',
    'streichen:', '  - Rentner*', '  - Intimrasur', '  - 69', 'kategorien_ausblenden:', '  - Zielgruppe', 'kategorien_nur_wenn:', '  AV: AV bei mir',
  ].join('\n');
  const html = `<html><head><title>x</title></head><body>
    <div class="info"><span>Haarfarbe</span><span>blond</span></div>
    <div class="info"><span>BH</span><span>80 B</span></div>
    <div class="info"><span>Intimrasur</span><span>komplett rasiert</span></div>
    <div class="info"><span>Sprachen</span><span>Deutsch, Englisch</span></div>
    <article class="svc"><div class="info-border"><h4>
        Französisch
      </h4><ul><li>Französisch</li></ul></div></article>
    <article class="svc"><div class="info-border"><h4>Stellungen</h4><ul><li>69</li><li>Spanisch</li></ul></div></article>
    <article class="svc"><div class="info-border"><h4>Zielgruppe</h4><ul><li>Herren</li></ul></div></article>
    <article class="svc"><div class="info-border"><h4>Anal</h4><ul><li>A-Massage</li></ul></div></article>
    <article class="svc"><div class="info-border"><h4>Sonstiges</h4><ul><li>GV</li><li>Intimrasur</li><li>Rentnerservice</li></ul></div></article>
    <p>Spanisch ist hier nur ein Wort im Satz.</p></body></html>`;
  const URL = 'https://model-marlene-115709.6profis.de/';
  const { d } = await page(URL, html, { store: { p6c_texts: { texte: null, ersetzungen: ERS, stand: 1 } } });
  const vis = (e) => !e.closest('.p6c-aus');
  const txt = (sel) => [...d.querySelectorAll(sel)].filter(vis).map((e) => e.textContent.trim());
  assert.deepEqual(txt('.info span'), ['Feld H', 'blond', 'Feld K', '80 B', 'Intimrasur', 'Wert R', 'Sprachen', 'Deutsch, Wert E'],
    'field label Intimrasur stays although an entry of that name is struck');
  assert.deepEqual(txt('h4'), ['Kategorie F', 'Kategorie S', 'Sonstiges'], 'Zielgruppe hidden, Anal (= AV) without "AV bei mir" hidden');
  assert.deepEqual(txt('li'), ['Eintrag F', 'Eintrag S', 'GV'], 'same name: category vs entry by context; struck 69, Intimrasur, Rentner*');
  assert.match(d.querySelector('p').textContent, /^Spanisch ist hier/, 'sentences stay');
  const li = d.createElement('li'); li.textContent = 'Spanisch';
  const ul = d.createElement('ul'); ul.append(li);
  const h4 = d.createElement('h4'); h4.textContent = 'Stellungen';
  const div = d.createElement('div'); div.append(h4, ul); d.body.append(div);
  await new Promise((r) => setTimeout(r, 400));
  assert.equal(li.textContent, 'Eintrag S', 'content added later');
  assert.ok(box(d), 'badge on the 6profis model homepage');
  console.log('ok replacements');
}

// 8) ladies.de list page: "In P6 Companion übernehmen" next to "Suche speichern"
{
  const db = { models: {}, searches: {}, calls: [], texte: null, textStand: 0 };
  const LIST = 'https://www.ladies.de/musterstadt/sex-anzeigen/treff:treffen-besuchbar?page=2';
  const html = '<html><head><title>Liste</title></head><body><h1>Treffen in Musterstadt</h1><div class="panel-active-filters">'
    + '<button id="save-filter-options-button" type="button" class="btn btn-outline-dark-blue save-filter-button">Suche speichern</button></div></body></html>';
  const { d } = await page(LIST, html, { store: { p6c_ha: HA }, ha: fakeHa(db), prompts: ['Musterstadt besuchbar'], confirms: [true] });
  await tick();
  const b = d.getElementById('p6c-suche');
  assert.ok(b && b.nextElementSibling.id === 'save-filter-options-button', 'left of "Suche speichern"');
  assert.equal(b.className, 'btn btn-outline-dark-blue');
  assert.equal(box(d), null, 'no corner box on list pages');
  b.click(); await tick(); await tick();
  const key = 'https://www.ladies.de/musterstadt/sex-anzeigen/treff:treffen-besuchbar';
  assert.equal(db.searches[key], 'Musterstadt besuchbar', 'page number dropped, own name');
  assert.equal(d.getElementById('p6c-suche').textContent, 'In P6 Companion: Musterstadt besuchbar');
  d.getElementById('p6c-suche').click(); await tick(); await tick();
  assert.deepEqual(db.searches, {});
  console.log('ok ladies list');
}

// 9) 6profis search result: filters of the address as chips, button left of "Filter", User-Agent sent along
{
  const db = { models: {}, searches: {}, calls: [], texte: null, textStand: 0 };
  const URL = 'https://www.6profis.de/__dein-suchergebnis.php?suche=52134+Musterstadt&action=suche&pelo=pe_0&alter_von=18&alter_bis=36&koerbchen_auswahl=1&koerbchen_von=2&koerbchen_bis=4&konfektion_auswahl=1&konfektion_von=8&konfektion_bis=14&inra=-1&haty_4=1&detailsuch=1';
  const html = '<html><head><title>Dein Suchergebnis</title></head><body><section class="suche_top"><a href="#"><svg></svg>Filter</a></section>'
    + '<form id="form1"><input type="hidden" name="suche" value="x"></form>'
    + '<div class="search_switch" style="display:none;"><section class="search_vorlieben"><div><h4>Stellungen</h4><a href="#" data-service="s_Sixtienine">69</a></div></section></div>'
    + '<section class="search_chips"></section><h1>Dein Suchergebnis</h1></body></html>';
  const seen = [];
  const ha = fakeHa(db);
  const { d } = await page(URL, html, { store: { p6c_ha: HA }, ha: (req) => { seen.push(req); ha(req); }, prompts: ['Musterstadt 6profis'] });
  await tick();
  const chips = [...d.querySelectorAll('#p6c-chips span')].map((c) => [c.textContent, !c.style.textDecoration.includes('line-through')]);
  assert.deepEqual(chips, [['Ort: 52134 Musterstadt', true], ['Girls', true], ['Hauttyp: afrikanisch', true], ['Alter: 18–36', false],
    ['Körbchen: B–D', true], ['Konfektion: 44–56', true]]);
  const b = d.getElementById('p6c-suche');
  assert.ok(b && b.nextElementSibling.textContent.includes('Filter'), 'left of Filter');
  b.click(); await tick(); await tick();
  assert.equal(db.searches[URL], 'Musterstadt 6profis', 'the whole search address is the P6 search');
  // controls inside 6profis' own filter list: prefilled from the address (alter without _auswahl too)
  const w = d.defaultView;
  const f = (k) => d.querySelector(`[data-p6c="${k}"]`);
  const panel = d.getElementById('p6c-filter');
  assert.ok(panel.closest('section.search_vorlieben') && panel.nextElementSibling.querySelector('h4').textContent === 'Stellungen', 'first in the site list');
  assert.equal(f('alter_von').value, '18');
  assert.equal(f('groesse_von').value, '');
  assert.equal(f('konfektion_von').selectedOptions[0].textContent, 'ab 44');
  // hidden fields for 6profis' own search button
  const hidden = () => Object.fromEntries([...d.querySelectorAll('#form1 input.p6c-feld')].map((x) => [x.name, x.value]));
  assert.equal(hidden().alter_auswahl, '1');
  f('groesse_von').value = '155'; f('groesse_von').dispatchEvent(new w.Event('change'));
  f('groesse_bis').value = '170'; f('groesse_bis').dispatchEvent(new w.Event('change'));
  f('koerbchen_von').value = ''; f('koerbchen_von').dispatchEvent(new w.Event('change'));
  f('koerbchen_bis').value = ''; f('koerbchen_bis').dispatchEvent(new w.Event('change'));
  assert.deepEqual([hidden().groesse_von, hidden().groesse_bis, hidden().koerbchen_von], ['155', '170', undefined]);
  const rasiert = [...panel.querySelectorAll('a')].find((a) => a.textContent === 'teilrasiert');
  rasiert.click();
  assert.equal(hidden().inra, '1');
  let went = null;
  w.p6cGo = (u) => { went = u; };
  d.getElementById('p6c-anwenden').click(); await tick(); await tick(); await tick();
  const q = new globalThis.URL(went).searchParams;
  assert.deepEqual([q.get('alter_auswahl'), q.get('alter_von'), q.get('groesse_auswahl'), q.get('groesse_von'), q.get('groesse_bis'), q.get('inra')], ['1', '18', '1', '155', '170', '1']);
  assert.equal(q.get('koerbchen_von'), null, 'range without values dropped');
  assert.equal(q.get('haty_4'), '1');
  assert.equal(db.searches[went], 'Musterstadt 6profis', 'the P6 search moved to the new address');
  assert.equal(db.searches[URL], undefined);
  console.log('ok 6profis search');
}
