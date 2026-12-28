/* The Kakistocrat — client script. No dependencies. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const fmt = (v, d = 2) => Number(v).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const dateFmt = iso => { if (!iso) return '—'; const p = iso.split('-'); const m = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']; return p.length === 3 ? `${+p[2]} ${m[+p[1]-1]} ${p[0]}` : p.length === 2 ? `${m[+p[1]-1]} ${p[0]}` : iso; };

  /* ---------- menu ----------
     Wide screens: panels open on hover, focus or a tap. Phones: one full-screen list, areas fold open in place. */
  const menu = $('#menu'), mb = $('.menu-btn'), phone = matchMedia('(max-width:1180px)');
  if (menu && mb) {
    const areas = $$('.ma', menu), head = a => $('.ma-t', a);
    const fold = (a, on) => { a.classList.toggle('on', on); head(a).setAttribute('aria-expanded', on); };
    const only = (a, on) => areas.forEach(x => fold(x, x === a && on));
    const sheet = (on, cls) => { menu.classList.toggle('open', on); document.documentElement.classList.toggle('menu-on', on); mb.setAttribute('aria-expanded', on); mb.setAttribute('aria-label', on ? 'Close menu' : 'Menu');
      if (on) { const a = (cls && $('.ma.k-' + cls, menu)) || $('.ma[data-here]', menu); only(a, !!a); menu.scrollTop = 0; if (a) requestAnimationFrame(() => { const y = a.offsetTop - 12; if (y > menu.clientHeight / 2) menu.scrollTop = y; }); } else only(null, false); };
    mb.addEventListener('click', () => sheet(!menu.classList.contains('open')));
    $$('[data-open]').forEach(b => b.addEventListener('click', () => sheet(true, b.dataset.open)));
    areas.forEach(a => { const t = head(a); t.setAttribute('aria-expanded', 'false');
      t.addEventListener('click', e => { if (phone.matches || (e.pointerType === 'touch' && !a.classList.contains('on'))) { e.preventDefault(); only(a, !a.classList.contains('on')); } });
      a.addEventListener('pointerenter', e => { if (!phone.matches && e.pointerType === 'mouse') only(a, true); });
      a.addEventListener('pointerleave', e => { if (!phone.matches && e.pointerType === 'mouse') fold(a, false); });
      a.addEventListener('focusin', () => { if (!phone.matches) only(a, true); });
      a.addEventListener('focusout', e => { if (!phone.matches && !a.contains(e.relatedTarget)) fold(a, false); }); });
    document.addEventListener('click', e => { if (!phone.matches && !e.target.closest('.ma')) only(null, false); });
    addEventListener('keydown', e => { if (e.key !== 'Escape') return; if (menu.classList.contains('open')) { sheet(false); mb.focus(); } else { const a = areas.find(x => x.classList.contains('on')); if (a) { head(a).focus(); fold(a, false); } } });
    addEventListener('pageshow', () => sheet(false)); phone.addEventListener('change', () => sheet(false));
  }

  /* the section bar on a small phone starts at the page you are on */
  { const b = $('.bar-l'), c = b && $('[aria-current]', b); if (c && b.scrollWidth > b.clientWidth) b.scrollLeft = c.offsetLeft - 24; }

  /* ---------- difficult words: tap for the meaning, tap again, press Escape or tap elsewhere to close ---------- */
  { let box, from; const shut = () => { if (!box) return; box.remove(); box = null; from.setAttribute('aria-expanded', 'false'); };
    document.addEventListener('click', e => { const b = e.target.closest('.gl'), same = b && b === from && box; if (box && box.contains(e.target)) return; shut(); if (!b || same) return; from = b;
      box = document.createElement('span'); box.className = 'gl-box'; box.setAttribute('role', 'status'); box.textContent = b.dataset.d; b.after(box); b.setAttribute('aria-expanded', 'true');
      const r = b.getBoundingClientRect(), w = Math.min(320, innerWidth - 24), host = box.offsetParent.getBoundingClientRect(); box.style.width = w + 'px'; box.style.left = Math.max(12, Math.min(r.left, innerWidth - w - 12)) - host.left + 'px'; box.style.top = r.bottom - host.top + 6 + 'px'; });
    addEventListener('keydown', e => { if (e.key === 'Escape') shut(); }); addEventListener('resize', shut); }

  /* ---------- kept on the reader's own device, never sent anywhere: a chosen state and the time of the last visit ---------- */
  const keep = { get(k) { try { return JSON.parse(localStorage.getItem('kk-' + k)); } catch (e) { return null; } }, set(k, v) { try { v == null ? localStorage.removeItem('kk-' + k) : localStorage.setItem('kk-' + k, JSON.stringify(v)); return true; } catch (e) { return false; } } };
  { const sel = $('#mine-s'), out = $('#mine-r'), note = $('.mine-n');
    if (sel) { const show = n => { if (!n) { out.innerHTML = ''; note.hidden = false; return; } fetch('/api/mystate.json').then(r => r.json()).then(L => { const s = L.find(x => x.n === n); if (!s) return; note.hidden = true;
        out.innerHTML = s.r.map(([l, v, i, y]) => `<a href="${s.u}"><b>${esc(l)}</b><strong>${esc(v)}</strong><span>${esc(i)}</span><em>${esc(n)}, ${esc(y)}</em></a>`).join(''); }).catch(() => {}); };
      const had = keep.get('state'); if (had && [...sel.options].some(o => o.text === had)) { sel.value = had; show(had); }
      sel.addEventListener('change', () => { keep.set('state', sel.value || null); show(sel.value); }); }
    const b = $('.my-state'); if (b) { const n = b.dataset.state, paint = () => { const on = keep.get('state') === n; b.setAttribute('aria-pressed', on); b.textContent = on ? `${n} is your state. Its numbers are on the front page` : `Make ${n} my state`; }; paint(); b.addEventListener('click', () => { keep.set('state', keep.get('state') === n ? null : n); paint(); }); } }
  { const now = Date.now(), last = keep.get('last'), v = keep.get('visit') || {}; // a new visit starts after six quiet hours
    if (!last || now - last > 216e5) keep.set('visit', { from: last || 0, nums: keep.get('nums') || null }); keep.set('last', now);
    const box = $('#since'), V = keep.get('visit') || v;
    if (box) { const D = JSON.parse($('script', box).textContent), was = V.nums || {}, A = V.from ? D.a.filter(a => new Date(a[0] + '+05:30') > V.from) : [], N = V.from ? D.n.filter(n => was[n[0]] && was[n[0]] !== n[1]) : [];
      const name = { Prices: 'Inflation', Loans: 'The RBI’s rate', Jobs: 'Unemployment', 'The rupee': 'A dollar' };
      if (A.length || N.length) { const d = new Date(V.from), day = `${d.getDate()} ${['January','February','March','April','May','June','July','August','September','October','November','December'][d.getMonth()]}`;
        $('.band', box).innerHTML = `<h2 class="ruled">New since your last visit on ${day}</h2><div>${A.slice(0, 4).map(a => `<a class="li" href="${a[2]}">${esc(a[1])}</a>`).join('')}${N.map(n => `<a class="li num" href="${n[2]}">${name[n[0]] || n[0]} is now ${esc(n[1])}. It was ${esc(was[n[0]])}</a>`).join('')}</div>${A.length > 4 ? `<a class="go" href="/archive/">${A.length - 4} more articles</a>` : ''}`; box.hidden = false; }
      keep.set('nums', Object.fromEntries(D.n.map(n => [n[0], n[1]]))); } }

  /* ---------- long lists: show a first batch, then more on request ---------- */
  $$('[data-more]').forEach(box => {
    const step = +box.dataset.more || 25, rows = [...box.children].filter(x => !x.matches('.meta,script')); if (rows.length <= step + 5) return;
    let n = step; const host = box.closest('.tbl-wrap') || box, b = document.createElement('button'); b.type = 'button'; b.className = 'more-btn';
    const paint = () => { rows.forEach((r, i) => r.toggleAttribute('data-more-off', i >= n)); const left = rows.length - n; b.hidden = left <= 0; b.textContent = `Show ${Math.min(step, left)} more of ${rows.length}`; };
    b.addEventListener('click', () => { n += step; paint(); }); if (box.closest('.listing') && host === box) box.append(b); else host.after(b); paint();
  });

  /* ---------- charts ---------- */
  function drawChart(el, pts, opts = {}) {
    if (!pts || pts.length < 2) return;
    const W = el.clientWidth || 600, H = el.clientHeight || (opts.spark ? 56 : 260);
    const pad = opts.spark ? { l: 2, r: 2, t: 6, b: 6 } : { l: 48, r: 16, t: 14, b: 30 };
    const vs = pts.map(p => p.v); let lo = Math.min(...vs), hi = Math.max(...vs);
    const span = hi - lo || Math.abs(hi) * 0.05 || 1; lo -= span * 0.15; hi += span * 0.15;
    const x = i => pad.l + (W - pad.l - pad.r) * (i / (pts.length - 1));
    const y = v => pad.t + (H - pad.t - pad.b) * (1 - (v - lo) / (hi - lo));
    const path = pts.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.v).toFixed(1)}`).join('');
    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${esc(opts.label || 'Chart')}">`;
    if (!opts.spark) {
      for (let k = 0; k <= 4; k++) { const v = lo + (hi - lo) * k / 4, yy = y(v); svg += `<line class="grid" x1="${pad.l}" x2="${W - pad.r}" y1="${yy}" y2="${yy}"/><text x="${pad.l - 8}" y="${yy + 4}" text-anchor="end">${fmt(v, opts.decimals ?? 2)}</text>`; }
      pts.forEach((p, i) => { svg += `<text x="${x(i)}" y="${H - 8}" text-anchor="${i === 0 ? 'start' : i === pts.length - 1 ? 'end' : 'middle'}">${esc(p.t)}</text>`; });
      svg += `<path class="area" d="${path}L${x(pts.length - 1)},${H - pad.b}L${x(0)},${H - pad.b}Z"/>`;
    }
    svg += `<path class="line" d="${path}" style="${opts.spark ? 'stroke-width:1.6' : ''}"/>`;
    pts.forEach((p, i) => { if (!opts.spark || i === pts.length - 1) svg += `<circle class="dot" cx="${x(i)}" cy="${y(p.v)}" r="${opts.spark ? 2.5 : 3.5}"><title>${esc(p.t)}: ${fmt(p.v, opts.decimals ?? 2)}</title></circle>`; });
    el.innerHTML = svg + '</svg>';
  }
  $$('[data-chart]').forEach(el => { try { const d = JSON.parse(el.dataset.chart); drawChart(el, d.pts, d); } catch (e) {} });
  window.addEventListener('resize', () => $$('[data-chart]').forEach(el => { try { const d = JSON.parse(el.dataset.chart); drawChart(el, d.pts, d); } catch (e) {} }));

  /* ---------- archive filters + search ---------- */
  const arch = $('#archive');
  if (arch) {
    let IDX = [];
    const state = { topic: '', format: '', year: '', q: new URLSearchParams(location.search).get('q') || '' };
    const qInput = $('#q'); if (qInput) qInput.value = state.q;
    const out = $('#results'), count = $('#count');
    let shown = 25;
    const render = () => {
      const q = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const rows = IDX.filter(a => (!state.topic || a.topic === state.topic) && (!state.format || a.format === state.format) && (!state.year || a.date.startsWith(state.year)) && q.every(w => (a.title + ' ' + a.excerpt + ' ' + a.topicName + ' ' + (a.series || '')).toLowerCase().includes(w)));
      count.textContent = `${rows.length} ${rows.length === 1 ? 'article' : 'articles'}`;
      const pic = ([p, bg, n, full]) => `<span class="pic${p ? '' : ' num'}" style="--bg:${bg};--fg:${/^#(2556D6|0F7953)$/i.test(bg) ? '#fff' : '#15171A'}" aria-hidden="true">${p ? `<img src="/pic/${p.replace(/\.webp$/, '-s.webp')}" alt="" loading="lazy" decoding="async"${full ? ' class="full"' : ''}>` : n ? `<b>${esc(n)}</b>` : ($('.brand .mark') || {}).outerHTML || ''}</span>`;
      out.innerHTML = rows.slice(0, shown).map(a => `<a class="row-story" href="${a.url}">${pic(a.pic)}<div><p class="when"><b style="color:${a.color}">${esc(a.topicName)}</b> ${dateFmt(a.date)}${a.format === 'Analysis' ? '' : ', ' + a.format.toLowerCase()}</p><h3>${esc(a.title)}</h3><p>${esc(a.excerpt)}</p></div></a>`).join('') || '<p>No articles match. Try fewer words or clear a filter.</p>';
      if (rows.length > shown) { const b = document.createElement('button'); b.type = 'button'; b.className = 'more-btn'; b.textContent = `Show ${Math.min(25, rows.length - shown)} more of ${rows.length}`; b.addEventListener('click', () => { shown += 25; render(); }); out.append(b); }
    };
    fetch('/search.json').then(r => r.json()).then(d => { IDX = d; render(); });
    $$('[data-filter]').forEach(b => b.addEventListener('click', () => {
      const k = b.dataset.filter, v = b.dataset.value; state[k] = state[k] === v ? '' : v; shown = 25;
      $$(`[data-filter="${k}"]`).forEach(x => x.setAttribute('aria-pressed', x.dataset.value === state[k] && state[k] !== '' ? 'true' : 'false'));
      render();
    }));
    if (qInput) qInput.addEventListener('input', () => { state.q = qInput.value; shown = 25; history.replaceState(null, '', state.q ? '?q=' + encodeURIComponent(state.q) : location.pathname); render(); });
  }

  /* ---------- shock lab: oil & rupee ---------- */
  const lab = $('#shocklab');
  if (lab) {
    const F = ['brent0', 'inr0', 'brent1', 'inr1', 'barrels', 'pass', 'pump0', 'litres'];
    const get = id => parseFloat($('#' + id).value);
    const fromHash = () => { const p = new URLSearchParams(location.hash.slice(1)); F.forEach(k => { if (p.has(k)) $('#' + k).value = p.get(k); }); };
    const toHash = () => { const p = new URLSearchParams(); F.forEach(k => p.set(k, $('#' + k).value)); history.replaceState(null, '', '#' + p.toString()); return location.href; };
    const L_PER_BBL = 158.987;
    const calc = () => {
      F.forEach(k => { const o = $(`output[for=${k}]`); if (o) o.textContent = k === 'pass' ? $('#' + k).value + '%' : fmt(get(k), ['inr0', 'inr1'].includes(k) ? 2 : (k === 'barrels' || k === 'litres' || k === 'pump0') ? 0 : 1); });
      const b0 = get('brent0'), r0 = get('inr0'), b1 = get('brent1'), r1 = get('inr1'), bbl = get('barrels'), pass = get('pass') / 100, pump0 = get('pump0'), L = get('litres');
      const cost0 = bbl * b0 * r0, cost1 = bbl * b1 * r1, d = cost1 - cost0;
      const oilFx = bbl * (b1 - b0) * r0, fxFx = bbl * b0 * (r1 - r0), inter = d - oilFx - fxFx;
      const crore = v => (v / 1e7);
      $('#r-cost').textContent = '₹' + fmt(crore(cost1), 1) + ' cr';
      $('#r-cost-sub').textContent = `from ₹${fmt(crore(cost0), 1)} cr (${d >= 0 ? '+' : ''}${fmt(cost0 ? d / cost0 * 100 : 0, 1)}%)`;
      const perL0 = b0 * r0 / L_PER_BBL, perL1 = b1 * r1 / L_PER_BBL, dPerL = perL1 - perL0;
      $('#r-litre').textContent = (dPerL >= 0 ? '+₹' : '−₹') + fmt(Math.abs(dPerL), 2);
      $('#r-litre-sub').textContent = `crude cost per litre: ₹${fmt(perL0, 2)} → ₹${fmt(perL1, 2)}`;
      const pumpD = dPerL * pass, pump1 = pump0 + pumpD;
      $('#r-pump').textContent = '₹' + fmt(pump1, 2);
      $('#r-pump-sub').textContent = `${pumpD >= 0 ? '+' : '−'}₹${fmt(Math.abs(pumpD), 2)} a litre at ${fmt(pass * 100, 0)}% pass-through`;
      $('#r-house').textContent = (pumpD * L >= 0 ? '+₹' : '−₹') + fmt(Math.abs(pumpD * L), 0);
      $('#r-house-sub').textContent = `a month for a household using ${fmt(L, 0)} litres`;
      $('#r-absorb').textContent = (dPerL * (1 - pass) >= 0 ? '₹' : '−₹') + fmt(Math.abs(dPerL * (1 - pass)), 2);
      $('#r-absorb-sub').textContent = 'a litre absorbed by oil company margins or fuel taxes';
      const tot = Math.abs(oilFx) + Math.abs(fxFx) + Math.abs(inter) || 1;
      $('#bar').innerHTML = `<span style="width:${Math.abs(oilFx) / tot * 100}%;background:var(--ink)"></span><span style="width:${Math.abs(fxFx) / tot * 100}%;background:var(--accent)"></span><span style="width:${Math.abs(inter) / tot * 100}%;background:var(--rule-2)"></span>`;
      $('#r-split').innerHTML = `<span><i style="background:var(--ink)"></i>Oil price: ${oilFx >= 0 ? '+' : '−'}₹${fmt(Math.abs(crore(oilFx)), 1)} cr</span><span><i style="background:var(--accent)"></i>Rupee: ${fxFx >= 0 ? '+' : '−'}₹${fmt(Math.abs(crore(fxFx)), 1)} cr</span><span><i style="background:var(--rule-2)"></i>Both together: ${inter >= 0 ? '+' : '−'}₹${fmt(Math.abs(crore(inter)), 1)} cr</span>`;
    };
    fromHash();
    F.forEach(k => $('#' + k).addEventListener('input', calc));
    $('#share').addEventListener('click', () => { const u = toHash(); (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => { $('#share').textContent = 'Link copied'; setTimeout(() => $('#share').textContent = 'Copy link to this scenario', 1800); }).catch(() => prompt('Copy this link', u)); });
    $('#reset').addEventListener('click', () => { history.replaceState(null, '', location.pathname); location.reload(); });
    calc();
  }
  /* ---------- budget x-ray: year-end calculator ---------- */
  const ye = $('#yearend');
  if (ye && window.__BUDGET) {
    const B = window.__BUDGET, F = ['h2tax', 'h2nontax', 'h2exp', 'gdp'];
    const v = id => parseFloat($('#' + id).value);
    const p0 = new URLSearchParams(location.hash.slice(1)); F.forEach(k => { if (p0.has(k)) $('#' + k).value = p0.get(k); });
    const lk = x => (x / 1e5).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const run = () => {
      F.forEach(k => { const o = $(`output[for=${k}]`); if (o) o.textContent = (k === 'h2tax' || k === 'h2exp') ? (v(k) >= 0 ? '+' : '') + v(k).toFixed(1) + '%' : '₹' + v(k).toFixed(k === 'gdp' ? 1 : 2); });
      const tax = B.h1tax * (1 + B.restShare * (1 + v('h2tax') / 100)), exp = B.h1exp * (1 + B.restShare * (1 + v('h2exp') / 100)), other = B.h1other + v('h2nontax') * 1e5;
      const fd = exp - tax - other, gdp = v('gdp') * 1e5, slip = fd - B.beFD;
      $('#y-fd').textContent = '₹' + lk(fd) + ' lakh cr';
      $('#y-fd-sub').textContent = `Budget Estimate: ₹${lk(B.beFD)} lakh crore`;
      $('#y-gdp').textContent = (fd / gdp * 100).toFixed(2) + '%';
      $('#y-gdp-sub').textContent = `Budget target: 4.3% of GDP (on ₹${lk(B.beGDP)} lakh crore GDP)`;
      const tiny = Math.abs(slip) < 2500; $('#y-slip').textContent = tiny ? 'On target' : (slip >= 0 ? '+₹' : '−₹') + lk(Math.abs(slip)) + ' lakh cr';
      $('#y-slip-sub').textContent = tiny ? 'This scenario reproduces the Budget Estimate.' : `${slip >= 0 ? 'more' : 'less'} borrowing than budgeted, about ${(Math.abs(slip) / gdp * 100).toFixed(2)}% of GDP`;
      $('#y-slip').style.color = slip > 5000 ? 'var(--down)' : slip < -5000 ? 'var(--up)' : '';
    };
    F.forEach(k => $('#' + k).addEventListener('input', run));
    $('#share').addEventListener('click', () => { const q = new URLSearchParams(); F.forEach(k => q.set(k, $('#' + k).value)); history.replaceState(null, '', '#' + q); const u = location.href; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => { $('#share').textContent = 'Link copied'; setTimeout(() => $('#share').textContent = 'Copy link to this scenario', 1800); }).catch(() => prompt('Copy this link', u)); });
    $('#reset').addEventListener('click', () => { history.replaceState(null, '', location.pathname); location.reload(); });
    run();
  }
  /* ---------- india by state ---------- */
  const stRoot = $('#states');
  if (stRoot && window.__STATES) {
    const S = window.__STATES, IND = Object.fromEntries(S.indicators.map(i => [i.id, i]));
    const f = (i, v) => v == null ? '—' : i.fmt === 'inr' ? '₹' + Math.round(v).toLocaleString('en-IN') : v.toFixed(i.fmt === 'pct2' ? 2 : 1) + '%';
    const PAL = ['#EAF4F7', '#C6E1E8', '#9CCBD7', '#1C7A92', '#0B5265'];
    const bins = id => { const v = S.states.map(s => s[id]).filter(x => x != null).sort((a, b) => a - b); return [0.2, 0.4, 0.6, 0.8].map(q => v[Math.floor(q * (v.length - 1))]); };
    const colorOf = (id, v, b) => v == null ? '#D6D9DE' : PAL[b.filter(x => v > x).length];
    const sel = $('#st-ind');
    // links such as /states/#debt open the map on that measure
    const byHash = () => { const id = { income: 'pcIncome', growth: 'growth', inflation: 'cpi', debt: 'debt', interest: 'interest', 'self-reliance': 'ownRev' }[location.hash.slice(1)]; if (!id || !IND[id]) return false; sel.value = id; return true; };
    byHash(); addEventListener('hashchange', () => { if (byHash()) { sel.dispatchEvent(new Event('change')); stRoot.scrollIntoView(); } });
    const draw = () => {
      const id = sel.value, I = IND[id], b = bins(id);
      $('#st-def').textContent = I.def;
      const cols = Math.max(...S.states.map(s => s.col)) + 1, rows = Math.max(...S.states.map(s => s.row)) + 1;
      $('#st-map').style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
      $('#st-map').innerHTML = S.states.map(s => { const c = colorOf(id, s[id], b), dark = PAL.indexOf(c) >= 3; return `<a class="tile" href="/state/${s.name.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}/" style="grid-column:${s.col + 1};grid-row:${s.row + 1};background:${c};color:${dark ? '#fff' : 'var(--ink)'}" title="${s.name}: ${f(I, s[id])}" data-code="${s.code}"><b>${s.code}</b><span>${f(I, s[id]).replace('₹', '₹')}</span></a>`; }).join('');
      $('#st-legend').innerHTML = `<span class="meta">${I.higherIs === 'good' ? 'Higher is better' : 'Higher is worse'} ·</span>` + PAL.map((c, k) => `<span><i style="background:${c}"></i>${k === 0 ? '≤ ' + f(I, b[0]) : k === 4 ? '> ' + f(I, b[3]) : f(I, b[k - 1]) + '–' + f(I, b[k])}</span>`).join('') + '<span><i style="background:#D6D9DE"></i>No data</span>';
      const ranked = S.states.filter(s => s[id] != null).sort((a, z) => z[id] - a[id]);
      const max = Math.max(...ranked.map(s => Math.abs(s[id])));
      const all = S.allIndia[id];
      $('#st-rank').innerHTML = ranked.map(s => `<li data-code="${s.code}"><span class="n">${s.name}</span><span class="b"><i style="width:${Math.abs(s[id]) / max * 100}%"></i>${all != null ? `<em style="left:${all / max * 100}%"></em>` : ''}</span><span class="v">${f(I, s[id])}</span></li>`).join('') + (all != null ? `<li class="all"><span class="n">All India</span><span class="b"></span><span class="v">${f(I, all)}</span></li>` : '');
      history.replaceState(null, '', '#' + new URLSearchParams({ map: id, x: $('#st-x').value, y: $('#st-y').value }));
    };
    const scatter = () => {
      const X = IND[$('#st-x').value], Y = IND[$('#st-y').value];
      const pts = S.states.filter(s => s[X.id] != null && s[Y.id] != null).map(s => ({ x: s[X.id], y: s[Y.id], c: s.code, n: s.name }));
      const sm = innerWidth < 760, W = sm ? 360 : 900, H = sm ? 400 : 470, P = { l: sm ? 48 : 64, r: 24, t: 16, b: 46 }, K = sm ? 3 : 4;
      let x0 = Math.min(...pts.map(p => p.x)), x1 = Math.max(...pts.map(p => p.x)), y0 = Math.min(...pts.map(p => p.y)), y1 = Math.max(...pts.map(p => p.y));
      const dx = (x1 - x0) || 1, dy = (y1 - y0) || 1; x0 -= dx * .06; x1 += dx * .06; y0 -= dy * .08; y1 += dy * .08;
      const sx = v => P.l + (W - P.l - P.r) * (v - x0) / (x1 - x0), sy = v => P.t + (H - P.t - P.b) * (1 - (v - y0) / (y1 - y0));
      const n = pts.length, mx = pts.reduce((a, p) => a + p.x, 0) / n, my = pts.reduce((a, p) => a + p.y, 0) / n;
      const sxy = pts.reduce((a, p) => a + (p.x - mx) * (p.y - my), 0), sxx = pts.reduce((a, p) => a + (p.x - mx) ** 2, 0), syy = pts.reduce((a, p) => a + (p.y - my) ** 2, 0);
      const bb = sxy / sxx, aa = my - bb * mx, r = sxy / Math.sqrt(sxx * syy);
      const tick = (I, v) => I.fmt === 'inr' ? '₹' + Math.round(v / 1000) + 'k' : v.toFixed(1) + '%';
      let g = '';
      for (let k = 0; k <= K; k++) { const yv = y0 + (y1 - y0) * k / K, xv = x0 + (x1 - x0) * k / K; g += `<line x1="${P.l}" x2="${W - P.r}" y1="${sy(yv)}" y2="${sy(yv)}" stroke="#D6D9DE"/><text class="ax" x="${P.l - 8}" y="${sy(yv) + 4}" text-anchor="end">${tick(Y, yv)}</text><text class="ax" x="${sx(xv)}" y="${H - 26}" text-anchor="middle">${tick(X, xv)}</text>`; }
      g += `<text class="axt" x="${(P.l + W - P.r) / 2}" y="${H - 6}" text-anchor="middle">${X.label} (${X.year})</text><text class="axt" transform="rotate(-90 14 ${(P.t + H - P.b) / 2})" x="14" y="${(P.t + H - P.b) / 2}" text-anchor="middle">${Y.label.length > 28 ? Y.label.slice(0, 26) + '…' : Y.label}</text>`;
      g += `<line x1="${sx(x0)}" y1="${sy(aa + bb * x0)}" x2="${sx(x1)}" y2="${sy(aa + bb * x1)}" stroke="#BE2C78" stroke-dasharray="4 4" stroke-width="1.5"/>`;
      const placed = []; pts.forEach(p => { let ly = sy(p.y) + 4; const lx = sx(p.x) + 10; while (placed.some(([x, y]) => Math.abs(x - lx) < 22 && Math.abs(y - ly) < 11)) ly += 11; placed.push([lx, ly]); p.ly = ly; g += `<a href="/state/${p.n.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}/"><circle cx="${sx(p.x)}" cy="${sy(p.y)}" r="6.5" fill="var(--sec)" fill-opacity=".85"><title>${p.n}: ${f(X, p.x)}, ${f(Y, p.y)}</title></circle><text class="pt" x="${sx(p.x) + 10}" y="${p.ly}">${p.c}</text></a>`; });
      $('#st-scatter').innerHTML = `<svg class="svgchart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${Y.label} against ${X.label} across states">${g}</svg>`;
      { const t = $('#st-two')?.previousElementSibling; if (t) t.textContent = X.id === 'pcIncome' && Y.id === 'debt' ? (r < -.5 ? 'Richer states carry less debt' : r < -.15 ? 'Richer states carry slightly less debt' : 'Richer states do not carry less debt') : X.id === Y.id ? 'Pick two different measures' : Math.abs(r) < .15 ? 'Almost no link between these two' : `States with higher ${X.label.toLowerCase()} tend to have ${r > 0 ? 'higher' : 'lower'} ${Y.label.toLowerCase()}`; }
      $('#st-r').textContent = X.id === Y.id ? '' : `Correlation across ${n} states: ${r.toFixed(2)}`;
      draw();
    };
    const h = new URLSearchParams(location.hash.slice(1));
    [['map', sel], ['x', $('#st-x')], ['y', $('#st-y')]].forEach(([k, el]) => { if (h.get(k) && IND[h.get(k)]) el.value = h.get(k); });
    sel.addEventListener('change', draw); $('#st-x').addEventListener('change', scatter); $('#st-y').addEventListener('change', scatter);
    // sortable table
    let sortK = 'name', dir = 1;
    $$('#st-table thead th').forEach(th => { th.tabIndex = 0; th.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); th.click(); } }); });
    $$('#st-table thead th').forEach(th => th.addEventListener('click', () => {
      const k = th.dataset.k; dir = sortK === k ? -dir : (k === 'name' ? 1 : -1); sortK = k;
      const tb = $('#st-table tbody'), rows = $$('tr[data-code]', tb), idx = [...th.parentNode.children].indexOf(th);
      rows.sort((a, b) => { if (k === 'name') return dir * a.children[0].textContent.localeCompare(b.children[0].textContent); const va = parseFloat(a.children[idx].dataset.v), vb = parseFloat(b.children[idx].dataset.v); return (isNaN(va) ? 1 : isNaN(vb) ? -1 : dir * (va - vb)); });
      const last = tb.querySelector('tr.lead'); rows.forEach(r => tb.insertBefore(r, last));
      $$('#st-table thead th').forEach(x => x.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending');
    }));
    scatter(); let was = innerWidth < 760; addEventListener('resize', () => { if ((innerWidth < 760) !== was) { was = !was; scatter(); } });
  }
  /* ---------- exposure: supplier disruption ---------- */
  const ex = $('#disrupt');
  if (ex && window.__EXPO) {
    const ids = ['ex-sup', 'ex-lost', 'ex-prem', 'ex-vol'];
    const run = () => {
      const share = parseFloat($('#ex-sup').value) / 100, lost = parseFloat($('#ex-lost').value) / 100, prem = parseFloat($('#ex-prem').value), vol = parseFloat($('#ex-vol').value);
      $('output[for=ex-lost]').textContent = Math.round(lost * 100) + '%'; $('output[for=ex-prem]').textContent = '$' + prem.toFixed(1); $('output[for=ex-vol]').textContent = vol.toFixed(2);
      const bpd = vol * 1e6 * share * lost, usd = bpd * prem * 365;
      $('#ex-b').textContent = (bpd / 1e6).toFixed(2) + ' mn';
      $('#ex-usd').textContent = '$' + (usd / 1e9).toFixed(2) + ' bn';
      $('#ex-usd-sub').textContent = 'a year';
      $('#ex-inr').textContent = '₹' + Math.round(usd * window.__EXPO.inr / 1e7).toLocaleString('en-IN') + ' cr';
    };
    ids.forEach(i => $('#' + i).addEventListener('input', run)); $('#ex-sup').addEventListener('change', run); run();
  }
  /* ---------- EMI shock ---------- */
  const emi = $('#emi');
  if (emi) {
    const F = ['e-p', 'e-n', 'e-r', 'e-d']; let mode = 'emi';
    const g = id => parseFloat($('#' + id).value);
    const p0 = new URLSearchParams(location.hash.slice(1)); F.forEach(k => { if (p0.has(k)) $('#' + k).value = p0.get(k); }); if (p0.get('m')) mode = p0.get('m');
    const E = (P, ra, n) => { const r = ra / 1200; return r === 0 ? P / n : P * r * (1 + r) ** n / ((1 + r) ** n - 1); };
    const N = (P, ra, e) => { const r = ra / 1200; if (P * r >= e) return Infinity; return -Math.log(1 - P * r / e) / Math.log(1 + r); };
    const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
    const yrs = m => m === Infinity ? 'never repaid' : `${Math.floor(m / 12)} yr ${Math.round(m % 12)} mo`;
    const run = () => {
      $('output[for=e-p]').textContent = '₹' + g('e-p') + ' lakh'; $('output[for=e-n]').textContent = g('e-n') + ' yr'; $('output[for=e-r]').textContent = g('e-r').toFixed(2) + '%'; $('output[for=e-d]').textContent = (g('e-d') > 0 ? '+' : '') + g('e-d') + ' bp';
      $$('#e-mode button').forEach(b => b.setAttribute('aria-pressed', b.dataset.r === mode));
      const P = g('e-p') * 1e5, n = g('e-n') * 12, r0 = g('e-r'), r1 = r0 + g('e-d') / 100, e0 = E(P, r0, n), e1 = E(P, r1, n), tot0 = e0 * n - P;
      if (mode === 'emi') {
        $('#e-emi').textContent = rs(e1); $('#e-emi-sub').textContent = `from ${rs(e0)} at ${r0.toFixed(2)}%`;
        $('#e-k2').textContent = 'Change per month'; $('#e-d2').textContent = (e1 >= e0 ? '+' : '−') + rs(Math.abs(e1 - e0)).replace('₹', '₹'); $('#e-d2-sub').textContent = `${(e1 / e0 * 100 - 100).toFixed(1)}% · ${rs(Math.abs(e1 - e0) * 12)} a year`;
        const d = (e1 * n - P) - tot0; $('#e-int').textContent = (d >= 0 ? '+' : '−') + rs(Math.abs(d)); $('#e-int-sub').textContent = `total interest ${rs(e1 * n - P)} instead of ${rs(tot0)}`;
      } else {
        const n1 = N(P, r1, e0);
        $('#e-emi').textContent = rs(e0); $('#e-emi-sub').textContent = 'unchanged';
        $('#e-k2').textContent = 'New time left to pay'; $('#e-d2').textContent = yrs(n1); $('#e-d2-sub').textContent = n1 === Infinity ? 'the EMI no longer covers the interest' : `${n1 >= n ? '+' : '−'}${Math.round(Math.abs(n1 - n))} months versus ${yrs(n)}`;
        const d = n1 === Infinity ? Infinity : (e0 * n1 - P) - tot0; $('#e-int').textContent = d === Infinity ? '—' : (d >= 0 ? '+' : '−') + rs(Math.abs(d)); $('#e-int-sub').textContent = d === Infinity ? '' : `total interest ${rs(e0 * n1 - P)} instead of ${rs(tot0)}`;
      }
      const rows = [-100, -50, -25, 25, 50, 75, 100, 150].map(bp => { const r = r0 + bp / 100, e = E(P, r, n), m = N(P, r, e0); return `<tr><th scope="row">${bp > 0 ? '+' : ''}${bp} bp → ${r.toFixed(2)}%</th><td>${rs(e)}</td><td class="${e > e0 ? 'neg' : ''}">${e >= e0 ? '+' : '−'}${rs(Math.abs(e - e0))}</td><td>${yrs(m)}</td></tr>`; }).join('');
      $('#e-tbl').innerHTML = `<thead><tr><th>Rate change</th><th>New EMI</th><th>Change a month</th><th>Tenure if EMI held</th></tr></thead><tbody>${rows}</tbody>`;
    };
    F.forEach(k => $('#' + k).addEventListener('input', run));
    $$('#e-mode button').forEach(b => b.addEventListener('click', () => { mode = b.dataset.r; run(); }));
    $('#share').addEventListener('click', () => { const q = new URLSearchParams(); F.forEach(k => q.set(k, $('#' + k).value)); q.set('m', mode); history.replaceState(null, '', '#' + q); const u = location.href; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => { $('#share').textContent = 'Link copied'; setTimeout(() => $('#share').textContent = 'Copy link to this scenario', 1600); }).catch(() => prompt('Copy this link', u)); });
    run();
  }
})();

