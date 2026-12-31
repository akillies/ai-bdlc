// SPDX-License-Identifier: Apache-2.0
// The desk's page. It keeps no state about the business: everything shown is read from the server, and
// every write names an action from the server's closed table. Text is always set as text, never as markup.
'use strict';

const TOKEN = new URLSearchParams(location.search).get('t') || '';
let S = {}; // the server's last answer about the folder
const wins = new Map(); // open windows, by program
const talk = []; // the conversation in the terminal, held only while the page is open
const wizard = { step: 0, name: '', size: '', kinds: [] }; // answers typed in Setup before the folder exists
let zTop = 10;
let minimizeOnUse = false;

// ---------------------------------------------------------------- small tools

function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (['value', 'checked', 'disabled', 'hidden', 'selected'].includes(k)) el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  return add(el, ...kids);
}
const add = (el, ...kids) => { for (const k of kids.flat(3)) if (k !== null && k !== undefined && k !== false) el.append(k); return el; };
const $ = (sel, root) => (root || document).querySelector(sel);
const narrow = () => matchMedia('(max-width:760px)').matches;
const FOCUSABLE = 'button:not(:disabled),input:not(:disabled),textarea,select,[tabindex="0"],iframe';
const LEVELS = ['Observer', 'Junior', 'Senior', 'Principal'];

async function call(path, body) {
  const headers = { 'X-Desk-Token': TOKEN };
  const opt = body === undefined ? { headers } : {
    method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  };
  try {
    return await (await fetch(path, opt)).json();
  } catch (e) {
    return { ok: false, why: 'The desk has stopped answering. The program that runs it may have been closed. Start it again the way it was started today.' };
  }
}

// Icons are drawn here as rectangles on a 32 by 32 grid, in the sixteen colours of the period.
const K = '#000', W = '#fff', G = '#c0c0c0', D = '#808080', NAVY = '#000080', RED = '#ff0000', YEL = '#ffff00';
const box = (x, y, w, ht, fill) => [[x, y, w, ht, K], [x + 1, y + 1, w - 2, ht - 2, fill]];
const ICONS = {
  setup: [...box(3, 2, 20, 16, G), [6, 5, 14, 9, NAVY], ...box(1, 19, 24, 6, G), [4, 21, 6, 1, K],
    ...box(17, 17, 13, 13, K), [20, 18, 7, 4, W], [21, 25, 6, 4, G]],
  brief: [[12, 4, 8, 2, K], [12, 4, 2, 6, K], [18, 4, 2, 6, K], ...box(3, 9, 26, 18, '#808000'),
    [3, 16, 26, 1, K], ...box(13, 14, 6, 5, YEL)],
  levers: [...box(1, 1, 30, 30, G), [7, 4, 2, 24, D], [15, 4, 2, 24, D], [23, 4, 2, 24, D],
    ...box(4, 8, 8, 5, RED), ...box(12, 19, 8, 5, '#0000ff'), ...box(20, 12, 8, 5, '#008000')],
  record: [...box(5, 2, 22, 28, G), [5, 15, 22, 1, K], ...box(12, 6, 8, 4, W), ...box(12, 20, 8, 4, W),
    [7, 4, 18, 1, W], [7, 17, 18, 1, W]],
  check: [...box(5, 4, 22, 26, '#808000'), ...box(7, 7, 18, 21, W), ...box(11, 2, 10, 6, G),
    ...[[10, 17], [12, 19], [14, 21], [16, 19], [18, 17], [20, 15], [22, 13]].map(([x, y]) => [x, y, 2, 3, '#008000'])],
  terminal: [...box(2, 3, 28, 20, G), [5, 6, 22, 14, K], [7, 9, 2, 2, '#00ff00'], [9, 11, 2, 2, '#00ff00'],
    [7, 13, 2, 2, '#00ff00'], [13, 14, 6, 2, '#00ff00'], [13, 23, 6, 2, D], ...box(7, 25, 18, 4, G)],
  readme: [...box(6, 2, 20, 28, W), [7, 3, 18, 4, NAVY], [9, 10, 14, 1, K], [9, 14, 14, 1, K],
    [9, 18, 14, 1, K], [9, 22, 9, 1, K]],
  compute: [...[0, 1, 2, 3].flatMap((i) => [[4, 10 + i * 4, 4, 2, D], [24, 10 + i * 4, 4, 2, D],
    [10 + i * 4, 4, 2, 4, D], [10 + i * 4, 24, 2, 4, D]]), ...box(8, 8, 16, 16, '#008080'), [13, 13, 6, 6, YEL]],
  people: [...box(6, 4, 8, 8, YEL), ...box(3, 13, 14, 15, NAVY), ...box(19, 7, 8, 8, YEL),
    ...box(16, 16, 14, 12, '#800000')],
  trust: [...box(2, 20, 8, 10, G), ...box(12, 12, 8, 18, G), ...box(22, 4, 8, 26, G), [4, 22, 4, 2, NAVY], [14, 14, 4, 2, NAVY], [24, 6, 4, 2, NAVY], [22, 0, 2, 4, RED], [24, 0, 6, 3, '#008000']],
  stop: [[10, 2, 12, 28, K], [6, 6, 20, 20, K], [2, 10, 28, 12, K], [11, 3, 10, 26, RED], [7, 7, 18, 18, RED],
    [3, 11, 26, 10, RED], [8, 14, 16, 4, W]],
  progman: [...box(3, 5, 26, 22, W), [4, 6, 24, 4, NAVY], [7, 14, 5, 5, RED], [14, 14, 5, 5, '#008000'],
    [21, 14, 5, 5, YEL]],
};

function icon(name) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 32 32');
  svg.setAttribute('shape-rendering', 'crispEdges');
  svg.setAttribute('aria-hidden', 'true');
  for (const [x, y, w, ht, fill] of ICONS[name === 'connections' ? 'compute' : name] || ICONS.progman) {
    const r = document.createElementNS(NS, 'rect');
    for (const [k, v] of Object.entries({ x, y, width: w, height: ht, fill })) r.setAttribute(k, v);
    svg.append(r);
  }
  return svg;
}

// ---------------------------------------------------------------- menus and dialogs

function closeMenus() {
  document.querySelectorAll('.menu').forEach((m) => m.remove());
  document.querySelectorAll('.menubar button.open').forEach((b) => b.classList.remove('open'));
}

function openMenu(anchor, items) {
  closeMenus();
  const at = anchor.getBoundingClientRect();
  const menu = h('div', { class: 'menu', role: 'menu' });
  for (const it of items) {
    if (!it) continue;
    if (it === '-') { menu.append(h('hr')); continue; }
    menu.append(h('button', {
      role: 'menuitem', class: it.on ? 'on' : '', disabled: it.disabled,
      onclick: () => { closeMenus(); it.run(); },
    }, it.label));
  }
  menu.style.left = Math.max(0, at.left) + 'px';
  menu.style.top = at.bottom + 'px';
  document.body.append(menu);
  anchor.classList.add('open');
  const buttons = [...menu.querySelectorAll('button:not(:disabled)')];
  menu.addEventListener('keydown', (e) => {
    const i = buttons.indexOf(document.activeElement);
    const bar = anchor.parentElement.classList.contains('menubar') ? [...anchor.parentElement.children] : [];
    if (e.key === 'ArrowDown') buttons[(i + 1) % buttons.length].focus();
    else if (e.key === 'ArrowUp') buttons[(i - 1 + buttons.length) % buttons.length].focus();
    else if (e.key === 'Escape' || e.key === 'Tab') { closeMenus(); anchor.focus(); }
    else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && bar.length) {
      const next = bar[(bar.indexOf(anchor) + (e.key === 'ArrowRight' ? 1 : bar.length - 1)) % bar.length];
      next.focus();
      next.click();
    } else {
      const hit = buttons.find((b) => b.textContent.toLowerCase().startsWith(e.key.toLowerCase()));
      if (!hit || e.key.length !== 1) return;
      hit.focus();
    }
    e.preventDefault();
  });
  if (buttons.length) buttons[0].focus();
}
document.addEventListener('pointerdown', (e) => {
  if (!e.target.closest('.menu') && !e.target.closest('.menubar')) closeMenus();
});

function menubar(menus) {
  return h('div', { class: 'menubar', role: 'menubar' }, Object.entries(menus).map(([name, items]) => h('button', {
    role: 'menuitem', 'aria-haspopup': 'true',
    onclick: (e) => openMenu(e.currentTarget, items()),
    onkeydown: (e) => { if (e.key === 'ArrowDown') { e.preventDefault(); e.currentTarget.click(); } },
  }, h('u', null, name[0]), name.slice(1))));
}

// A dialog box. Enter presses the default button, Escape the cancelling one, and Tab stays inside it.
function dialog(title, body, buttons) {
  return new Promise((resolve) => {
    const before = document.activeElement;
    const veil = $('#veil');
    const done = (value) => {
      box_.remove();
      veil.hidden = !veil.children.length;
      if (before && before.isConnected) before.focus();
      resolve(value);
    };
    const row = h('div', { class: 'row end' }, buttons.map((b) => h('button', {
      class: 'btn' + (b.default ? ' default' : ''), 'data-cancel': b.cancel || null, onclick: () => done(b.value),
    }, b.label)));
    const box_ = h('div', { class: 'win active dlg', role: 'dialog', 'aria-modal': 'true', 'aria-label': title },
      h('div', { class: 'frame' },
        h('div', { class: 'tb' }, h('span', { class: 'title' }, title)),
        h('div', { class: 'body' }, body, row)));
    box_.addEventListener('keydown', (e) => {
      const inText = e.target.tagName === 'TEXTAREA' || (e.target.tagName === 'BUTTON' && !e.target.classList.contains('default'));
      if (e.key === 'Escape') { e.preventDefault(); done((buttons.find((b) => b.cancel) || buttons[buttons.length - 1]).value); }
      if (e.key === 'Enter' && !inText) { e.preventDefault(); done((buttons.find((b) => b.default) || buttons[0]).value); }
      if (e.key === 'Tab') {
        const f = [...box_.querySelectorAll(FOCUSABLE)];
        const i = f.indexOf(document.activeElement);
        e.preventDefault();
        f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus();
      }
      e.stopPropagation();
    });
    veil.append(box_);
    veil.hidden = false;
    ($('input,textarea,select', box_) || $('.btn.default', box_) || $('.btn', box_)).focus();
  });
}
const say = (title, ...lines) => dialog(title, lines.map((t) => (typeof t === 'string' ? h('p', null, t) : t)),
  [{ label: 'OK', value: true, default: true, cancel: true }]);

async function showResult(res) {
  if (res.command === undefined && res.why) return say('Not done', h('p', null, res.why));
  return say(res.ok ? 'Done' : 'Not done',
    res.command ? h('div', { class: 'cmd' }, res.command) : null,
    h('div', { class: 'out', tabindex: '0' }, res.output || res.why || ''));
}

// Run one action from the server's table, show what the kit said, and read the folder again.
async function act(action, fields, origin) {
  const res = await call('/api/act', { action, fields, ...(origin ? { origin } : {}) });
  await refresh(true);
  await showResult(res);
  return res;
}

// For a decision: show the exact command first, and run it only on the person's own press of a named button.
async function confirmAct(action, fields, verb, origin, lead) {
  const pre = await call('/api/preview', { action, fields, ...(origin ? { origin } : {}) });
  if (!pre.ok) return say('Not done', pre.why);
  const yes = await dialog(origin ? 'AI Terminal' : 'Confirm', [
    h('p', null, lead || pre.says + '.'),
    (pre.detail || []).map((t) => h('p', { class: 'note' }, t)),
    pre.command ? h('div', { class: 'cmd' }, pre.command) : null,
  ], [{ label: verb, value: true, default: !origin }, { label: origin ? 'Not now' : 'Cancel', value: false, cancel: true, default: !!origin }]);
  return yes ? act(action, fields, origin) : null;
}

// ---------------------------------------------------------------- forms

// A governed document is shown in plain words, with the file itself one press away.
const fileButton = (name, text) => h('button', { class: 'btn', onclick: () => say(name, h('div', { class: 'out tall', tabindex: '0' }, text)) }, 'Show the file');

// The exact command an action will run, as the server builds it.
function cmdOf(action, fields) {
  const el = h('div', { class: 'cmd' });
  call('/api/preview', { action, fields }).then((r) => { el.textContent = r.ok ? r.command : 'nothing yet. ' + r.why; });
  return el;
}

