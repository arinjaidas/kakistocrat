// One picture per article, used on every page and in every shape. The record is data/pictures.json.
// An article without a picture gets a block of flat colour with its main figure, so no space is ever empty.
import { readFileSync, existsSync } from 'node:fs';
const REC = JSON.parse(readFileSync('data/pictures.json', 'utf8'));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const INK = '#15171A', WHITE = '#FFFFFF';
export const PAPERS = [['#79C6F0', INK], ['#FF9DB4', INK], ['#2556D6', WHITE], ['#0F7953', WHITE], ['#FF8A3D', INK], ['#F6B801', INK]];
export const inkOn = bg => { const c = [1, 3, 5].map(i => parseInt(bg.slice(i, i + 2), 16) / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2] > .3 ? INK : WHITE; };
// the figure a reader would remember: one with a currency sign or a unit, from the headline first, then the summary
const FIG = /(?:₹|US\$|\$|€|£)\s?\d[\d,]*(?:\.\d+)?(?:\s(?:lakh crore|crore|lakh|billion|million|trillion|bn))?|\d[\d,]*(?:\.\d+)?(?:%|\sper cent)/;
export const keyFigure = a => { const m = FIG.exec(a.title) || FIG.exec(a.excerpt || ''); return m ? m[0].replace(/^US\$\s?/, '$').replace(' per cent', '%').replace(/\s/g, ' ') : ''; };
// articles without a picture of their own share one by subject
const RULES = (REC.rules || []).map(([k, r]) => [k, new RegExp(r, 'i')]);
const subjectOf = a => REC.pick?.[a.id] || [a.title, (a.series || []).map(s => s.name).join(' '), a.excerpt || ''].reduce((hit, t) => hit || (RULES.find(([, r]) => r.test(t)) || [])[0], '') || { 'money-and-markets': 'bank', 'world': 'trade', 'industry': 'factory', 'states': 'city', 'daily-life': 'farm', 'government': 'budget' }[a.topic] || 'growth';
const ASSIGNED = new Map();
// called once at the start of a build, oldest first, so that a new article never changes the colours of the older ones; neighbours get different colours
export function assignPictures(articles) { let last = []; for (const a of [...articles].sort((x, y) => x.date.localeCompare(y.date) || x.id - y.id)) { let r = REC.posts[a.id];
  if (!r) { const s = REC.subjects[subjectOf(a)]; r = s ? { ...s, bg: s.bg.find(c => !last.includes(c)) || s.bg[0] } : {}; }
  ASSIGNED.set(a.id, r); last = [r.bg, last[0]]; } return ASSIGNED; }
export const recordOf = a => ASSIGNED.get(a.id) || REC.posts[a.id] || {};
export const shareImage = a => { const r = recordOf(a), f = r.pic && `${r.pic.replace(/\.webp$/, '')}-${r.bg.slice(1).toLowerCase()}.jpg`; return f && existsSync(`static/pic/share/${f}`) ? `/pic/share/${f}` : ''; };
export const paperOf = a => { const r = recordOf(a), bg = r.bg || PAPERS[a.id % 6][0]; return { bg, fg: inkOn(bg) }; };
const MARK = '<svg class="mark" viewBox="200 170 620 660" aria-hidden="true"><rect x="226" y="222" width="140" height="556" rx="18" fill="currentColor"/><path d="M432 412 690 262 576 500 690 738 432 588Z" fill="currentColor" stroke="currentColor" stroke-width="40" stroke-linejoin="round"/><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></svg>';
export const hasPic = a => { const r = recordOf(a); return !!(r.pic && existsSync(`static/pic/${r.pic}`)); };
// eager: for the one picture at the top of a page. alt is empty in lists, where the headline beside it already says what the story is.
export function cover(a, { eager = false, describe = false, sizes = '(max-width:640px) 100vw, 400px' } = {}) {
  const r = recordOf(a), { bg, fg } = paperOf(a), st = `--bg:${bg};--fg:${fg}`;
  if (hasPic(a)) { const small = r.pic.replace(/\.(\w+)$/, '-s.$1'), set = existsSync(`static/pic/${small}`) ? ` srcset="/pic/${small} 600w, /pic/${r.pic} 1400w" sizes="${sizes}"` : '';
    return `<span class="pic" style="${st}"><img src="/pic/${r.pic}"${set}${r.full ? ' class="full"' : ''} alt="${describe ? esc(r.alt) : ''}"${eager ? ' fetchpriority="high"' : ' loading="lazy"'} decoding="async"></span>`; }
  const f = r.num || keyFigure(a);
  return `<span class="pic num" style="${st}" aria-hidden="true">${f ? `<b>${esc(f)}</b>` : MARK}</span>`;
}

// the same thing for lists drawn in the browser (the archive): [picture, colour, figure, fills the frame]
export const coverData = a => { const r = recordOf(a), { bg } = paperOf(a); return hasPic(a) ? [r.pic, bg, '', r.full ? 1 : 0] : ['', bg, r.num || keyFigure(a), 0]; };