/* Tables wider than the screen: keyboard scrolling, a fixed first column and a note that there is more to the right */
(function () {
  const set = () => document.querySelectorAll('.tbl-wrap,.ip-tw,.ca-scroll,.ci-scroll').forEach(b => { const wide = b.scrollWidth > b.clientWidth + 6; b.classList.toggle('is-wide', wide); if (wide) { b.tabIndex = 0; b.setAttribute('role', 'region'); if (!b.hasAttribute('aria-label')) b.setAttribute('aria-label', 'Table, scrolls sideways'); } else if (b.tabIndex === 0) b.removeAttribute('tabindex');
    let n = b.previousElementSibling; if (wide && !(n && n.classList.contains('more-r'))) { n = document.createElement('p'); n.className = 'more-r'; n.textContent = b.classList.contains('mpc-sw') ? 'Newest meetings are on the right. Swipe back for older ones' : 'Swipe the table for more columns'; if (b.classList.contains('mpc-sw')) b.scrollLeft = 1e5; b.before(n); b.addEventListener('scroll', () => n.classList.add('seen'), { once: true, passive: true }); } else if (!wide && n && n.classList.contains('more-r')) n.remove(); });
  addEventListener('load', () => (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => setTimeout(set, 60))); let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(set, 150); });
})();