// A form for one action. It shows the command the action will run, as the server builds it, while the
// person types. spec: [{name, label, kind, options, value, placeholder, lines, hint}]
function form(action, spec, opt) {
  const inputs = {};
  const values = () => {
    const f = { ...(opt.fixed || {}) };
    for (const s of spec) {
      const el = inputs[s.name];
      let v = s.kind === 'check' ? el.checked : (s.kind === 'multi' ? '' : el.value.trim());
      if (s.kind === 'area') v = s.lines ? v.split('\n').map((x) => x.trim()).filter(Boolean) : v.replace(/\s*\n\s*/g, ' ');
      if (s.kind === 'number' && v !== '') v = Number(v);
      if (s.kind === 'multi') v = [...el.querySelectorAll('input:checked')].map((x) => x.value);
      if (v === '' || v === false || (Array.isArray(v) && !v.length)) continue;
      f[s.name] = v;
    }
    return opt.shape ? opt.shape(f) : f;
  };
  const cmd = h('div', { class: 'cmd', 'aria-live': 'polite' });
  let timer;
  const preview = () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const r = await call('/api/preview', { action, fields: values() });
      cmd.textContent = r.ok ? (r.command || 'nothing in the kit. The desk keeps this itself, apart from your business folder.') : 'nothing yet. ' + r.why;
    }, 250);
  };
  const out = h('div', { oninput: preview, onchange: preview });
  for (const s of spec) {
    const id = 'f' + Math.random().toString(36).slice(2);
    let el;
    if (s.kind === 'select') {
      el = h('select', { id }, s.options.map(([v, t]) => h('option', { value: v, selected: v === s.value }, t)));
    } else if (s.kind === 'area') {
      el = h('textarea', { id, rows: s.rows || 3, placeholder: s.placeholder });
      el.value = Array.isArray(s.value) ? s.value.join('\n') : s.value || '';
    } else if (s.kind === 'check') {
      el = h('input', { id, type: 'checkbox', checked: !!s.value });
      inputs[s.name] = el;
      add(out, h('label', { class: 'inline', for: id }, el, s.label));
      continue;
    } else if (s.kind === 'multi') {
      el = h('fieldset', null, h('legend', null, s.label), s.options.map(([v, t]) => h('label', { class: 'inline' },
        h('input', { type: 'checkbox', value: v, checked: (s.value || []).includes(v) }), t)));
      inputs[s.name] = el;
      add(out, el);
      continue;
    } else {
      el = h('input', { id, type: 'text', inputmode: s.kind === 'number' ? 'decimal' : null, placeholder: s.placeholder, value: s.value || '', autocomplete: 'off', spellcheck: s.kind === 'number' ? 'false' : null });
    }
    inputs[s.name] = el;
    add(out, h('label', { for: id }, s.label), el, s.hint ? h('p', { class: 'note' }, s.hint) : null);
  }
  const run = async () => {
    const res = opt.confirm ? await confirmAct(action, values(), opt.button) : await act(action, values());
    if (res && res.ok && opt.then) opt.then(values());
  };
  const button = h('button', { class: 'btn' + (opt.plain ? '' : ' default'), onclick: run }, opt.button);
  add(out, opt.why ? h('p', { class: 'why' }, 'Why this matters: ' + opt.why) : null, cmd, h('div', { class: 'row' }, button, opt.more || null));
  out.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target.tagName === 'INPUT' && e.target.type === 'text') { e.preventDefault(); run(); }
  });
  preview();
  return out;
}

// ---------------------------------------------------------------- windows

function activate(w, focus) {
  for (const o of wins.values()) o.el.classList.toggle('active', o === w);
  w.el.style.zIndex = ++zTop;
  if (focus) ($(FOCUSABLE.split(',').map((s) => '.body ' + s).join(','), w.el) || w.el).focus();
}

function minimize(w) {
  w.el.hidden = true;
  const b = h('button', { class: 'icon', title: 'Restore ' + w.title, ondblclick: () => restore(w), onkeydown: (e) => { if (e.key === 'Enter') restore(w); }, onclick: (e) => { if (e.pointerType === 'touch') restore(w); } }, icon(w.icon), h('span', null, w.title));
  w.tray = b;
  $('#tray').append(b);
}

function restore(w) {
  if (w.tray) w.tray.remove();
  w.tray = null;
  w.el.hidden = false;
  activate(w, true);
}

function closeWin(w) {
  if (w.id === 'progman') {
    say('Exit', 'You can close this browser tab whenever you like. Your work is already saved in your business folder.', 'The desk itself keeps running until the program that started it is stopped. To stop it, go to the window where it was started and press Ctrl and C together.');
    return;
  }
  if (w.tray) w.tray.remove();
  w.el.remove();
  wins.delete(w.id);
  const rest = [...wins.values()].filter((o) => !o.el.hidden);
  if (rest.length) activate(rest.sort((a, b) => b.el.style.zIndex - a.el.style.zIndex)[0], true);
}

// Move a window by its title bar, or size it from any edge or corner. `edge` names the sides that move.
function drag(w, e, edge) {
  if (narrow() || w.el.classList.contains('maxed') || e.button > 0) return;
  const r = w.el.getBoundingClientRect();
  const from = { x: e.clientX, y: e.clientY };
  const move = (m) => place(w, r, m.clientX - from.x, m.clientY - from.y, edge);
  const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); };
  addEventListener('pointermove', move);
  addEventListener('pointerup', up);
  e.preventDefault();
}

function place(w, r, dx, dy, edge) {
  const st = w.el.style;
  if (!edge) {
    st.left = Math.min(innerWidth - 60, Math.max(-r.width + 80, r.left + dx)) + 'px';
    st.top = Math.min(innerHeight - 24, Math.max(0, r.top + dy)) + 'px';
    return;
  }
  if (edge.includes('e')) st.width = Math.max(260, r.width + dx) + 'px';
  if (edge.includes('s')) st.height = Math.max(140, r.height + dy) + 'px';
  if (edge.includes('w')) { const wd = Math.max(260, r.width - dx); st.width = wd + 'px'; st.left = r.right - wd + 'px'; }
  if (edge.includes('n')) { const ht = Math.max(140, r.height - dy); st.height = ht + 'px'; st.top = Math.max(0, r.bottom - ht) + 'px'; }
}

// Move and Size from the control menu, with the arrow keys, as the period's windows had. Enter or Escape ends it.
function byKeys(w, sizing) {
  if (narrow()) return;
  w.el.classList.remove('maxed');
  const was = w.titleEl.textContent;
  w.titleEl.textContent = (sizing ? 'Size' : 'Move') + ': arrow keys, then Enter';
  w.el.focus();
  const key = (e) => {
    const step = e.shiftKey ? 1 : 16;
    const d = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    e.preventDefault();
    e.stopPropagation();
    if (d) { place(w, w.el.getBoundingClientRect(), d[0], d[1], sizing ? 'es' : ''); return; }
    if (e.key === 'Enter' || e.key === 'Escape' || e.key === 'Tab') { removeEventListener('keydown', key, true); w.titleEl.textContent = was; }
  };
  addEventListener('keydown', key, true);
}

function openWin(id, title, iconName, size, draw, extra) {
  if (wins.has(id)) { restore(wins.get(id)); return wins.get(id); }
  const w = { id, title, icon: iconName, draw };
  const body = h('div', { class: 'body ' + ((extra && extra.cls) || '') });
  const status = h('div', { class: 'status', role: 'status' });
  const sys = h('button', {
    class: 'sys', 'aria-label': 'Control menu for ' + title, 'aria-haspopup': 'true',
    onclick: (e) => openMenu(e.currentTarget, [
      { label: 'Restore', disabled: !w.el.classList.contains('maxed'), run: () => w.el.classList.remove('maxed') },
      { label: 'Move', disabled: w.el.classList.contains('maxed'), run: () => byKeys(w, false) },
      { label: 'Size', disabled: w.el.classList.contains('maxed'), run: () => byKeys(w, true) },
      { label: 'Minimize', run: () => minimize(w) },
      { label: 'Maximize', disabled: w.el.classList.contains('maxed'), run: () => w.el.classList.add('maxed') },
      '-',
      { label: 'Close', run: () => closeWin(w) },
      { label: 'Next Window (F6)', run: () => cycle(1) },
    ]),
    ondblclick: () => { closeMenus(); closeWin(w); },
  });
  const bar = h('div', { class: 'tb' }, sys,
    h('span', { class: 'title', onpointerdown: (e) => drag(w, e), ondblclick: () => w.el.classList.toggle('maxed') }, title),
    h('button', { class: 'min', 'aria-label': 'Minimize ' + title, onclick: () => minimize(w) }),
    h('button', { class: 'max', 'aria-label': 'Maximize or restore ' + title, onclick: () => w.el.classList.toggle('maxed') }));
  w.el = h('section', { class: 'win', role: 'region', 'aria-label': title, tabindex: '-1', onpointerdown: () => activate(w) },
    h('div', { class: 'frame' }, bar, extra && extra.menus ? menubar(extra.menus) : null, body, status),
    ['n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw'].map((edge) => h('div', { class: 'edge ' + edge, onpointerdown: (e) => drag(w, e, edge) })));
  Object.assign(w, { body, status, titleEl: $('.title', bar) });
  const n = wins.size;
  const [wd, ht] = size;
  w.el.style.width = Math.min(wd, innerWidth - 16) + 'px';
  w.el.style.height = Math.min(ht, innerHeight - 16) + 'px';
  w.el.style.left = (extra && extra.x !== undefined ? extra.x : Math.max(4, Math.min(innerWidth - wd - 8, 150 + n * 26))) + 'px';
  w.el.style.top = (extra && extra.y !== undefined ? extra.y : Math.max(4, Math.min(innerHeight - ht - 8, 20 + n * 26))) + 'px';
  wins.set(id, w);
  $('#desktop').append(w.el);
  redraw(w);
  activate(w, true);
  return w;
}

function redraw(w) {
  w.body.replaceChildren();
  w.status.replaceChildren();
  w.draw(w);
  w.status.hidden = !w.status.childNodes.length;
}

function cycle(step) {
  const open = [...wins.values()].filter((w) => !w.el.hidden);
  if (!open.length) return;
  const i = open.findIndex((w) => w.el.classList.contains('active'));
  activate(open[(i + step + open.length) % open.length], true);
}

function arrange(tile) {
  const open = [...wins.values()].filter((w) => !w.el.hidden);
  const cols = Math.ceil(Math.sqrt(open.length)), rows = Math.ceil(open.length / cols);
  open.forEach((w, i) => {
    w.el.classList.remove('maxed');
    const s = w.el.style;
    if (tile) {
      s.width = innerWidth / cols + 'px'; s.height = (innerHeight - 70) / rows + 'px';
      s.left = (i % cols) * (innerWidth / cols) + 'px'; s.top = Math.floor(i / cols) * ((innerHeight - 70) / rows) + 'px';
    } else {
      s.left = 20 + i * 26 + 'px'; s.top = 14 + i * 26 + 'px';
      s.width = Math.min(760, innerWidth - 40 - i * 26) + 'px'; s.height = Math.min(520, innerHeight - 90 - i * 26) + 'px';
    }
  });
}

document.addEventListener('keydown', (e) => {
  if (!$('#veil').hidden || !$('#setup').hidden) return;
  if (e.key === 'F6') { e.preventDefault(); cycle(e.shiftKey ? -1 : 1); }
  if (e.key === 'F10') {
    const active = [...wins.values()].find((w) => w.el.classList.contains('active'));
    const first = active && $('.menubar button', active.el);
    if (first) { e.preventDefault(); first.focus(); }
  }
});

// ---------------------------------------------------------------- reading the folder

async function refresh(all) {
  const next = await call('/api/state');
  if (next.person === undefined) {
    S = { ...S, fault: next.why || 'The desk has stopped answering.' };
  } else S = next;
  for (const w of wins.values()) {
    const typing = w.el.contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
    const sig = JSON.stringify([S.exists, S.name, S.fault, S.brief, S.seats, S.conformance && S.conformance.level, S.boundaries, S.priorities, S.trust, S.outcomes, S.attestations]);
    if (all || (w.live && !typing && sig !== w.sig)) redraw(w);
    w.sig = sig;
  }
  if (!$('#setup').hidden && all) drawSetup();
  needleUpdate();
}

const me = () => S.person || '';
const needFolder = (w) => {
  if (S.exists && !S.fault) return false;
  add(w.body, h('p', null, S.fault || 'Your business is not set up in this folder yet.'),
    S.fault ? null : h('div', { class: 'row' }, h('button', { class: 'btn default', onclick: openSetup }, 'Open Setup')));
  return true;
};

// ---------------------------------------------------------------- Program Manager

