(function () {
  var box = document.querySelector('[data-wire]'), grid = document.querySelector('[data-wire-min]'), own = document.querySelector('[data-wire-from]'); if (!box && !grid && !own) return;
  var URL_ = 'https://raw.githubusercontent.com/arinjaidas/kakistocrat/wire/wire.json';
  var M = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var day = function (d) { return +d.slice(8) + ' ' + M[+d.slice(5, 7) - 1]; };
  var plain = function (m) { return m.replace(/^Ministry of Chemicals and Fertilizers - /, '').replace(/^(Ministry|Department) of /, '').replace(' (CCEA)', '').replace('Micro,Small', 'Micro, Small'); };
  var title = function (t) { return t.length > 40 && t === t.toUpperCase() ? t.charAt(0) + t.slice(1).toLowerCase() : t; };
  fetch(URL_).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (D) {
    var G = D.items.filter(function (i) { return i[4] === 'g'; }), C = D.items.filter(function (i) { return i[4] === 'c'; });
    var n = {}; G.forEach(function (i) { n[i[1]] = (n[i[1]] || 0) + 1; }); var names = Object.keys(n).sort(function (a, b) { return plain(a).localeCompare(plain(b)); });
    if (own) { // a ministry's own page: its newest releases
      var from = JSON.parse(own.getAttribute('data-wire-from')), mine = G.filter(function (i) { return from.indexOf(i[1]) >= 0; }), all = '<p class="meta"><a href="/desk/releases/?from=' + encodeURIComponent(from[0]) + '">';
      own.innerHTML = mine.length ? '<ul>' + mine.slice(0, 10).map(function (i) { return '<li><a href="' + esc(i[3]) + '" rel="noopener">' + esc(title(i[2])) + '</a><span>' + day(i[0]) + '</span></li>'; }).join('') + '</ul>' + all + (mine.length > 10 ? 'All ' + mine.length + ' from the past two weeks' : 'Search every release') + '</a></p>' : '<p>Nothing in the past two weeks.</p>';
    }
    var open = grid ? JSON.parse(grid.getAttribute('data-open') || '{}') : {}; // ministries with a page of their own
    if (grid) grid.innerHTML = names.map(function (m) { return '<a href="' + (open[m] || '/desk/releases/?from=' + encodeURIComponent(m)) + '"><span>' + esc(plain(m)) + '</span><b>' + n[m] + '</b></a>'; }).join('');
    if (!box) return;
    var sel = document.getElementById('wr-m'), q = document.getElementById('wr-q'), out = document.getElementById('wr-out'), st = document.getElementById('wr-n'), more = document.getElementById('wr-more'), show = 80, P = new URLSearchParams(location.search);
    sel.innerHTML = '<option value="">Everyone</option><option value="*g">All of government (' + G.length + ')</option><option value="*c">Company filings (' + C.length + ')</option>' + names.map(function (m) { return '<option value="' + esc(m) + '">' + esc(plain(m)) + ' (' + n[m] + ')</option>'; }).join('');
    if (P.get('from')) { if (!n[P.get('from')] && !/^\*[gc]$/.test(P.get('from'))) sel.add(new Option(plain(P.get('from')) + ' (0)', P.get('from'))); sel.value = P.get('from'); } if (P.get('q')) q.value = P.get('q');
    function draw() {
      var m = sel.value, w = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      var L = D.items.filter(function (i) { return (!m || (m === '*g' ? i[4] === 'g' : m === '*c' ? i[4] === 'c' : i[1] === m)) && w.every(function (x) { return (i[1] + ' ' + i[2]).toLowerCase().indexOf(x) >= 0; }); });
      var at = '', h = ''; L.slice(0, show).forEach(function (i) { if (i[0] !== at) { h += (at ? '</ul>' : '') + '<h2>' + day(i[0]) + '</h2><ul>'; at = i[0]; } h += '<li><a href="' + esc(i[3]) + '" rel="noopener">' + esc(title(i[2])) + '</a><span>' + esc(plain(i[1])) + '</span></li>'; });
      out.innerHTML = h ? h + '</ul>' : '<p>Nothing matches. Try another word, or choose Everyone.</p>';
      st.textContent = L.length + (L.length === 1 ? ' item' : ' items') + ' in the past two weeks. Last read ' + day(D.at.slice(0, 10)) + ', ' + D.at.slice(11, 16) + '.';
      more.hidden = L.length <= show;
      history.replaceState(null, '', location.pathname + (m || w.length ? '?' + (m ? 'from=' + encodeURIComponent(m) : '') + (w.length ? (m ? '&' : '') + 'q=' + encodeURIComponent(q.value.trim()) : '') : ''));
    }
    sel.onchange = q.oninput = function () { show = 80; draw(); }; more.onclick = function () { show += 120; draw(); }; draw();
  }).catch(function () { var t = '<p>The list could not be loaded just now. The government’s own page is <a href="https://www.pib.gov.in/allRel.aspx?reg=3&amp;lang=1">here</a>.</p>'; if (box) document.getElementById('wr-out').innerHTML = t; if (grid) grid.innerHTML = t; if (own) own.innerHTML = t; });
})();
