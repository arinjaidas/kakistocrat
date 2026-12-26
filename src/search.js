/* Site-wide search: press / or Ctrl/⌘-K anywhere. Index: /api/search.json [[type, name, url, extra]] */
(function () {
  let IDX = null, open = false, hits = [], sel = 0;
  const TYPE = { s: 'Series', st: 'State', c: 'Country', t: 'Page', a: 'Article', p: 'Page', m: 'Map', co: 'Company' };
  const box = document.createElement('div'); box.className = 'qs'; box.hidden = true;
  box.innerHTML = '<div class="qs-in" role="dialog" aria-modal="true" aria-label="Search"><input type="search" placeholder="Jobs, rupee, Kerala, Infosys…" aria-label="Search" autocomplete="off" spellcheck="false"><button type="button" class="qs-x">Close</button><ul role="listbox"></ul><p class="qs-foot"><kbd>↑</kbd><kbd>↓</kbd> move · <kbd>Enter</kbd> open · <kbd>Esc</kbd> close</p></div>';
  document.body.appendChild(box);
  const q = box.querySelector('input'), ul = box.querySelector('ul');
  const norm = s => s.toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '');
  const load = () => IDX ? Promise.resolve(IDX) : fetch('/api/search.json').then(r => r.json()).then(d => (IDX = d.map(x => [...x, norm(x[1] + ' ' + (x[3] || ''))])));
  const score = (e, ws) => { const h = e[4], n = norm(e[1]); if (!ws.every(w => h.includes(w))) return -1; let s = 0; if (n.startsWith(ws[0])) s += 6; if (n.split(/[^a-z0-9]+/).includes(ws[0])) s += 3; s += { t: 4, st: 3, c: 2, s: 2, m: 2, p: 2, co: 1, a: 0 }[e[0]] || 0; return s - n.length / 80; };
  const render = () => { ul.innerHTML = hits.map((e, i) => `<li role="option"${i === sel ? ' aria-selected="true"' : ''} data-u="${e[2]}"><a href="${e[2]}" tabindex="-1" style="display:contents;color:inherit;text-decoration:none">${e[4] === '' ? '' : `<span class="qs-t qs-${e[0]}">${TYPE[e[0]]}</span>`}<b>${e[1].replace(/</g, '&lt;')}</b>${e[3] ? `<small>${String(e[3]).replace(/</g, '&lt;')}</small>` : ''}</a></li>`).join('') || (q.value ? '<li class="qs-none">Nothing found</li>' : ''); };
  const run = () => { const ws = norm(q.value).replace(/\bforex\b/g, 'foreign exchange').replace(/\bfii\b/g, 'fpi').replace(/\binterest rates?\b/g, 'rate').split(/\s+/).filter(Boolean); if (!ws.length) { hits = START; sel = -1; render(); return; } hits = IDX.map(e => [e, score(e, ws)]).filter(x => x[1] >= 0).sort((a, b) => b[1] - a[1]).slice(0, 12).map(x => x[0]); sel = 0; render(); };
  const START = [['Jobs and pay', '/economy/jobs/'], ['Inflation', '/economy/inflation/'], ['Growth', '/economy/growth/'], ['Rupee and reserves', '/external/'], ['Interest rates', '/economy/rates/'], ['Stock market', '/markets/'], ['Union Budget', '/economy/budget/'], ['States compared', '/states/'], ['All articles', '/archive/']].map(([n, u]) => ['p', n, u, '', '']);
  box.querySelector('.qs-x').addEventListener('click', () => hide());
  let from = null;
  const show = async () => { from = document.activeElement; open = true; box.hidden = false; q.value = ''; hits = START; sel = -1; render(); q.focus(); await load(); };
  const hide = () => { open = false; box.hidden = true; if (from && from !== document.body && from.focus) from.focus(); from = null; };
  q.addEventListener('input', () => IDX ? run() : load().then(run));
  q.addEventListener('keydown', e => { if (e.key === 'ArrowDown') { sel = Math.min(sel + 1, hits.length - 1); render(); e.preventDefault(); } else if (e.key === 'ArrowUp') { sel = Math.max(sel - 1, 0); render(); e.preventDefault(); } else if (e.key === 'Enter' && hits[sel]) location.href = hits[sel][2]; });
  ul.addEventListener('click', e => { const li = e.target.closest('li[data-u]'); if (li) location.href = li.dataset.u; });
  box.addEventListener('click', e => { if (e.target === box) hide(); });
  addEventListener('keydown', e => {
    if (open && e.key === 'Escape') { e.preventDefault(); hide(); return; }
    if (open && e.key === 'Tab') { e.preventDefault(); q.focus(); return; } // results are chosen with the arrow keys
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !typing && !document.getElementById('t-q'))) { e.preventDefault(); open ? hide() : show(); }
  });
  document.querySelectorAll('[data-qs]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); show(); }));
})();