const PROGRAMS = {
  // Brief is first: what waits for a person always comes first.
  Main: [['brief', 'Brief'], ['setup', 'Setup'], ['trust', 'Trust'], ['levers', 'Levers'], ['record', 'Record'], ['check', 'Check']],
  Accessories: [['terminal', 'AI Terminal'], ['ontology', 'Ontology'], ['readme', 'Read Me']],
  'Control Panel': [['connections', 'Connections'], ['people', 'People'], ['stop', 'Stop']],
};
const SIZES = { brief: [720, 540], trust: [800, 580], levers: [900, 560], record: [860, 540], check: [620, 480], terminal: [720, 500], readme: [560, 470], ontology: [680, 520], connections: [760, 580], people: [520, 480], stop: [520, 440] };
const DRAW = {};
const TITLES = Object.fromEntries(Object.values(PROGRAMS).flat());

function launch(id) {
  if (id === 'setup') return openSetup();
  const flags = { levers: { cls: 'flush' }, record: { cls: 'flush' }, terminal: { cls: 'flush' }, readme: { cls: 'white' } }[id];
  const w = openWin(id, TITLES[id], id, SIZES[id], DRAW[id], flags);
  w.live = id === 'brief' || id === 'stop' || id === 'trust';
  if (minimizeOnUse && wins.has('progman')) minimize(wins.get('progman'));
  return w;
}

function drawProgman(w) {
  const waitingN = (S.brief && S.brief.count) || 0;
  const groups = Object.entries(PROGRAMS).map(([name, items]) => h('section', { class: 'group', 'aria-label': name + ' group' },
    h('div', { class: 'gt' }, h('i'), h('span', null, name)),
    h('div', { class: 'icons' }, items.map(([id, label]) => h('button', {
      class: 'icon', 'data-app': id,
      title: 'Double-click to open ' + label,
      'aria-label': label + (id === 'brief' && waitingN ? ', ' + waitingN + ' waiting for you' : ''),
      ondblclick: () => launch(id),
      onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); launch(id); } },
      onclick: (e) => { e.currentTarget.focus(); if (e.pointerType === 'touch' || narrow()) launch(id); },
    }, icon(id), id === 'brief' && waitingN ? h('b', { class: 'badge' }, String(waitingN)) : null, h('span', null, label))))));
  add(w.body, ...groups);
  w.titleEl.textContent = 'Program Manager - ' + (S.name || 'no business yet');
  const c = S.conformance;
  add(w.status, h('span', null, h('b', null, 'Acting as: '), me()),
    h('span', null, h('b', null, 'Folder: '), (S.dir || '').split('/').pop()),
    c ? h('button', { class: 'btn flat', title: 'Open Check to see what is missing', onclick: () => launch('check') }, 'Level ' + c.level + ' of 4') : h('span', null, 'Not set up yet. Open Setup to begin.'),
    waitingN ? h('span', null, h('b', null, 'Waiting for you: '), String(waitingN)) : null);
}

function openProgman() {
  const selected = () => document.activeElement && document.activeElement.dataset && document.activeElement.dataset.app;
  let last = null;
  document.addEventListener('focusin', (e) => { if (e.target.dataset && e.target.dataset.app) last = e.target.dataset.app; });
  const w = openWin('progman', 'Program Manager', 'progman', [Math.min(760, innerWidth - 40), Math.min(470, innerHeight - 110)], drawProgman, {
    x: 18, y: 14, cls: 'workspace',
    menus: {
      File: () => [
        { label: 'Open', disabled: !(selected() || last), run: () => launch(selected() || last) },
        { label: 'Setup...', run: openSetup },
        { label: 'About This Folder...', run: () => say('About this folder', S.exists ? (S.name || 'Your business') + ' is kept in the folder below. ' + (S.decider || 'Nobody yet') + ' decides for it.' : 'Your business will be kept in the folder below once Setup has created it.', h('div', { class: 'out', tabindex: '0' }, S.dir || ''), 'What this computer keeps for the desk, such as connections, is in a separate file.', h('div', { class: 'out', tabindex: '0' }, S.config || '')) },
        { label: 'Refresh', run: () => refresh(true) },
        '-',
        { label: 'Exit...', run: () => closeWin(w) },
      ],
      Options: () => [
        { label: 'Minimize on Use', on: minimizeOnUse, run: () => { minimizeOnUse = !minimizeOnUse; } },
        { label: 'Show Needle', on: !S.needle || S.needle.show, run: async () => { await call('/api/act', { action: 'needle', fields: { show: !S.needle || S.needle.show ? 'no' : 'yes' } }); refresh(false); } },
      ],
      Window: () => [
        { label: 'Cascade', run: () => arrange(false) },
        { label: 'Tile', run: () => arrange(true) },
        '-',
        ...[...wins.values()].map((o, i) => ({ label: (i + 1) + ' ' + o.title, on: o.el.classList.contains('active'), run: () => restore(o) })),
      ],
      Help: () => [
        { label: 'Read Me', run: () => launch('readme') },
        { label: conductorReady().length ? 'Ask Needle' : 'Ask Needle (connect a model first)', disabled: (!!S.needle && !S.needle.show) || !conductorReady().length, run: () => needleOpen(null, true) },
        { label: 'Keys', run: () => say('Keys', 'Tab moves to the next control, and Shift with Tab moves back. Enter opens the selected icon or presses the outlined button. Escape closes a dialog, and it also leaves Setup.', 'F6 moves to the next window. F10 moves to the menu bar, where the arrow keys move and Enter chooses.') },
        { label: 'About...', run: () => say('About', 'This desk shows one business folder. It runs on this computer and nowhere else.', 'Every change you make here is made under the name ' + me() + ' and written to the decision record.') },
      ],
    },
  });
  w.live = true;
  return w;
}

// ---------------------------------------------------------------- shared panels

function peoplePanel(root) {
  add(root, h('table', null, h('tr', null, h('th', null, 'Person'), h('th', null, 'Title'), h('th', null, 'Roles')),
    (S.people || []).map((p) => h('tr', null, h('td', null, p.name + (p.name === S.decider ? ' (decides for the business)' : '')), h('td', null, p.title),
      h('td', null, (S.roles || []).filter((r) => r.held_by.includes(p.name)).map((r) => r.id).join(', '))))),
  waiverPanel(),
  h('fieldset', null, h('legend', null, 'Add a person'), form('people', [
    { name: 'name', label: 'Their name' },
    { name: 'title', label: 'Their title, if they have one' },
    { name: 'role', label: 'The role they take up, if any', kind: 'select', options: [['', '(none yet)'], ...(S.roles || []).map((r) => [r.id, r.function || r.id])] },
  ], { button: 'Add this person', why: 'Moving an agent up a level takes two different people, so a second name matters early. Only the person who decides for the business can add people.' })));
}

function placePanel(root) {
  const places = Object.entries(S.places || {});
  add(root, 
    places.length ? h('table', null, h('tr', null, h('th', null, 'Place'), h('th', null, 'What it is')), places.map(([k, v]) => h('tr', null, h('td', null, k), h('td', null, v))))
      : h('p', { class: 'note' }, 'No place is named yet. The desk comes with no AI model of its own. Your business chooses where its models run.'),
    h('fieldset', null, h('legend', null, 'Name a place where AI models may run'), form('place', [
      { name: 'label', label: 'A short label', placeholder: 'for example: on-this-machine' },
      { name: 'what', label: 'What it is, in one line', placeholder: 'for example: a model running on this computer, or a provider you already use' },
    ], { button: 'Name this place', why: 'Your boundaries say where your business allows its words to be sent. Once you name a place, each agent seat must say which place it runs in, and a seat that has not said is refused. Changing the boundaries also means you approve them again.' })));
}

// Which places a conversation may go to: declared in your boundaries, connected here, with a model chosen.
function conductorPlaces() {
  return Object.keys(S.places || {}).map((p) => {
    const c = (S.connections || {})[p];
    const why = (S.refused || {})[p] || (!c ? 'This computer is not connected to it yet.' : (!c.models.length ? 'No model is chosen for it yet.' : ''));
    return { label: p, why, models: c ? c.models : [], conn: c };
  });
}

function connectPanel(root) {
  const places = Object.keys(S.places || {});
  if (!places.length) { add(root, h('p', { class: 'note' }, 'Name a place first, under Compute.')); return; }
  const keys = [['', '(no key, as for a model on this computer)'], ...(S.keys || []).map((k) => [k.label, k.label])];
  for (const p of places) {
    const c = (S.connections || {})[p];
    const box = h('fieldset', null, h('legend', null, p));
    add(box, h('p', { class: 'note' }, S.places[p]));
    if ((S.refused || {})[p]) add(box, h('p', { class: 'warn' }, 'Conversations are not sent here. ' + S.refused[p]));
    add(box, form('connect', [
      { name: 'base_url', label: 'The web address of its service', value: c && c.base_url, placeholder: 'http://127.0.0.1:PORT/v1  or  https://HOST/v1', hint: 'Model programs you run yourself, and most providers, offer their service at an address that ends in /v1. An address beginning with http is accepted only for this computer, because it sends your words unprotected.' },
      { name: 'protocol', label: 'How the desk talks to it', kind: 'select', value: c && c.protocol, options: Object.entries(S.protocols || {}) },
      { name: 'key', label: 'The key it uses', kind: 'select', value: c ? c.key : '', options: keys },
    ], { fixed: { label: p }, button: c ? 'Save changes to ' + p : 'Connect ' + p, plain: true }));
    if (c) {
      const list = h('div', null, c.models.map((m) => h('label', { class: 'inline' }, h('input', { type: 'checkbox', value: m, checked: true }), m)));
      const other = h('input', { type: 'text', 'aria-label': 'Another model name', placeholder: 'or type a model name and press Add' });
      const tick = (m, on) => { if (![...list.querySelectorAll('input')].some((i) => i.value === m)) add(list, h('label', { class: 'inline' }, h('input', { type: 'checkbox', value: m, checked: on }), m)); };
      add(box, h('h3', null, 'Models offered from ' + p), c.models.length ? null : h('p', { class: 'note' }, 'None chosen yet. Ask the place for its list, or type a name.'), list,
        h('div', { class: 'row' }, other, h('button', { class: 'btn', onclick: () => { if (other.value.trim()) tick(other.value.trim(), true); other.value = ''; } }, 'Add')),
        h('div', { class: 'row' },
          h('button', { class: 'btn', onclick: async () => {
            const r = await call('/api/act', { action: 'find_models', fields: { label: p } });
            if (!r.ok) { say('Not done', r.output || r.why); return; }
            r.models.forEach((m) => tick(m, false));
          } }, 'Find models'),
          h('button', { class: 'btn', onclick: () => act('models', { label: p, models: [...list.querySelectorAll('input:checked')].map((i) => i.value) }) }, 'Offer the ticked models'),
          h('button', { class: 'btn', disabled: !c.models.length, onclick: () => act('test', { label: p }) }, 'Test'),
          h('button', { class: 'btn', onclick: () => act('disconnect', { label: p }) }, 'Forget this connection')));
    }
    add(root, box);
  }
  add(root, h('p', { class: 'why' }, 'Why this matters: these details describe this computer, so they are kept apart from your business folder, in ' + (S.config || '') + '. The desk does not check what a provider does with the words it is sent.'));
}

function keysPanel(root) {
  const keys = S.keys || [];
  add(root, keys.length ? h('table', null, h('tr', null, ['Key', 'Where it is kept', 'Saved', 'Used by', ''].map((t) => h('th', null, t))),
    keys.map((k) => h('tr', null, h('td', null, k.label), h('td', null, k.where + (k.ready ? '' : '. That setting is empty right now.')), h('td', null, String(k.saved).replace('T', ' ')), h('td', null, k.used_by.join(', ') || 'nothing yet'),
      h('td', null, h('button', { class: 'btn', onclick: () => confirmAct('key_remove', { label: k.label }, 'Remove ' + k.label) }, 'Remove...')))))
    : h('p', { class: 'note' }, 'No key is kept yet. A model running on this computer usually needs none.'));
  const label = h('input', { type: 'text', id: 'key-label', autocomplete: 'off', placeholder: 'for example: main-provider' });
  const secret = h('input', { type: 'password', id: 'key-secret', autocomplete: 'off', spellcheck: 'false' });
  const env = h('input', { type: 'text', id: 'key-env', autocomplete: 'off', placeholder: 'the name only, never the key' });
  const typed = h('input', { type: 'radio', name: 'key-how', checked: true });
  const named = h('input', { type: 'radio', name: 'key-how' });
  const save = async () => {
    const fields = { label: label.value.trim(), ...(named.checked ? { env: env.value.trim(), store: 'env' } : { secret: secret.value }) };
    secret.value = '';
    await act('key_save', fields);
  };
  add(root, h('fieldset', null, h('legend', null, 'Add a key, or replace one'),
    h('label', { for: 'key-label' }, 'A label for the key. Use an existing label to replace that key.'), label,
    h('label', { class: 'inline' }, typed, h('span', null, 'Type the key here. ' + ((S.key_store || {}).says || ''))),
    h('label', { for: 'key-secret' }, 'The key'), secret,
    h('label', { class: 'inline' }, named, h('span', null, 'The key is already in an environment variable. Choose this on a shared computer or a server, where whoever runs the computer sets the key and you give only its name.')),
    h('label', { for: 'key-env' }, 'The NAME of that variable'), env,
    h('p', { class: 'why' }, 'Why this matters: a key lets its holder spend on your account. The desk keeps it apart from your business folder, sends it only to the place that uses it, and never shows it again. No part of it is written to your record.'),
    h('div', { class: 'row' }, h('button', { class: 'btn default', onclick: save }, 'Keep this key'))));
}

