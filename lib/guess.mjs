// Guess the number: one real figure a day, six tries. Questions are in data/guess.json; the answers come from the site's own data at every build.
import { esc, inr } from './charts.mjs';
const num = (v, dp) => v >= 1000 ? inr(v, dp) : v.toFixed(dp);
export function guessItems(G, { series, states, imf, trade, inrLong }) {
  const seen = new Set();
  return G.items.map(q => {
    const f = q.from; let v;
    if (f.series) { const s = series[f.series], i = s ? s.d.findIndex(d => d.startsWith(f.date)) : -1; v = i < 0 ? null : s.v[i]; }
    else if (f.state) v = states.states.find(s => s.name === f.state)?.[f.field];
    else if (f.imf) v = imf?.data?.[f.imf]?.[f.country]?.[f.year];
    else if (f.trade) v = trade?.partners?.[f.trade]?.[f.way]?.[f.year] / 1e9;
    else if (f.rupee) { const p = (inrLong?.pts || []).filter(x => x[0].startsWith(f.rupee)); v = p.length > 200 ? p.reduce((a, x) => a + x[1], 0) / p.length : null; }
    if (v == null || !Number.isFinite(v) || v === 0 || seen.has(q.id) || q.hints.length !== 2 || !q.why.includes('{v}')) throw new Error(`guess ${q.id}: no answer in the data, or the entry is incomplete`);
    seen.add(q.id); v = +(v * (q.scale || 1)).toFixed(q.dp);
    const shown = `${q.pre || ''}${num(v, q.dp)}${q.unit === '%' ? '%' : q.unit && !(q.pre === '$' && q.unit === 'dollars') ? ' ' + (q.pre === '$' ? q.unit.replace(/ dollars$/, '') : q.unit) : ''}`;
    return { q: q.q, a: v, dp: q.dp, pre: q.pre || '', unit: q.pre === '$' ? q.unit.replace(/ ?dollars$/, '') : q.unit, h: q.hints, s: shown, w: q.why.replace(/₹\{v\}/, '₹' + shown).replace('{v}', shown), u: q.url, p: q.page };
  });
}
export function guessPage(items, G, { pageHead, subscribeBox, base }) {
  const url = `${base}/guess/`;
  return pageHead('Economy', 'Guess the number', 'One real figure about India or the world, every day. Six tries. Each time you’re told higher or lower, and how close you are.') + `<div class="wrap gn"><section class="gn-b" id="gn" aria-live="polite"><p class="gn-n" id="gn-n"></p><h2 id="gn-q">Loading today’s number…</h2><p class="gn-h" id="gn-h"></p>
<form id="gn-f" novalidate><label for="gn-i">Your guess</label><div class="gn-r"><span id="gn-pre"></span><input id="gn-i" type="text" inputmode="decimal" autocomplete="off" maxlength="14"><span id="gn-u"></span><button type="submit">Guess</button></div><p class="gn-e" id="gn-e" role="alert"></p></form>
<ol class="gn-l" id="gn-l" aria-label="Your guesses"></ol>
<div class="gn-d" id="gn-d" hidden><h3 id="gn-s"></h3><p id="gn-w"></p><p><a id="gn-u2"></a></p><p class="gn-t" id="gn-t"></p><div class="share"><span>Challenge someone</span><a id="gn-wa" target="_blank" rel="noopener">WhatsApp</a><button type="button" id="gn-c">Copy result</button></div></div></section>
<noscript><p>This game needs JavaScript.</p></noscript>
<section class="bt-b"><h2>How it works</h2><p>A guess within 3% of the real figure wins. Everyone gets the same number, and a new one comes at midnight, Indian time. Every figure comes from the data on this site, and the answer links to its page. Your results stay on your device.</p><p id="gn-y"></p></section>
${subscribeBox('Like numbers?', 'One email on Sunday: the week’s main point and three numbers that matter.')}
<section class="bt-b"><h2>More to play</h2><p><a href="/quiz/">This week’s quiz</a> has five questions on the news. In <a href="/beat-the-rbi/">Beat the RBI</a> you guess next month’s inflation before anyone knows it.</p></section></div>
<script type="application/json" id="gn-data">${Buffer.from(JSON.stringify(items), 'utf8').toString('base64')}</script>
<script>(()=>{const $=i=>document.getElementById(i),A=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob($('gn-data').textContent),c=>c.charCodeAt(0)))),D0=Date.parse('${G.start}T00:00:00+05:30'),N=Math.max(0,Math.floor((Date.now()-D0)/864e5)),Q=A[N%A.length],K='kak-guess';
let st={};try{st=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
const save=()=>{try{localStorage.setItem(K,JSON.stringify(st))}catch(e){}};if(st.day!==N){if(st.day!==N-1||!st.won)st.run=0;st.day=N;st.g=[];st.over=false;st.won=false;save()}
const f=v=>Q.pre+(Math.abs(v)>=1000?v.toLocaleString('en-IN',{maximumFractionDigits:Q.dp}):String(v))+(Q.unit==='%'?'%':Q.unit?' '+Q.unit:''),gap=v=>Math.abs(v-Q.a)/Math.abs(Q.a),lev=v=>{const d=gap(v);return d<=.03?0:d<=.1?1:d<=.35?2:3},WORD=['Got it','Very close','Getting warm','Far off'],BOX=['🟩','🟨','🟧','🟥'];
$('gn-n').textContent='Number '+(N+1)+', '+new Date(D0+N*864e5+198e5).toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});$('gn-q').textContent=Q.q;$('gn-pre').textContent=Q.pre;$('gn-u').textContent=Q.unit;
if(N>0){const y=A[(N-1)%A.length];$('gn-y').textContent='Yesterday: '+y.q+' '+y.w}
function draw(){const g=st.g;$('gn-l').replaceChildren(...g.map(v=>{const li=document.createElement('li'),l=lev(v),b=document.createElement('b'),s=document.createElement('span');li.className='l'+l;b.textContent=f(v);s.textContent=l?WORD[l]+'. Go '+(v<Q.a?'higher ↑':'lower ↓'):'Got it';li.append(b,s);return li}));
$('gn-h').textContent='Hint: '+Q.h[0]+(g.length>=3||st.over?' '+Q.h[1]:'');
$('gn-f').hidden=st.over;$('gn-d').hidden=!st.over;if(!st.over){$('gn-e').textContent=g.length?(6-g.length)+(6-g.length===1?' try':' tries')+' left':'';return}
$('gn-s').textContent=st.won?'You got it in '+g.length:'It was '+Q.s;$('gn-w').textContent=Q.w;$('gn-u2').href=Q.u;$('gn-u2').textContent='See it in full: '+Q.p;$('gn-t').textContent=(st.run>1?'You have got '+st.run+' in a row. ':'')+'The next number comes at midnight.';
const t='Guess the number '+(N+1)+', '+(st.won?g.length:'X')+'/6\\n'+g.map(v=>BOX[lev(v)]+(lev(v)?(v<Q.a?'⬆️':'⬇️'):'')).join(' ')+'\\n${url}';$('gn-wa').href='https://wa.me/?text='+encodeURIComponent(t);$('gn-c').onclick=e=>{const c=e.currentTarget;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{c.textContent='Copied'},()=>{prompt('Copy your result',t)});setTimeout(()=>{c.textContent='Copy result'},2500)}}
$('gn-f').addEventListener('submit',e=>{e.preventDefault();const r=$('gn-i').value.replace(/[,₹$%\\s]/g,''),v=Number(r);if(!r||!Number.isFinite(v)||v<0){$('gn-e').textContent='Please type a number, such as '+(Q.a>=100?'150':'12.5')+'.';return}if(st.over)return;if(st.g.includes(v)){$('gn-e').textContent='You have tried that one.';return}st.g.push(v);$('gn-i').value='';if(!lev(v)){st.over=st.won=true;st.run=(st.run||0)+1}else if(st.g.length>=6){st.over=true;st.run=0}save();draw();if(!st.over)$('gn-i').focus()});draw()})()</script>`;
}
