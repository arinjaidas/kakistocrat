// Checks data/watch before it ships: node scripts/check_watch.mjs [dist]. Exits 1 on any problem.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
const OUT = process.argv[2] || 'dist', BY = ['centre', 'parliament', 'regulator', 'court', 'company', 'state', 'world'], STAGE = ['Reported', 'Proposed', 'Announced', 'Approved', 'Passed', 'Ordered', 'Signed', 'In force', 'Started', 'Paid in part', 'Delivered', 'Ruled', 'Stopped', 'Ended'];
const TL = new Set(JSON.parse(readFileSync('data/year-review.json', 'utf8')).events.map(e => e.id)); let big = 0;
const F = JSON.parse(readFileSync('data/ministries.json', 'utf8')), MIN = new Set(F.ministries.map(m => m.slug));
const bad = [], ids = new Set(), src = new Map(), now = new Date(Date.now() + 198e5).toISOString().slice(0, 10); let n = 0; const mix = {};
for (const f of readdirSync('data/watch').filter(f => /\.json$/.test(f))) for (const e of JSON.parse(readFileSync('data/watch/' + f, 'utf8')).entries) {
  n++; mix[e.by] = (mix[e.by] || 0) + 1; const no = m => bad.push(`${e.id}: ${m}`);
  for (const k of ['id', 'date', 'by', 'body', 'what', 'who', 'stage', 'source', 'sourceName', 'tags']) if (!e[k] || (Array.isArray(e[k]) && !e[k].length)) no('missing ' + k);
  if (ids.has(e.id)) no('same id twice'); ids.add(e.id);
  if (src.has(e.source) && e.by !== 'state') no('same source as ' + src.get(e.source)); src.set(e.source, e.id);
  if (!/^\d{4}-\d\d-\d\d$/.test(e.date) || e.date > now || e.date.slice(0, 7) + '.json' !== f) no('date is wrong or in the wrong file');
  if (!BY.includes(e.by)) no('unknown "by"'); if (!STAGE.includes(e.stage)) no('unknown stage: ' + e.stage);
  if (!/^https:\/\//.test(e.source)) no('source must be an https link');
  if (e.what?.length > 105) no(`"what" is ${e.what.length} characters, most is 105`); if (e.who?.length > 190) no(`"who" is ${e.who.length} characters, most is 190`);
  if (/\b([Ww]e|[Oo]ur|us)\b/.test(e.what + ' ' + e.who) || /—/.test(e.what + e.who)) no('plain wording: no we, our, us, or long dashes');
  if (e.crore && !/crore/.test(e.what + e.who)) no('money given but not in the words');
  for (const m of [].concat(e.ministry || [])) if (!Array.isArray(e.ministry) || !MIN.has(m)) no('"ministry" must be a list of slugs from data/ministries.json: ' + m);
  if (e.big) big++; for (const r of e.replaces || []) if (!TL.has(r)) no('replaces an unknown timeline entry ' + r);
  for (const t of e.tags || []) if (!existsSync(`${OUT}${t}index.html`)) no('no such page ' + t);
}
for (const m of F.ministries) for (const i of m.ids || []) if (!ids.has(i) && !TL.has(i.replace('timeline-', ''))) bad.push(`data/ministries.json, ${m.slug}: no such decision ${i}`);
if (big > n / 3) bad.push(`${big} of ${n} are marked big; keep it for what truly matters`);
if (bad.length) { console.error('Decisions record:\n  ' + bad.join('\n  ')); process.exit(1); }
console.log(`Decisions record OK: ${n} entries`, JSON.stringify(mix));