async function showHarness(seat) {
  const r = await call('/api/harness?seat=' + encodeURIComponent(seat));
  if (!r.ok) { say('Not done', r.why); return; }
  const file = (name, text) => h('button', { class: 'btn', onclick: () => {
    const a = h('a', { href: URL.createObjectURL(new Blob([text], { type: 'application/json' })), download: name });
    document.body.append(a); a.click(); a.remove();
  } }, 'Download ' + name);
  if (wins.has('harness')) closeWin(wins.get('harness'));
  openWin('harness', 'Harness files for ' + seat, 'readme', [640, 520], (win) => add(win.body,
    h('p', { class: 'note' }, 'These two files are for the technical person who connects the agent in this seat. You can read them here. Nothing in them is a secret.'),
    r.notes.map((n) => h('p', { class: 'note' }, n)),
    h('h3', null, 'The connection file'), h('div', { class: 'out', tabindex: '0' }, r.mcp), h('div', { class: 'row' }, file(seat + '.mcp.json', r.mcp)),
    h('h3', null, 'The hook map, written from this seat\'s action catalogue. A tool that no action names stays refused.'), h('div', { class: 'out', tabindex: '0' }, r.hooks), h('div', { class: 'row' }, file(seat + '.hook-map.json', r.hooks))));
}

function toolsPanel(root) {
  const tools = S.tools || [];
  const seats = (S.seats || []).map((s) => [s.id, s.id]);
  add(root, h('p', { class: 'note' }, 'Tools are for seats, and every use of one goes through the gate. The assistant in the AI Terminal has no tools.'),
    tools.length ? h('table', null, h('tr', null, ['Tool', 'What it touches', 'Outside the business', 'Answers for it', 'Seats', 'Reached by', ''].map((t) => h('th', null, t))),
      tools.map((t) => h('tr', null, h('td', null, t.name), h('td', null, t.touches), h('td', null, t.outside ? 'yes' : 'no'), h('td', null, t.owner), h('td', null, t.seats.join(', ') || 'none yet'),
        h('td', null, t.command.length ? t.command.join(' ') : (t.url || 'not known on this computer')),
        h('td', null, h('button', { class: 'btn', onclick: () => say('Change ' + t.name, form('tool_change', [
          { name: 'touches', label: 'What it touches, in plain words', value: t.touches },
          { name: 'outside', label: 'It reaches outside the business', kind: 'select', value: t.outside ? 'yes' : 'no', options: [['no', 'no'], ['yes', 'yes']] },
          { name: 'owner', label: 'Who answers for it', kind: 'select', value: t.owner, options: (S.people || []).map((x) => [x.name, x.name]) },
          { name: 'seats', label: 'Seats that may use it', kind: 'multi', value: t.seats, options: seats },
        ], { fixed: { name: t.name }, button: 'Save these changes', plain: true, shape: (f) => (f.seats ? f : { ...f, no_seats: true }) })) }, 'Change...'), ' ',
          h('button', { class: 'btn', onclick: () => confirmAct('tool_remove', { name: t.name }, 'Remove ' + t.name) }, 'Remove...')))))
      : h('p', { class: 'note' }, 'No tool is connected yet.'),
    h('fieldset', null, h('legend', null, 'Connect a tool'), form('tool_add', [
      { name: 'name', label: 'A short label', placeholder: 'for example: accounts' },
      { name: 'touches', label: 'What it touches, in plain words', placeholder: 'for example: reads and writes invoices in the accounts system' },
      { name: 'outside', label: 'It reaches outside the business', kind: 'check' },
      { name: 'owner', label: 'Who answers for it', kind: 'select', value: me(), options: (S.people || []).map((x) => [x.name, x.name]) },
      { name: 'seats', label: 'Seats that may use it', kind: 'multi', options: seats },
      { name: 'command', label: 'The command that starts it, if it runs on this computer' },
      { name: 'url', label: 'Or its web address, if it runs elsewhere' },
      { name: 'env', label: 'Names of the settings that hold any secret it needs, one on each line', kind: 'area', lines: true, rows: 2, placeholder: 'names only, never the secret' },
    ], { button: 'Connect this tool', plain: true, why: 'Every connection is something your business now depends on, so a named person answers for it. It goes in your register with that name, and the change is recorded.' })),
    h('fieldset', null, h('legend', null, 'Files for the technical person, one set for each seat'),
      h('p', { class: 'note' }, 'The hook map the desk writes allows nothing. A person adds a rule for each tool a seat may use.'),
      h('div', { class: 'row' }, (S.seats || []).map((s) => h('button', { class: 'btn', onclick: () => showHarness(s.id) }, 'Show files for ' + s.id)))));
}

function runsPanel(root) {
  const places = Object.keys(S.places || {});
  const seats = S.seats || [];
  if (!places.length) { add(root, h('p', { class: 'note' }, 'No place is named yet, so there is nothing to choose here.')); return; }
  const pick = h('select', { 'aria-label': 'Place' }, places.map((p) => h('option', { value: p }, p)));
  const unset = seats.filter((s) => !s.runs_in);
  add(root, h('table', null, h('tr', null, h('th', null, 'Seat'), h('th', null, 'Runs in'), h('th', null, '')),
    seats.map((s) => h('tr', null, h('td', null, s.id), h('td', null, s.runs_in || 'not said yet, so this seat is refused'),
      h('td', null, h('button', { class: 'btn', onclick: () => confirmAct('runs_in', { seat: s.id, place: pick.value }, 'Set as ' + me()) }, 'Set to the place chosen below'))))),
  h('label', null, 'Place'), pick,
  unset.length > 1 ? h('div', { class: 'row' }, h('button', {
    class: 'btn', onclick: async () => {
      const out = [];
      for (const s of unset) {
        const r = await call('/api/act', { action: 'runs_in', fields: { seat: s.id, place: pick.value } });
        out.push((r.command || '') + '\n' + (r.output || r.why || ''));
      }
      await refresh(true);
      say('Done', h('div', { class: 'out', tabindex: '0' }, out.join('\n\n')));
    },
  }, 'Set every seat that has no place (' + unset.length + ')')) : null,
  h('p', { class: 'why' }, 'Why this matters: before an agent acts, the kit checks where it runs against what your boundaries allow. Each change here is recorded with your name.'));
}

function seatsPanel(root) {
  const seats = S.seats || [];
  add(root, h('table', null, h('tr', null, h('th', null, 'Seat'), h('th', null, 'Role'), h('th', null, 'Kind of task and level'), h('th', null, 'Answers to')),
    seats.map((s) => h('tr', null, h('td', null, s.id), h('td', null, s.role),
      h('td', null, Object.entries(s.categories).map(([c, l]) => c + ': Level ' + l + ' (' + LEVELS[l] + ')').join('; ')), h('td', null, s.accountable)))),
  h('p', { class: 'note' }, 'A new seat starts as an Observer. It writes drafts into its own folder, and nothing it writes is sent or acted on. People move it up one step at a time when its work has earned it, and no sooner than 14 days.'),
  h('fieldset', null, h('legend', null, 'Add a seat with one kind of task'), form('seat', [
    { name: 'role', label: 'Role', kind: 'select', options: (S.roles || []).map((r) => [r.id, r.function || r.id]) },
    { name: 'category', label: 'The one kind of task, as a short name', placeholder: 'for example: invoice-reminders' },
    { name: 'id', label: 'A name for the seat, if you want to choose one' },
  ], { button: 'Add this seat as an Observer', plain: seats.length > 0, why: 'Hand over one kind of task at a time. Pick routine work that comes up often and reaches no client, such as preparing your weekly review.' })));
}

function waiverPanel() {
  const t = S.trust || { waiver: {} };
  const w = t.waiver;
  if (!w.alone) return null;
  if (w.waived) {
    return h('fieldset', null, h('legend', null, 'The second approval is waived'),
      h('p', { class: 'note' }, 'Recorded by ' + w.by + ' on ' + w.on + '. ' + w.outside_person + ' is told of every promotion. Reason: ' + w.reason),
      h('p', { class: 'note' }, 'The waiver lapses as soon as a second person is listed.'));
  }
  return h('fieldset', null, h('legend', null, 'You are the only person listed'),
    h('p', { class: 'note' }, 'A promotion needs two different people to approve it. A person working alone cannot supply a second approver. You name one outside person who is told of each promotion, and you record that the second approval is waived. Without this, no seat can be moved above Level 0. The waiver lapses as soon as a second person is listed.'),
    form('waive', [
      { name: 'outside_person', label: 'The outside person who is told of each promotion', placeholder: 'for example: your accountant' },
      { name: 'reason', label: 'Why the second approval is waived', placeholder: 'for example: I am the only person in the business' },
    ], { button: 'Record the waiver as ' + me(), plain: true, confirm: true, why: 'Promotions are how a seat earns trust, so a business of one needs a way to make them. The waiver is written to the record with your name, and the outside person hears of every promotion.' }));
}

// A rehearsal: what the gate would answer for each action of a seat at each level. It reads and records nothing.
async function showRehearsal(seat) {
  const r = await call('/api/rehearse?seat=' + encodeURIComponent(seat));
  if (r.ok === false) { say('Not done', r.why); return; }
  const rows = r.rows || [];
  const top = Math.max(0, ...rows.flatMap((x) => x.answers.map((a) => a.level)));
  const levels = Array.from({ length: top + 1 }, (_, i) => i);
  const detail = h('p', { class: 'note', 'aria-live': 'polite' }, 'Choose an answer to read the first reason for it.');
  const cell = (row, lv) => {
    const a = row.answers.find((x) => x.level === lv);
    if (!a) return h('td', null, '');
    const now = lv === row.current_level;
    const why = (a.reasons || [])[0] || 'No reason was given.';
    const show = () => { detail.textContent = row.action + ' at level ' + lv + ': ' + a.decision + '. ' + why; };
    return h('td', { class: now ? 'now' : '', tabindex: '0', title: (a.reasons || []).join('\n'), onclick: show, onfocus: show }, now ? h('b', null, a.decision + ' (now)') : a.decision);
  };
  if (wins.has('rehearse')) closeWin(wins.get('rehearse'));
  openWin('rehearse', 'Rehearsal for ' + seat, 'trust', [760, 520], (win) => add(win.body,
    h('p', { class: 'warn' }, 'This is a rehearsal. Nothing is recorded, no file changes, and nothing shown here permits anything. Only a real request through the gate does.'),
    rows.length ? h('table', null, h('tr', null, h('th', null, 'Action'), levels.map((lv) => h('th', null, 'Level ' + lv))),
      rows.map((row) => h('tr', null, h('td', null, row.action + '  (' + row.category + ')'), levels.map((lv) => cell(row, lv))))) : h('p', null, 'This seat has no actions to rehearse.'),
    detail));
}

