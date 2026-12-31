// Tells Bing and the other IndexNow search engines (not Google) which pages are new or changed.
// node scripts/indexnow.mjs          articles changed in the last two days, and the pages that change daily
// node scripts/indexnow.mjs all      every page in the site map; use once, or after a big change
const HOST = 'kakistocrat.pages.dev', KEY = 'b530abd295afffb22074c5c0cd4d89a1'; // public by design: the same key sits at https://HOST/KEY.txt
const xml = await (await fetch(`https://${HOST}/sitemap.xml`)).text(), all = process.argv[2] === 'all', since = Date.now() - 2 * 864e5;
const DAILY = ['/', '/desk/', '/desk/decisions/', '/history/', '/history/repo-rate/', '/history/inflation/', '/history/gst/', '/history/rupee-dollar/', '/archive/'].map(u => `https://${HOST}${u}`);
const rows = [...xml.matchAll(/<loc>([^<]+)<\/loc>(?:<lastmod>([^<]+)<\/lastmod>)?/g)];
const urlList = [...new Set(all ? rows.map(r => r[1]) : [...DAILY, ...rows.filter(r => r[2] && Date.parse(r[2]) > since).map(r => r[1])])];
const res = await fetch('https://api.indexnow.org/indexnow', { method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8' }, body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }) });
console.log(`IndexNow: ${urlList.length} pages sent, answer ${res.status}`);
if (![200, 202].includes(res.status)) { console.error(await res.text()); process.exit(1); }
