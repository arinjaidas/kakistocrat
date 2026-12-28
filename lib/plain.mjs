// Plain sentences that say whether a number is high or low. Written from the data at every build, never typed by hand.
// Rules: compare with a limit, a target, a year ago or the usual range. No verdict where economists differ.
import { readings, actuals } from './indicators.mjs';
const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const mon = at => ML[+at.slice(5, 7) - 1], p1 = v => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(1).replace(/\.0$/, '')}%`, p2 = v => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(2)}%`;
const TIMES = ['', 'once', 'twice', 'three times', 'four times', 'five times', 'six times', 'seven times', 'eight times'];
export function plain({ SD, byId, repo }) {
  const R = id => { if (!SD[id] || !byId[id]) throw 0; const r = readings(byId[id], SD[id]); if (!r) throw 0; return r; };
  const S = {
    prices() { const v = R('india-cpi').last, y = R('india-cpi').yAgo; return { label: 'Prices', big: p2(v), what: `Inflation, ${mon(R('india-cpi').at)}`, url: '/economy/prices/',
      say: `${v > 6 ? 'Above the RBI’s upper limit of 6%.' : v < 2 ? 'Below the RBI’s lower limit of 2%.' : v > 4.05 ? 'Above the RBI’s 4% target, but inside its 6% limit.' : v < 3.95 ? 'Below the RBI’s 4% target.' : 'At the RBI’s 4% target.'}${y == null ? '' : ` A year ago it was ${p2(y)}.`}` }; },
    loans() { const C = [[repo.start.date, repo.start.rate], ...repo.changes].filter((x, i, a) => !i || x[1] !== a[i - 1][1]), [at, v] = C.at(-1), up = v > C.at(-2)[1]; let n = 1; while (C.length - n - 1 > 0 && (C[C.length - n - 1][1] > C[C.length - n - 2][1]) === up) n++;
      const from = C[C.length - n][0], months = Math.round((Date.now() - Date.parse(at)) / 2.63e9), since = `${mon(from)}${from.slice(0, 4) === String(new Date().getFullYear()) ? '' : ' ' + from.slice(0, 4)}`;
      return { label: 'Loans', big: p2(v), what: `RBI repo rate, since ${+at.slice(8)} ${mon(at)}`, url: '/economy/rates/', say: months > 5 ? `Unchanged since ${mon(at)} ${at.slice(0, 4)}.` : `${up ? 'Raised' : 'Cut'} ${TIMES[n] || n + ' times'}${n > 1 ? ` since ${since}` : ` in ${since}`}, so borrowing is getting ${up ? 'dearer' : 'cheaper'}.` }; },
    jobs() { const r = R('jobs-ur'), u = R('jobs-ur-urban').last, d = r.last - r.prev, A = actuals(byId['jobs-ur'], SD['jobs-ur']); return { label: 'Jobs', big: p1(r.last), what: `Unemployment, ${mon(r.at)}`, url: '/economy/jobs/',
      say: `${Math.abs(d) < .05 ? `The same as in ${mon(A.d.at(-2))}.` : `${d < 0 ? 'Down' : 'Up'} from ${p1(r.prev)} in ${mon(A.d.at(-2))}.`} In towns and cities it is ${p1(u)}.` }; },
    rupee() { const r = R('fx-usdinr'), y = r.yAgo, d = y == null ? 0 : r.last - y, near = Math.abs(d) < .5; return { label: 'The rupee', big: `₹${r.last.toFixed(2)}`, what: `Per US dollar, ${+r.at.slice(8)} ${mon(r.at)}`, url: '/external/',
      say: y == null ? 'What one US dollar costs.' : near ? 'A dollar costs about the same as a year ago.' : `A dollar costs ₹${Math.abs(d).toFixed(2)} ${d > 0 ? 'more' : 'less'} than a year ago, which makes imports ${d > 0 ? 'dearer' : 'cheaper'}.` }; },
  };
  return k => { try { return S[k](); } catch (e) { return null; } };
}

// One short line under a main figure: is it high or low? Limits and targets first, then the figure's own last ten years.
export function level(id, r, freq) {
  const v = r.last, vsYear = () => { const d = r.yAgo == null ? null : v - r.yAgo; return d == null ? '' : Math.abs(d) < .15 ? 'About the same as a year ago' : `${d > 0 ? 'Higher' : 'Lower'} than a year ago (${r.yAgo.toFixed(Math.abs(r.yAgo) < 10 ? 1 : 0)}%)`; };
  if (id === 'india-cpi') return v > 6 ? 'Above the RBI’s 6% limit' : v < 2 ? 'Below the RBI’s 2% limit' : v > 4.05 ? 'Above the 4% target, inside the 6% limit' : 'At or below the RBI’s 4% target';
  if (id === 'fx-usdinr' && r.dYear != null) return `A dollar costs ${Math.abs(r.dYear).toFixed(1)}% ${r.dYear > 0 ? 'more' : 'less'} than a year ago`;
  if (/^(gdp-q|imf-ngdp-rpch-ind)$/.test(id)) return vsYear();
  if (!r.rate || r.n < 20) return r.dYear == null || r.rate ? vsYear().replace(/ \([^)]*\)/, '') : `${r.dYear >= 0 ? 'Up' : 'Down'} ${Math.abs(r.dYear).toFixed(Math.abs(r.dYear) < 10 ? 1 : 0)}% in a year`;
  const years = Math.min(10, Math.round((Date.parse(r.at.padEnd(10, '-01').slice(0, 10)) - Date.parse(r.winFrom.padEnd(10, '-01').slice(0, 10))) / 3.156e10));
  if (years < 2) return vsYear();
  const span = years >= 10 ? 'ten years' : `${['', '', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'][years]} years`, p = r.pct;
  return p >= 95 ? `Among the highest in ${span}` : p <= 5 ? `Among the lowest in ${span}` : p >= 70 ? `High for the last ${span}` : p <= 30 ? `Low for the last ${span}` : `Near its usual level for the last ${span}`;
}