function trustPanel(root) {
  const t = S.trust || { rows: [], waiver: {}, demotions: {} };
  if (!(S.seats || []).length) { add(root, h('p', { class: 'note' }, 'There are no seats yet. Add one in Setup, under The first seat. It starts as an Observer.')); }
  add(root, h('p', { class: 'note' }, 'A seat moves up one level at a time, when its record meets every criterion the kit lists and the people who must approve have approved. A level is for one kind of task. Moving a seat down is quick, and it starts the count again.'));
  for (const r of t.rows) {
    const box = h('fieldset', null, h('legend', null, r.seat + ' / ' + r.category + ':  Level ' + r.level + ' (' + r.level_name + ')'));
    if (r.unavailable) {
      add(box, h('p', { class: 'warn' }, r.unavailable));
    } else {
      add(box, h('p', { class: 'note' }, 'Answers to ' + r.answers + '. Trust score ' + r.trust_score + ' from ' + r.reviewed + ' reviewed pieces of work.'),
        h('table', null, h('tr', null, h('th', null, 'Criterion'), h('th', null, ''), h('th', null, 'The figure behind it')),
          r.checks.map((c) => h('tr', null, h('td', null, c.check), h('td', { style: null, class: 'nw' }, c.ok ? 'met' : h('b', null, 'not met')), h('td', null, String(c.detail))))),
        r.opinions.map((o) => h('p', { class: 'note' }, 'Second opinion from ' + o.from + ' on ' + o.on + ': ' + o.view + ' (advice only. It approves nothing.)')),
        h('p', { class: 'note' }, r.eligible ? 'Every criterion is met.' : 'Not every criterion is met yet, so the kit will refuse a promotion.'),
        h('p', { class: 'note' }, 'Must approve a move up: ' + (r.needed.join(', ') || 'nobody named') + '. Approved so far: ' + (r.approved.join(', ') || 'nobody') + '.'));
    }
    const demote = () => say('Move ' + r.seat + ' down', h('p', { class: 'note' }, 'Choose what happened. The kit decides how far the seat moves from the reason, and records it.'), form('demote', [
      { name: 'trigger', label: 'What happened', kind: 'select', options: Object.entries(t.demotions) },
    ], { fixed: { seat: r.seat, category: r.category }, button: 'Move down as ' + me(), plain: true, confirm: true }));
    add(box, h('div', { class: 'row' },
      h('button', { class: 'btn', onclick: () => confirmAct('promote', { seat: r.seat, category: r.category }, 'Approve as ' + me()) }, 'Promote...'),
      h('button', { class: 'btn', onclick: demote }, 'Demote...'),
      h('button', { class: 'btn', onclick: () => showRehearsal(r.seat) }, 'Rehearse...')));
    add(root, box);
  }
  add(root, waiverPanel());
}

function attestPanel(root) {
  const open = (S.attestations || []).filter((a) => !a.by);
  const done = (S.attestations || []).filter((a) => a.by);
  const titles = { owed: 'Owed to people (five of these are needed for level 2)', practice: 'Practices', founding: 'Founding (needed to leave Stage 0, attested by the person who decides for the business)' };
  add(root, h('h3', null, 'Obligations no tool can test'),
    h('p', { class: 'note' }, 'Some duties bind the business and nothing the kit can read would show them done, such as that staff were told. A named person attests to each, in the record, and answers for it.'));
  for (const g of ['owed', 'practice', 'founding']) {
    const mine = open.filter((a) => a.group === g);
    if (!mine.length) continue;
    add(root, h('fieldset', null, h('legend', null, titles[g]), mine.map((a) => {
      const note = h('input', { type: 'text', 'aria-label': 'A note, if you have one', placeholder: 'A note, if you have one.' });
      return h('div', null, h('p', null, h('b', null, a.key), '  ' + a.text), note,
        h('div', { class: 'row' }, h('button', { class: 'btn', disabled: g === 'founding' && me() !== S.decider, onclick: () => confirmAct('attest', { what: a.key, ...(note.value.trim() ? { note: note.value.trim() } : {}) }, 'Attest as ' + me()) }, 'Attest as ' + me() + '...')));
    })));
  }
  if (!open.length) add(root, h('p', null, 'Every one of these is attested.'));
  if (done.length) add(root, h('ul', { class: 'flat' }, done.map((a) => h('li', null, a.key + ': attested by ' + a.by + ' on ' + a.on + '.'))));
}

async function wiringPanel(w, root) {
  add(root, h('p', { class: 'note' }, 'This lists what the folder declares that nothing reaches. It reads the files and changes nothing.'));
  const r = w.wiring || (w.wiring = await call('/api/wiring'));
  if (r.ok === false) { w.wiring = null; add(root, h('p', { class: 'warn' }, r.why)); return; }
  const count = r.faults.length + r.notices.length;
  const label = [...w.body.querySelectorAll('.tabs button')].find((b) => b.textContent.startsWith('Wiring'));
  if (label) label.textContent = 'Wiring (' + count + ')';
  if (!r.heads.some(([k]) => r[k].length)) { add(root, h('p', null, 'Every declared thing reaches something, and nothing is waiting to be retired.')); return; }
  for (const [key, head] of r.heads) {
    if (!r[key].length) continue;
    add(root, h('h3', null, head + '  (' + r[key].length + ')'), h('table', null, h('tr', null, h('th', null, 'File'), h('th', null, 'Entry'), h('th', null, 'What the audit found')),
      r[key].map((i) => h('tr', null, h('td', null, i.file), h('td', null, i.entry || ''), h('td', null, i.message.replace(i.file + ': ', ''))))));
  }
}

function checkPanel(root, w) {
  if (w && w.tab === 'Wiring') return wiringPanel(w, root);
  const c = S.conformance || { level: 0, name: '', missing: {} };
  const next = [1, 2, 3, 4].find((n) => (c.missing[n] || []).length);
  add(root, h('h2', { class: 'q' }, 'Conformance level ' + c.level + ': ' + c.name),
    c.stage ? h('p', { class: 'note' }, 'Stage: ' + c.stage) : null,
    next ? [h('h3', null, 'What happens next, to reach level ' + next), h('ul', { class: 'flat' }, c.missing[next].map((m) => h('li', null, m)))] : h('p', null, 'Nothing is missing.'),
    [1, 2, 3, 4].filter((n) => n !== next && (c.missing[n] || []).length).map((n) => [h('h3', null, 'After that, for level ' + n), h('ul', { class: 'flat' }, c.missing[n].map((m) => h('li', null, m)))]),
    h('div', { class: 'row' },
      h('button', { class: 'btn', onclick: () => act('validate', {}) }, 'Check the files'),
      h('button', { class: 'btn', onclick: () => act('conformance', {}) }, 'Show my level'),
      h('button', { class: 'btn', onclick: () => act('verify', {}) }, 'Check the record')),
    h('p', { class: 'note' }, 'Each button asks the kit to check ' + (S.dir || '') + ' and shows you its answer.'));
  attestPanel(root);
}

function compassText() {
  const c = S.compass || {};
  const list = (xs) => (xs && xs.length ? xs.map((x) => '  - ' + x).join('\n') : '  (empty)');
  return 'Why we exist\n  ' + (c.why || '(empty)') + '\n\nWho we serve best\n' + list(c.who) + '\n\nWhat we offer\n' + list(c.offer)
    + '\n\nWhat we will not do\n' + list(c.wont) + '\n\nWhere we are heading\n' + list((c.bets || []).map((b) => b[0] + '   Failed if: ' + b[1]))
    + '\n\nHow we know it is working\n  Money: ' + (c.money_measure || '(empty)') + '\n  Trust: ' + (c.trust_measure || '(empty)');
}

// ---------------------------------------------------------------- programs

DRAW.ontology = (w) => {
  if (needFolder(w)) return;
  const pane = h('div', null, h('p', { class: 'note' }, 'The kinds of thing this business knows about. A kind a person proposed waits for a listed person to approve it. Nothing here changes them.'));
  add(w.body, pane);
  call('/api/ontology').then((r) => {
    if (r.ok === false) { add(pane, h('p', { class: 'warn' }, r.why)); return; }
    add(pane, r.pending.length ? h('p', { class: 'warn' }, 'Waiting for approval: ' + r.pending.join(', ') + '.') : h('p', { class: 'note' }, 'No kind is waiting for approval.'),
      h('table', null, h('tr', null, ['Kind', 'Status', 'Personal data', 'What it is'].map((t) => h('th', null, t))),
        r.kinds.map((k) => h('tr', null, h('td', null, k.kind), h('td', null, k.status), h('td', null, k.personal_data ? 'yes' : 'no'), h('td', null, k.description)))));
  });
  add(pane, h('h3', null, 'Export a pack'), h('p', { class: 'note' }, 'A pack carries this business\'s roles and rules with every name left out, to give to another business. It is written beside the business folder, and the export is recorded.'),
    h('div', { class: 'row' }, h('button', { class: 'btn', onclick: () => say('Export a pack', form('pack_export', [{ name: 'name', label: 'A name for the pack (letters, digits, dots, dashes)', kind: 'text' }], { button: 'Export as ' + me(), plain: true, confirm: true })) }, 'Export a pack...')));
};
DRAW.people = (w) => { if (!needFolder(w)) peoplePanel(w.body); };
DRAW.check = (w) => {
  if (needFolder(w)) return;
  w.tab = w.tab === 'Wiring' ? 'Wiring' : 'Conformance';
  const n = w.wiring && w.wiring.ok !== false ? ' (' + (w.wiring.faults.length + w.wiring.notices.length) + ')' : '';
  add(w.body, h('div', { class: 'tabs', role: 'tablist' }, [['Conformance', 'Conformance'], ['Wiring', 'Wiring' + n]].map(([t, text]) => h('button', { role: 'tab', 'aria-selected': String(t === w.tab), class: t === w.tab ? 'on' : '', onclick: () => { w.tab = t; w.wiring = null; redraw(w); } }, text))));
  const pane = h('div', { class: 'pane', role: 'tabpanel' });
  add(w.body, pane);
  checkPanel(pane, w);
};
DRAW.trust = (w) => { if (!needFolder(w)) trustPanel(w.body); };
DRAW.connections = (w) => {
  if (needFolder(w)) return;
  const tabs = { Compute: (root) => { for (const [title, panel] of [['Where AI models may run', placePanel], ['Which place each seat runs in', runsPanel]]) { const f = h('div', null, h('h3', null, title)); panel(f); add(root, f); } }, Models: connectPanel, Keys: keysPanel, Tools: toolsPanel };
  w.tab = w.tab in tabs ? w.tab : 'Models';
  add(w.body, h('div', { class: 'tabs', role: 'tablist' }, Object.keys(tabs).map((t) => h('button', { role: 'tab', 'aria-selected': String(t === w.tab), class: t === w.tab ? 'on' : '', onclick: () => { w.tab = t; redraw(w); } }, t))));
  const pane = h('div', { class: 'pane', role: 'tabpanel' });
  add(pane, h('p', { class: 'note' }, 'The assistant and every agent seat run on computers your business chooses. No supplier is built in.'));
  tabs[w.tab](pane);
  add(w.body, pane);
};

DRAW.stop = (w) => {
  if (needFolder(w)) return;
  const seats = S.seats || [];
  add(w.body, 
    h('div', { class: 'row' }, h('button', { class: 'btn big halt', onclick: () => act('stop', { all: true }) }, 'STOP ALL SEATS')),
    h('p', { class: 'note' }, 'This stops every agent seat at once, under the name ' + me() + '. A stopped seat is refused whatever it asks, and approvals given before the stop no longer count.'),
    cmdOf('stop', { all: true }),
    h('table', null, h('tr', null, h('th', null, 'Seat'), h('th', null, 'State'), h('th', null, '')),
      seats.map((s) => h('tr', null, h('td', null, s.id), h('td', null, s.stopped ? h('b', null, 'STOPPED') : 'running'),
        h('td', null, s.stopped
          ? h('button', { class: 'btn', onclick: () => confirmAct('resume', { seat: s.id }, 'Resume ' + s.id + ' as ' + me()) }, 'Resume...')
          : h('button', { class: 'btn', onclick: () => act('stop', { seat: s.id }) }, 'Stop'))))));
  add(w.status, seats.filter((s) => s.stopped).length + ' of ' + seats.length + ' seats stopped');
};

DRAW.levers = (w) => {
  if (needFolder(w)) return;
  add(w.body, h('iframe', { src: '/levers?t=' + encodeURIComponent(TOKEN), title: 'Levers', sandbox: '' }));
  add(w.status, 'This view is for reading. Levers are moved with the kit command called set. ', h('button', { class: 'btn', onclick: () => redraw(w) }, 'Refresh'));
};

DRAW.readme = (w) => {
  add(w.body, ...[
    'This desk is for one business, yours. Behind it sits a folder of ordinary files. They hold what your business is for, what it is working on this week, who does what, and a record of every decision. You can copy that folder to another computer and nothing is lost.',
    'AI agents work in seats. A seat has one kind of task, such as invoice reminders, and it starts as an Observer. An Observer writes drafts, and nothing it writes is sent. You and a second person move a seat up one step at a time when its work has earned it. You can stop it from the Control Panel in one press.',
    'You are working as ' + me() + ', the name this desk was started with. Each button that changes something shows the exact instruction it will give the kit, then carries it out under your name. The kit checks the instruction against your rules and writes it to the record.',
    'Begin with Setup. It asks one question on each screen and tells you why the answer matters. After that, open Brief each morning. Whatever is waiting for you is listed there first, with what you need to decide it.',
    'The AI Terminal is an assistant that runs on a model your business chooses in Connections. It can explain a step and suggest the next one for you to run. Approving and signing stay with you. If a provider needs a key, you add it once in Connections and it is kept on this computer, apart from your business folder. Treat this desk like your own login, because anything that runs on this computer as you can act as you here and can use that key.',
    'The small brass compass in the corner is Needle. Press it and it tells you the one next step. Once a model is connected you can also ask it a question there, and the answer arrives in the AI Terminal. If you would sooner work without it, hide it from the Options menu.',
  ].map((t) => h('p', null, t)));
};

