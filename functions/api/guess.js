// Beat the RBI: takes one guess per device per round, and says what everyone else guessed.
// Stored in D1 (binding PLAY): the round, a random device code, the name typed, the guess and the time. No email, no IP address.
import C from '../../data/contest.json';
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const current = () => C.rounds.at(-1);
async function crowd(env, id) {
  const { results } = await env.PLAY.prepare('SELECT ROUND(guess, 1) AS g, COUNT(*) AS n FROM guesses WHERE round = ? GROUP BY 1 ORDER BY 1').bind(id).all();
  const a = await env.PLAY.prepare('SELECT COUNT(*) AS n, AVG(guess) AS m FROM guesses WHERE round = ?').bind(id).first();
  return { players: a.n, average: a.n ? +a.m.toFixed(2) : null, spread: a.n >= 5 ? results.map(r => [r.g, r.n]) : [] };
}
export async function onRequestGet({ env }) { const r = current(); return json({ round: r.id, open: Date.now() < Date.parse(r.closes), ...(await crowd(env, r.id)) }); }
export async function onRequestPost({ env, request }) {
  const o = request.headers.get('origin'); if (o && new URL(o).host !== new URL(request.url).host) return json({ error: 'Please enter on the contest page.' }, 403);
  let b; try { const t = await request.text(); if (t.length > 1000) throw 0; b = JSON.parse(t); } catch { return json({ error: 'That did not arrive properly. Please try again.' }, 400); }
  const r = current(), name = String(b.name ?? '').normalize('NFC').replace(/\s+/g, ' ').trim(), g = Math.round(Number(b.guess) * 100) / 100, token = String(b.token ?? '');
  if (b.website) return json({ ok: true, ...(await crowd(env, r.id)) }); // a field people cannot see; only bots fill it
  if (b.round !== r.id || Date.now() >= Date.parse(r.closes)) return json({ error: 'This round has closed.' }, 409);
  if (!/^[\p{L}\p{M}][\p{L}\p{M}\p{N} .'’-]{1,39}$/u.test(name)) return json({ error: 'Please enter a name of 2 to 40 letters.' }, 422);
  if (b.guess === '' || b.guess == null || !Number.isFinite(g) || g < -5 || g > 20) return json({ error: 'Please enter a guess between -5 and 20.' }, 422);
  if (!/^[a-f0-9]{32}$/.test(token)) return json({ error: 'Please reload the page and try again.' }, 422);
  const now = new Date(), busy = await env.PLAY.prepare('SELECT COUNT(*) AS n FROM guesses WHERE at > ?').bind(new Date(now - 60000).toISOString()).first();
  if (busy.n > 120) return json({ error: 'Too many people at once. Please try again in a minute.' }, 429);
  await env.PLAY.prepare('INSERT INTO guesses (round, token, name, guess, at) VALUES (?, ?, ?, ?, ?) ON CONFLICT(round, token) DO UPDATE SET name = excluded.name, guess = excluded.guess, at = excluded.at').bind(r.id, token, name, g, now.toISOString()).run();
  return json({ ok: true, guess: g, ...(await crowd(env, r.id)) });
}