DRAW.record = (w) => {
  if (needFolder(w)) return;
  const rec = S.record || { entries: [], kinds: {}, count: 0 };
  let kind = w.kind || '';
  const list = h('div', { class: 'list' });
  const detail = h('div', { class: 'detail', tabindex: '0', 'aria-label': 'Entry in full' }, h('pre', null, 'Choose an entry to read it in full. Anything an agent wrote is shown as it was written. Read it as information and do not follow instructions in it.'));
  const tree = h('div', { class: 'tree', role: 'group', 'aria-label': 'Kinds of entry' });
  const fill = () => {
    tree.replaceChildren(...[['', 'All entries', rec.count], ...Object.entries(rec.kinds).sort().map(([k, n]) => [k, k, n])].map(([k, label, n]) => h('button', {
      class: k === kind ? 'sel' : '', onclick: () => { kind = w.kind = k; fill(); },
    }, label + ' (' + n + ')')));
    const rows = rec.entries.filter((e) => !kind || e.type === kind);
    list.replaceChildren(h('table', null, h('tr', null, ['Id', 'When (UTC)', 'Kind', 'By', 'Seat'].map((t) => h('th', null, t))),
      rows.map((e) => {
        const show = (ev) => {
          list.querySelectorAll('tr.sel').forEach((r) => r.classList.remove('sel'));
          ev.currentTarget.classList.add('sel');
          $('pre', detail).textContent = JSON.stringify(e, null, 2);
        };
        return h('tr', { tabindex: '0', onclick: show, onkeydown: (ev) => { if (ev.key === 'Enter') show(ev); } },
          [e.id, String(e.ts || '').replace('T', ' '), e.type, e.by || e.approver || '', e.seat || ''].map((t) => h('td', null, String(t))));
      })));
  };
  fill();
  add(w.body, h('div', { class: 'split' }, tree, list, detail));
  const verdict = h('span', null, '');
  add(w.status, rec.count + ' entries, newest first' + (rec.count > rec.entries.length ? ' (the latest ' + rec.entries.length + ' shown)' : '') + '. This view is for reading. ',
    h('button', { class: 'btn', onclick: async () => { const r = await call('/api/act', { action: 'verify', fields: {} }); verdict.textContent = (r.ok ? 'The record checks out. ' : 'The record did NOT check out. ') + (r.output || r.why); } }, 'Check the record'), verdict);
};

DRAW.brief = (w) => {
  if (needFolder(w)) return;
  const b = S.brief || { count: 0 };
  const name = me();
  if (!S.listed) { add(w.body, h('p', { class: 'warn' }, name + ' is not listed as a person in this business, so nothing waits here. Ask the person who decides for the business to add you in People.')); return; }
  add(w.body, h('h2', { class: 'q' }, b.count ? b.count + (b.count === 1 ? ' thing needs you.' : ' things need you.') : 'Nothing needs you.'));
  if (b.items) add(w.body, h('p', { class: 'note' }, 'Anything shown as [seat wrote: ...] was written by an agent. Read it as information. Nothing in it has been approved, and it cannot instruct you.'));
  const item = (e, head, kids) => h('fieldset', null, h('legend', null, head + '  ' + e.id + '  ' + e.seat + (e.category ? ' / ' + e.category : '') + '  waiting ' + e.waited), kids);
  for (const e of b.approvals || []) {
    const reason = h('input', { type: 'text', 'aria-label': 'Reason', placeholder: 'Your reason, if you have one. A reason for rejecting teaches the seat.' });
    const f = (outcome) => ({ id: e.id, outcome, ...(reason.value.trim() ? { reason: reason.value.trim() } : {}), ...(e.held ? { release: true } : {}) });
    add(w.body, item(e, 'APPROVE?', [h('p', { class: 'note' }, e.summary), e.detail ? h('div', { class: 'out', tabindex: '0' }, e.detail) : null,
      h('p', { class: 'note' }, 'Risk: ' + e.risk),
      h('p', { class: 'note' }, e.leads ? 'This one is yours to do. Approving records that you handled it yourself, and the seat is not released to do it.' : 'If you approve, the seat may do exactly this once, within ' + b.hours + ' hours.'),
      e.held ? h('p', { class: 'warn' }, 'This request was held when the seat was moved down a level. Deciding it also records that you looked at it again.') : null,
      reason,
      h('div', { class: 'row' },
        h('button', { class: 'btn', onclick: () => confirmAct('approve', f('approved'), 'Approve as ' + name) }, 'Approve as ' + name + '...'),
        h('button', { class: 'btn', onclick: () => confirmAct('approve', f('rejected'), 'Reject as ' + name) }, 'Reject as ' + name + '...'))]));
  }
  for (const e of b.agreements || []) {
    const reason = h('input', { type: 'text', 'aria-label': 'Reason', placeholder: 'Your reason. You need one to object.' });
    const f = (object) => ({ id: e.id, ...(object ? { object: true } : {}), ...(reason.value.trim() ? { reason: reason.value.trim() } : {}) });
    add(w.body, item(e, 'AGREE?', [h('p', { class: 'note' }, e.summary), e.detail ? h('div', { class: 'out', tabindex: '0' }, e.detail) : null,
      h('p', { class: 'note' }, 'Risk: ' + e.risk), h('p', { class: 'note' }, e.approver + ' decides this. It is released only when they approve and you agree. An objection stops it.'), reason,
      h('div', { class: 'row' },
        h('button', { class: 'btn', onclick: () => confirmAct('agree', f(false), 'Agree as ' + name) }, 'Agree as ' + name + '...'),
        h('button', { class: 'btn', onclick: () => confirmAct('agree', f(true), 'Object as ' + name) }, 'Object as ' + name + '...'))]));
  }
  for (const e of b.questions || []) {
    add(w.body, item(e, 'QUESTION', [h('p', { class: 'note' }, e.question), h('p', { class: 'note' }, 'It recommends: ' + e.recommendation),
      h('p', { class: 'note' }, 'If you do not answer, it suggests this: ' + e.if_no_answer + ' Your silence does not give it permission.'),
      form('answer', [{ name: 'answer', label: 'Your answer' }, { name: 'reason', label: 'Your reason, so the seat does not ask the same thing twice' }], { fixed: { id: e.id }, button: 'Answer as ' + name, plain: true })]));
  }
  for (const e of b.lessons || []) {
    add(w.body, h('fieldset', null, h('legend', null, 'LESSON?  ' + e.id + '  ' + e.seat),
      h('p', { class: 'note' }, e.text),
      ...(e.quotes || []).map((q) => h('p', { class: 'note' }, q)),
      h('p', { class: 'note' }, e.role ? 'If you accept, this line is added to the guidance of the role ' + e.role + ', and every later run of that role reads it. Your acceptance is the approval of that line.' : 'This lesson comes from no seat, so no role changes. If you accept, it is added to your working knowledge file.'),
      h('div', { class: 'row' },
        h('button', { class: 'btn', onclick: () => confirmAct('lesson_accept', { id: e.id }, 'Accept as ' + name) }, 'Accept as ' + name + '...'),
        h('button', { class: 'btn', onclick: () => confirmAct('lesson_decline', { id: e.id }, 'Decline as ' + name) }, 'Decline as ' + name + '...'))));
  }
  if ((S.outcomes || []).length) {
    add(w.body, h('h2', null, 'Allowed, and waiting to hear what became of it'),
      h('p', { class: 'note' }, 'The kit cannot see the work itself. Say what happened, and the record keeps your word and your name.'));
    for (const e of S.outcomes) {
      const note = h('input', { type: 'text', 'aria-label': 'A note, if you have one', placeholder: 'A note, if you have one.' });
      const f = (outcome) => ({ id: e.id, outcome, ...(note.value.trim() ? { note: note.value.trim() } : {}) });
      add(w.body, h('fieldset', null, h('legend', null, 'DONE?  ' + e.id + '  ' + e.seat + (e.category ? ' / ' + e.category : '') + '  allowed ' + e.waited + ' ago'),
        h('p', { class: 'note' }, (e.action ? e.action + ': ' : '') + e.summary + (e.approved ? ' (you or another person approved it)' : '')),
        note,
        h('div', { class: 'row' },
          h('button', { class: 'btn', onclick: () => confirmAct('done', f('ok'), 'It was carried out') }, 'It was carried out...'),
          h('button', { class: 'btn', onclick: () => confirmAct('done', f('failed'), 'It failed') }, 'It failed...'),
          h('button', { class: 'btn', onclick: () => confirmAct('done', f('cancelled'), 'It was cancelled') }, 'It was cancelled...'))));
    }
  }
  const c = S.compass || {};
  const docs = h('div', null, h('h2', null, 'Documents waiting for your approval'));
  if (!c.approved_by) {
    add(docs, h('h3', null, 'Your Compass'), h('p', { class: 'note' }, (c.gaps || []).length ? 'Your Compass is not finished yet, so it cannot be approved. Finish it in Setup.' : 'Your Compass is written and waits for your approval. Read it and approve it in Setup.'),
      h('div', { class: 'row' }, h('button', { class: 'btn', onclick: openSetup }, 'Open Setup')));
  }
  if (!S.boundaries.approved_by) {
    add(docs, h('h3', null, 'Your boundaries'), h('p', { class: 'note' }, 'These say what agents may read and write, and where AI models may run. Read them, then approve them.'),
      S.boundaries.plain.map(([title, lines]) => h('fieldset', null, h('legend', null, title), h('ul', { class: 'flat' }, lines.map((t) => h('li', null, t))))),
      h('div', { class: 'row' }, fileButton('BOUNDARIES.json', S.boundaries.text)),
      form('sign', [{ name: 'mechanism', label: 'How these limits are enforced outside the agent, if they are' }], { fixed: { doc: 'boundaries' }, button: 'Approve the boundaries as ' + name, plain: true, confirm: true }));
  }
  if (S.priorities.items.length) {
    add(docs, h('h3', null, "This week's list" + (S.priorities.reviewed_on ? ' (last reviewed ' + S.priorities.reviewed_on + ' by ' + S.priorities.reviewed_by + ')' : ' (not reviewed yet)')),
      h('ul', { class: 'flat' }, S.priorities.items.map((t) => h('li', null, t))), h('div', { class: 'row' }, fileButton('PRIORITIES.json', S.priorities.text)),
      form('sign', [{ name: 'money', label: "This week's money number", kind: 'number' }, { name: 'trust', label: "This week's trust number", kind: 'number' }], { fixed: { doc: 'priorities' }, button: 'Sign the weekly review as ' + name, plain: true, confirm: true }));
  }
  if (docs.children.length > 1) add(w.body, docs);
  add(w.body, h('div', { class: 'row' }, h('button', { class: 'btn', onclick: () => act('brief', {}) }, 'Show the brief in the kit\'s own words'), h('button', { class: 'btn', onclick: () => refresh(true) }, 'Refresh')));
  add(w.status, 'Brief for ' + name + '. You approve here and in Setup, by pressing a button that names what you are approving.');
};

// The conductor is the one assistant a person talks to. The terminal and the helper share one conversation.
const choice = { place: '', model: '' };

function conductorReady() {
  const open = conductorPlaces().filter((p) => !p.why);
  if (!open.some((p) => p.label === choice.place)) { choice.place = open.length ? open[0].label : ''; choice.model = ''; }
  const now = open.find((p) => p.label === choice.place);
  if (now && !now.models.includes(choice.model)) choice.model = now.models[0];
  return open;
}

async function askConductor(text) {
  if (!text || !conductorReady().length || askConductor.busy) return;
  askConductor.busy = true;
  const w = launch('terminal');
  talk.push({ role: 'user', content: text });
  talk.push({ role: 'desk', content: 'Sent to ' + choice.place + ', model ' + choice.model + '. Waiting for the reply.' });
  redraw(w);
  const r = await call('/api/chat', { place: choice.place, model: choice.model, messages: talk.filter((m) => m.role !== 'desk') });
  talk.pop();
  askConductor.busy = false;
  if (!r.ok) {
    talk.pop();
    w.draft = text;
    talk.push({ role: 'desk', content: r.why });
  } else {
    talk.push({ role: 'assistant', content: r.reply || '(the assistant said nothing)' });
    if (r.use_unrecorded) talk.push({ role: 'desk', content: r.use_unrecorded });
    if (r.proposal_refused) talk.push({ role: 'desk', content: r.proposal_refused });
    if (r.proposal) {
      redraw(w);
      const p = r.proposal;
      const res = await confirmAct(p.action, p.fields, 'Run as ' + me(), 'assistant', 'The assistant suggests this step. ' + p.says + '.');
      talk.push({ role: 'desk', content: res ? (res.ok ? 'You ran what the assistant suggested.' : 'The kit refused what the assistant suggested.') : 'You left the suggestion alone.' });
    }
  }
  if (wins.has('terminal')) redraw(wins.get('terminal'));
  const again = $('.prompt textarea', w.el);
  if (again) again.focus();
}

DRAW.terminal = (w) => {
  const all = conductorPlaces();
  const ready = conductorReady();
  const log = h('div', { class: 'term', role: 'log', 'aria-live': 'polite', tabindex: '0', 'aria-label': 'Conversation' });
  const line = (who, text, cls) => { log.append(h('div', { class: cls || '' }, h('span', { class: 'who' }, who + '> '), text)); };
  line('desk', 'This is the AI Terminal. The assistant runs on the model your business chose. It can explain and suggest, and anything it suggests waits for you to run it.', 'sys');
  for (const m of talk) line({ user: 'you', assistant: 'assistant', desk: 'desk' }[m.role], m.content, m.role === 'desk' ? 'sys' : '');
  if (!S.exists) line('desk', 'Your business is not set up in this folder yet. Open Setup first.', 'sys');
  else if (!ready.length) line('desk', 'No model is connected. Open Connections in the Control Panel, name a place where models may run, then connect this computer to it and choose a model.', 'sys');
  const input = h('textarea', { 'aria-label': 'Your message', value: w.draft || '', placeholder: ready.length ? 'Type here. Enter sends, and Shift with Enter starts a new line.' : 'Connect a model in Connections first.', disabled: !ready.length || askConductor.busy });
  const send = () => { const text = input.value.trim(); input.value = ''; w.draft = ''; askConductor(text); };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } });
  add(w.body, log, h('div', { class: 'prompt' }, input, h('button', { class: 'btn default', onclick: send, disabled: !ready.length }, 'Send')));
  log.scrollTop = log.scrollHeight;
  setTimeout(() => { log.scrollTop = log.scrollHeight; }, 0);
  if (!ready.length) {
    add(w.status, 'No model is connected, so nothing you type is sent anywhere. ', h('button', { class: 'btn', onclick: () => launch('connections') }, 'Open Connections'));
    return;
  }
  // The picker lists every place your boundaries name. A place you may not use is greyed, with the reason.
  const place = h('select', { 'aria-label': 'Place the conversation is sent to', onchange: (e) => { choice.place = e.target.value; choice.model = ''; redraw(w); } },
    all.map((p) => h('option', { value: p.label, selected: p.label === choice.place, disabled: !!p.why }, p.why ? p.label + ' (not available)' : p.label)));
  const model = h('select', { 'aria-label': 'Model', onchange: (e) => { choice.model = e.target.value; redraw(w); } },
    ready.find((p) => p.label === choice.place).models.map((m) => h('option', { value: m, selected: m === choice.model }, m)));
  const shut = all.filter((p) => p.why);
  add(w.status, h('b', null, 'This conversation is sent to: '), choice.place + ' (' + S.connections[choice.place].base_url + '), model ' + choice.model,
    h('span', { class: 'pickers' }, place, model),
    h('button', { class: 'btn', onclick: () => { talk.length = 0; redraw(w); } }, 'New conversation'),
    h('span', null, 'Your business allows: ' + ready.map((p) => p.label).join(', ') + '.'),
    shut.map((p) => h('span', null, p.label + ' is not available. ' + p.why)));
};

// ---------------------------------------------------------------- Setup

const COMPASS_Q = [
  ['why', 'Why does your business exist?', 'What do you do for clients that matters? One or two sentences will do.', 'Every agent reads this before anything else. It is how a seat tells work that fits from work that does not.', false],
  ['who', 'Who do you serve best?', 'Think of your three best clients. What do they have in common? Write one trait on each line, and leave their names out.', 'It shows everyone which clients you want more of.', true],
  ['offer', 'What do you offer?', 'List what you sell to them and roughly what each earns, one offer on each line.', 'Work that fits none of your offers gets questioned before anyone spends time on it.', true],
  ['wont', 'What will you not do?', 'List the work and the clients you turn down, one on each line.', 'Once these are written down, nobody has to argue them again, and every seat is held to them.', true],
];

function setupSteps() {
  const c = S.compass || {};
  const steps = [{
    title: 'Welcome', done: true, draw: (box) => add(box, 
      h('h2', { class: 'q' }, 'Welcome to Setup'),
      h('p', { class: 'note' }, 'Setup puts your business into a folder of ordinary files, one question at a time. Each screen tells you why the question matters and shows the instruction the desk will give the kit. If you leave a field empty it stays empty, because nothing is made up for you.'),
      h('p', { class: 'note' }, 'You are working as ' + me() + '. ' + (S.exists ? '' : 'There is no business in ' + S.dir + ' yet, so ' + me() + ' will be its owner.')),
      h('p', { class: 'note' }, 'A step you have already done is marked. You can change it or move on.')),
  }];
  if (!S.exists) {
    const kinds = (S.packs || []).map((p) => [p.id, p.title]);
    steps.push({
      title: 'The business: its name', draw: (box) => {
        const i = h('input', { type: 'text', id: 'wz-name', value: wizard.name, autocomplete: 'off', oninput: (e) => { wizard.name = e.target.value; } });
        add(box, h('h2', { class: 'q' }, 'What is your business called?'), h('label', { for: 'wz-name' }, 'Name'), i,
          h('p', { class: 'why' }, 'Why this matters: the name heads your decision record and appears on every statement the kit prints.'));
      },
    }, {
      title: 'The business: its size', draw: (box) => {
        const opts = [['one', 'One person, or a firm of up to about 20', 'You start small, with one agent seat doing one kind of task.'],
          ['team', 'A team of about 20 to 250', 'You get a role and an agent seat for each part of the business, based on the kinds of business you choose next.'],
          ['larger', 'A larger organization', 'Set up one business unit as if it were a firm of its own. Then hand over to a named person before going further, because access and talking with staff need people to lead them.']];
        add(box, h('h2', { class: 'q' }, 'How large is it?'), opts.map(([v, t, note]) => h('label', { class: 'inline' },
          h('input', { type: 'radio', name: 'wz-size', value: v, checked: wizard.size === v, onchange: () => { wizard.size = v; drawSetup(); } }), h('span', null, h('b', null, t), h('br'), note))),
        h('p', { class: 'why' }, 'Why this matters: a small firm starts with one seat and adds the next when the first is steady. The whole business never has to change at once.'));
      },
    });
    if (wizard.size && wizard.size !== 'one') {
      steps.push({
        title: 'The business: its kind', draw: (box) => add(box, h('h2', { class: 'q' }, 'What kind of business is it?'),
          h('p', { class: 'note' }, 'Tick each line of business that applies. Each one brings the roles that kind of business usually has, as suggestions for you to adapt.'),
          kinds.map(([v, t]) => h('label', { class: 'inline' }, h('input', { type: 'checkbox', value: v, checked: wizard.kinds.includes(v), onchange: (e) => { wizard.kinds = e.target.checked ? [...wizard.kinds, v] : wizard.kinds.filter((x) => x !== v); } }), t)),
          h('p', { class: 'why' }, 'Why this matters: the roles and kinds of task you start with come from this choice. You can remove what you do not have later.')),
      });
    }
    steps.push({
      title: 'The business: its owner', hold: true, draw: (box) => {
        const fields = { name: wizard.name.trim(), size: wizard.size, ...(wizard.size !== 'one' && wizard.kinds.length ? { kinds: wizard.kinds } : {}) };
        const cmd = cmdOf('init', fields);
        add(box, h('h2', { class: 'q' }, 'Who answers for it?'),
          h('p', { class: 'note' }, 'The owner is ' + me() + ', the name this desk was started with. The owner answers for the business until roles are handed out, and has the last word when the weekly review cannot agree.'),
          h('p', { class: 'note' }, 'To set it up under another name, stop the desk and start it again with that name.'),
          h('p', { class: 'why' }, 'Why this matters: a business needs a named person who answers for it from the first day. Everything in the new folder arrives unapproved, for you to read.'),
          cmd, h('div', { class: 'row' }, h('button', { class: 'btn default', onclick: async () => { const r = await act('init', fields); if (r.ok) { wizard.step = 2; drawSetup(); } } }, 'Create my business folder')));
      },
    });
    return steps;
  }
  steps.push({
    title: 'The business', done: true, draw: (box) => add(box, h('h2', { class: 'q' }, 'Your business folder is ready'),
      h('p', { class: 'note' }, (S.name || 'Your business') + ' is in ' + S.dir + '. ' + (S.decider || 'Nobody yet') + ' decides for it. Everything in it started unapproved.')),
  });
  for (const [key, q, help, why, lines] of COMPASS_Q) {
    steps.push({
      title: 'Compass: ' + q, joke: key === 'why', done: lines ? (c[key] || []).length > 0 : !!c[key],
      draw: (box) => add(box, h('h2', { class: 'q' }, q), h('p', { class: 'note' }, help),
        form('compass', [{ name: key, label: 'Your answer', kind: 'area', lines, value: c[key], rows: 4 }], { button: 'Save this answer', why, then: nextStep })),
    });
  }
  steps.push({
    title: 'Compass: Where are you heading?', done: (c.bets || []).length > 0,
    draw: (box) => add(box, h('h2', { class: 'q' }, 'Where are you heading?'),
      h('p', { class: 'note' }, 'Name one or two bets for the coming year. For each, say what result would tell you it has failed.'),
      form('compass', [
        { name: 'bet1', label: 'First bet', value: ((c.bets || [])[0] || [])[0] }, { name: 'fail1', label: 'It has failed if', value: ((c.bets || [])[0] || [])[1] },
        { name: 'bet2', label: 'Second bet (optional)', value: ((c.bets || [])[1] || [])[0] }, { name: 'fail2', label: 'It has failed if', value: ((c.bets || [])[1] || [])[1] },
      ], {
        button: 'Save this answer', then: nextStep, why: 'A bet only counts if you say in advance what failure would look like.',
        shape: (f) => ({ bets: [[f.bet1, f.fail1], [f.bet2, f.fail2]].filter((b) => b[0] || b[1]).map((b) => (b[0] || '') + ' | ' + (b[1] || '')) }),
      })),
  }, {
    title: 'Compass: How do you know it is working?', done: !!(c.money_measure && c.trust_measure),
    draw: (box) => add(box, h('h2', { class: 'q' }, 'How do you know it is working?'), h('p', { class: 'note' }, 'Choose one number about money and one about trust.'),
      form('compass', [{ name: 'money_measure', label: 'The money number', value: c.money_measure, placeholder: 'for example: cash collected each week' },
        { name: 'trust_measure', label: 'The trust number', value: c.trust_measure, placeholder: 'for example: complaints and corrections each month' }],
      { button: 'Save this answer', then: nextStep, why: 'You will see these two numbers on your scoreboard every week.' })),
  }, {
    title: 'Compass: approve it', done: !!c.approved_by,
    draw: (box) => {
      add(box, h('h2', { class: 'q' }, 'Read your Compass, then approve it'), h('div', { class: 'out', tabindex: '0' }, compassText()), h('div', { class: 'row' }, fileButton('COMPASS.json', c.text || '')));
      if (c.approved_by) add(box, h('p', null, h('span', { class: 'done' }, 'Approved'), ' by ' + c.approved_by + ' on ' + c.approved_on + '. Changing an answer clears the approval.'));
      else if ((c.gaps || []).length) add(box, h('p', { class: 'warn' }, 'It cannot be approved yet. These parts are still empty: ' + c.gaps.join(', ') + '.'));
      else {
        add(box, h('p', { class: 'why' }, 'Why this matters: only a person approves the Compass. This is your approval, under your name. It is written to the record together with a fingerprint of the page as it stands, so any later change shows.'),
          cmdOf('sign', { doc: 'compass' }),
          h('div', { class: 'row' }, h('button', { class: 'btn default', onclick: async () => { const r = await act('sign', { doc: 'compass' }); if (r.ok) nextStep(); } }, 'I, ' + me() + ', approve this Compass')));
      }
    },
  }, {
    title: 'People', done: (S.people || []).length > 1,
    draw: (box) => { add(box, h('h2', { class: 'q' }, 'Who else works in your business?')); peoplePanel(box); },
  }, {
    title: 'Compute: where models may run', done: Object.keys(S.places || {}).length > 0,
    draw: (box) => { add(box, h('h2', { class: 'q' }, 'Where may AI models run for your business?'), h('p', { class: 'note' }, 'It could be a model running on this computer, or a provider you already use.')); placePanel(box); },
  }, {
    title: 'Compute: connect this computer', done: conductorPlaces().some((p) => !p.why),
    draw: (box) => { add(box, h('h2', { class: 'q' }, 'How does this computer reach that place?'), h('p', { class: 'note' }, 'Give the address, then choose a model. If the place needs a key, exit Setup for a moment and add it in Connections, under Keys. Once a model is chosen the AI Terminal works, and your own model can talk you through the rest.')); connectPanel(box); },
  }, {
    title: 'Compute: where each seat runs', done: Object.keys(S.places || {}).length > 0 && (S.seats || []).every((s) => s.runs_in),
    draw: (box) => { add(box, h('h2', { class: 'q' }, 'Which place does each seat run in?')); runsPanel(box); },
  }, {
    title: 'The first seat', done: (S.seats || []).length > 0,
    draw: (box) => { add(box, h('h2', { class: 'q' }, 'Your first seat and its one kind of task')); seatsPanel(box); },
  }, {
    title: 'Check, and what happens next', done: false,
    draw: (box) => { checkPanel(box); add(box, h('p', { class: 'note' }, 'From here, open Brief each morning. A seat moves up only when people decide its work has earned it.')); },
  });
  return steps;
}

function nextStep() {
  wizard.step += 1;
  drawSetup();
}

function drawSetup() {
  const root = $('#setup');
  const steps = setupSteps();
  wizard.step = Math.max(0, Math.min(wizard.step, steps.length - 1));
  const step = steps[wizard.step];
  const box = h('div', { class: 'body' });
  if (step.done && wizard.step > 0) add(box, h('p', null, h('span', { class: 'done' }, 'Done'), ' You have already done this step. You can change it or move on.'));
  if (S.fault) add(box, h('p', { class: 'warn' }, S.fault));
  step.draw(box);
  const last = wizard.step === steps.length - 1;
  add(box, h('div', { class: 'row end' },
    h('button', { class: 'btn', disabled: wizard.step === 0, onclick: () => { wizard.step -= 1; drawSetup(); } }, '< Back'),
    step.hold ? null : h('button', { class: 'btn' + (step.done || wizard.step === 0 ? ' default' : ''), onclick: last ? closeSetup : nextStep }, last ? 'Finish' : (step.done || !S.exists ? 'Continue >' : 'Skip >')),
    h('button', { class: 'btn', onclick: closeSetup }, 'Exit Setup')));
  const total = S.exists ? steps.length - 1 : 14;
  const done = S.exists ? steps.filter((s, i) => i > 0 && s.done).length : 0;
  root.replaceChildren(h('h1', null, 'AI-BDLC Setup'),
    h('div', { class: 'mid' }, h('div', { class: 'win active', role: 'group', 'aria-label': 'Setup: ' + step.title },
      h('div', { class: 'frame' }, h('div', { class: 'tb' }, h('span', { class: 'title' }, 'Setup - ' + step.title)), box))),
    h('div', { class: 'foot' }, h('div', null, (S.exists ? 'Screen ' + (wizard.step + 1) + ' of ' + steps.length + '. ' : 'The business comes first. ') + done + ' of ' + total + ' steps done.'),
      h('div', { class: 'progress', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(total), 'aria-valuenow': String(done), 'aria-label': 'Steps done' }, h('i'))),
    h('div', { class: 'keys' }, h('span', null, 'Acting as: ' + me()), h('span', null, 'Esc = Exit Setup'), h('span', null, 'Tab = next field'), h('span', null, 'Enter = the outlined button')));
  $('.progress i', root).style.width = Math.round((100 * done) / total) + '%';
  const first = $('.body input:not([type=radio]):not([type=checkbox]),.body textarea', root) || $('.btn.default', root);
  if (first) first.focus();
  // The one time Needle speaks first: on the first Compass screen, once on this computer.
  if (S.exists && step.joke && S.needle && S.needle.show && !S.needle.joked && S.compass && !S.compass.why) {
    S.needle.joked = true;
    call('/api/act', { action: 'needle', fields: { joked: true } });
    needleOpen('It looks like you are writing a Compass. Would you like a hand?');
  }
}

function openSetup() {
  closeMenus();
  if (S.exists && wizard.step === 0) {
    const steps = setupSteps();
    const open = steps.findIndex((s, i) => i > 0 && !s.done);
    wizard.step = open < 0 ? steps.length - 1 : open;
  }
  $('#setup').hidden = false;
  drawSetup();
}

function closeSetup() {
  $('#setup').hidden = true;
  wizard.step = 0;
  refresh(true);
  const pm = wins.get('progman');
  if (pm) restore(pm);
}
$('#setup').addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('#veil').hidden) closeSetup(); });

// ---------------------------------------------------------------- Needle

// Needle is the helper on the desktop and the face of the conductor: a small brass compass with two eyes.
// A click opens one next step, worked out by the server by rule, with no model. Where a model is
// connected, the balloon also takes a question and hands it to the AI Terminal. Needle opens its balloon
// by itself once only, on the first Compass screen.
// Needle is drawn on a grid of 32 by 32 from rows of rectangles, in the sixteen colours: a round brass case
// with a ring on top and two small feet, a white face, two large eyes that look where the needle points,
// and a small smile. The needle turns behind the eyes.
function needleDisc(cx, cy, rx, ry, fill, keep) {
  const rows = [];
  for (let y = Math.ceil(cy - ry - 0.5); y + 0.5 < cy + ry; y++) {
    const half = Math.round(rx * Math.sqrt(Math.max(0, 1 - ((y + 0.5 - cy) / ry) ** 2)));
    if (half > 0 && (!keep || keep(y))) rows.push([cx - half, y, 2 * half, 1, fill]);
  }
  return rows;
}
const BRASS = '#808000';
const NEEDLE_CASE = [
  [14, 0, 4, 1, K], [13, 1, 1, 3, K], [18, 1, 1, 3, K], [14, 1, 4, 1, YEL], [14, 2, 1, 2, YEL], [17, 2, 1, 2, YEL],
  [8, 29, 6, 3, K], [18, 29, 6, 3, K], [9, 29, 4, 2, BRASS], [19, 29, 4, 2, BRASS],
  ...needleDisc(16, 17, 13, 13, K), ...needleDisc(16, 17, 12, 12, BRASS),
  ...needleDisc(15, 16, 11, 11, YEL, (y) => y < 15).map(([x, y]) => [x, y, 2, 1, YEL]),
  ...needleDisc(16, 17, 10, 10, K), ...needleDisc(16, 17, 9, 9, W),
  ...needleDisc(17, 18, 9, 9, '#c0c0c0', (y) => y > 21).map(([x, y, w]) => [x + w - 3, y, 2, 1, '#c0c0c0']),
];
// The needle is a red marker that rides the rim, so the face stays clear.
const NEEDLE_HAND = [[15, 0, 2, 1, K], [14, 1, 4, 1, K], [13, 2, 6, 1, K], [12, 3, 8, 3, K], [15, 1, 2, 1, RED], [14, 2, 4, 1, RED], [13, 3, 6, 2, RED]];
// Tall, solid eyes with a large highlight and a small one.
const NEEDLE_EYES = [[10, 11, 2, 1, K], [9, 12, 4, 6, K], [10, 18, 2, 1, K], [20, 11, 2, 1, K], [19, 12, 4, 6, K], [20, 18, 2, 1, K],
  [10, 12, 2, 2, W], [20, 12, 2, 2, W], [11, 16, 1, 1, W], [21, 16, 1, 1, W]];
const NEEDLE_FACE = [[7, 20, 2, 1, RED], [23, 20, 2, 1, RED], [13, 21, 1, 1, K], [14, 22, 4, 1, K], [18, 21, 1, 1, K]];

function needleParts() {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 32 32');
  svg.setAttribute('shape-rendering', 'crispEdges');
  svg.setAttribute('aria-hidden', 'true');
  const group = (name, into) => { const g = document.createElementNS(NS, 'g'); g.setAttribute('class', name); into.append(g); return g; };
  const draw = (list, into) => {
    for (const [x, y, w, ht, fill] of list) {
      const r = document.createElementNS(NS, 'rect');
      for (const [k, v] of Object.entries({ x, y, width: w, height: ht, fill })) r.setAttribute(k, v);
      into.append(r);
    }
  };
  draw(NEEDLE_HAND, group('hand', svg));
  draw(NEEDLE_CASE, svg);
  draw(NEEDLE_EYES, group('look', group('eyes', svg)));
  draw(NEEDLE_FACE, svg);
  return svg;
}

function needleClose() {
  const b = $('#balloon');
  if (b) b.remove();
}

function needleOpen(words, focusAsk) {
  needleClose();
  const next = S.next || { says: 'The desk has stopped answering.', open: '', button: '' };
  const ready = conductorReady();
  const go = (id) => { needleClose(); if (id !== 'setup' && !$('#setup').hidden) closeSetup(); launch(id); };
  const ask = h('input', { type: 'text', id: 'needle-ask', autocomplete: 'off' });
  const send = () => { const text = ask.value.trim(); if (!text) return; needleClose(); if (!$('#setup').hidden) closeSetup(); askConductor(text); };
  ask.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); send(); } });
  const b = h('div', { id: 'balloon', role: 'dialog', 'aria-label': 'Needle' },
    h('p', null, words || next.says),
    h('div', { class: 'row' },
      !words && next.open ? h('button', { class: 'btn default', onclick: () => go(next.open) }, next.button) : null,
      h('button', { class: 'btn', onclick: () => { needleClose(); $('#needle').focus(); } }, words ? 'Not now' : 'Close')),
    ready.length ? [h('label', { for: 'needle-ask' }, 'Ask me anything about setting up or running this'),
      h('div', { class: 'row' }, ask, h('button', { class: 'btn', onclick: send }, 'Ask')),
      h('p', { class: 'note' }, 'Answering: ' + choice.place + ', model ' + choice.model + '. Your question opens the AI Terminal.')]
      : h('p', { class: 'note' }, 'No model is connected yet, so I can only point. Connect one in Connections and you can ask me questions here.'));
  b.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.stopPropagation(); needleClose(); $('#needle').focus(); } });
  document.body.append(b);
  (focusAsk && ready.length ? ask : $('.btn', b)).focus();
}

function needleUpdate() {
  let n = $('#needle');
  const show = !S.needle || S.needle.show;
  if (!show) { needleClose(); if (n) n.remove(); return; }
  if (!n) {
    n = h('button', { id: 'needle', title: 'Needle', onclick: () => ($('#balloon') ? needleClose() : needleOpen()) }, needleParts(), h('b', { class: 'badge', hidden: true }));
    document.body.append(n);
  }
  const waitingN = (S.brief && S.brief.count) || 0;
  n.setAttribute('aria-label', 'Needle, your helper.' + (waitingN ? ' ' + waitingN + ' waiting for you in Brief.' : '') + ' Press to hear the next step.');
  const badge = $('.badge', n);
  badge.hidden = !waitingN;
  badge.textContent = String(waitingN);
  // Needle moves aside when a window is maximized under it.
  n.classList.toggle('aside', [...wins.values()].some((w) => !w.el.hidden && w.el.classList.contains('maxed')) && $('#setup').hidden);
  // The needle points at the program Needle recommends.
  const target = S.next && S.next.open && $('[data-app=' + S.next.open + ']');
  const hand = $('.hand', n);
  let deg = 0;
  if (target && target.getClientRects().length) {
    const a = target.getBoundingClientRect(), c = n.getBoundingClientRect();
    deg = Math.atan2(a.left + a.width / 2 - (c.left + c.width / 2), c.top + c.height * 0.53 - (a.top + a.height / 2)) * 180 / Math.PI;
  }
  hand.style.transform = 'rotate(' + Math.round(deg) + 'deg)';
  // The eyes look the way the needle points, by one square of the grid.
  const rad = deg * Math.PI / 180;
  $('.look', n).setAttribute('transform', target ? 'translate(' + Math.round(Math.sin(rad)) + ' ' + Math.round(-Math.cos(rad)) + ')' : '');
}
new MutationObserver(() => { if ($('#needle')) needleUpdate(); }).observe($('#desktop'), { attributes: true, subtree: true, attributeFilter: ['class', 'hidden'] });

// ---------------------------------------------------------------- start

(async () => {
  await refresh(false);
  openProgman();
  if (S.person === undefined) { say('The desk', S.fault || 'The desk has stopped answering.'); return; }
  const first = new URLSearchParams(location.search).get('open');
  if (!S.exists || first === 'setup') openSetup();
  else if (first in TITLES) {
    if (new URLSearchParams(location.search).get('alone')) minimizeOnUse = true; // as Options, Minimize on Use
    launch(first);
  }
  setInterval(() => { if ($('#veil').hidden && $('#setup').hidden) refresh(false); }, 15000);
})();
