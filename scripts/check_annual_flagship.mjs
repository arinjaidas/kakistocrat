// Guard the 2025-26 annual flagship against stale status and conflicting canonical links.
import {readFileSync} from 'node:fs';
const j=x=>JSON.parse(readFileSync(x,'utf8'));
const q=j('data/blueprint-commissions.json'),s=j('data/year-outcome-scorecard.json'),review=j('data/year-review.json'),register=j('data/historical-research-register.json');
const target='https://thekakisto.wordpress.com/2026/11/14/india-economic-year-in-review-2025-2026-growth-jobs-inflation-capital-flows/';
const c=q.commissions.find(x=>x.id==='C18');
if(!c||c.status!=='published-anchor'||c.related_wp_ids.length!==1||c.related_wp_ids[0]!==1814)throw Error('Annual C18 commission not marked with canonical WordPress post');
if(c.publication_url!==target||c.published_on!=='2026-11-14')throw Error('C18 publication link or date drift');
if(s.flagship?.id!==1814||s.flagship.url!==target||s.flagship.date!==c.published_on)throw Error('Five-outcome ledger and C18 disagree');
if(s.status.includes('Not a causal ranking and not the completed'))throw Error('Source ledger still calls annual flagship unpublished');
if(s.dimensions.length!==5||review.events.length!==60)throw Error('Unexpected annual evidence baseline');
const s54url='https://thekakisto.wordpress.com/2026/11/21/india-new-zealand-fta-entry-into-force-rules-origin-quotas-2026/';
const s54=review.events.filter(e=>e.id==='S54');
if(s54.length!==1||s54[0].date!=='2026-10-20'||!s54[0].articles.some(a=>a.id===1835&&a.url===s54url))throw Error('S54 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='trade-deals')?.events.includes('S54'))throw Error('S54 missing from the trade-deals series');
const keys=register.entries.map(e=>e.key);
if(new Set(keys).size!==keys.length)throw Error('Historical research register contains duplicate keys');
if(register.version!==review.asOf)throw Error('Historical research register date and chronology asOf diverge');
for(const entry of register.entries.filter(e=>e.status==='published-verified')){
 const event=review.events.find(e=>e.id===entry.event_id);
 if(!event||!event.articles.some(a=>a.id===entry.post_id&&a.url===entry.post_url))throw Error('Published research register entry does not match chronology: '+entry.key);
}
const s54entry=register.entries.filter(e=>e.event_id==='S54'&&e.post_id===1835&&e.post_url===s54url&&e.actual_publication_date==='2026-11-21');
if(s54entry.length!==1)throw Error('S54 research register does not match the confirmed publication');
const s55url='https://thekakisto.wordpress.com/2026/11/23/india-semicon-2-0-portal-application-eligibility-matching-funds-2026/';
const s55=review.events.filter(e=>e.id==='S55');
if(s55.length!==1||s55[0].date!=='2026-11-06'||!s55[0].articles.some(a=>a.id===1837&&a.url===s55url))throw Error('S55 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='industry')?.events.includes('S55'))throw Error('S55 missing from the industry series');
const s55entry=register.entries.filter(e=>e.event_id==='S55'&&e.post_id===1837&&e.post_url===s55url&&e.actual_publication_date==='2026-11-23'&&e.word_count===1854);
if(s55entry.length!==1)throw Error('S55 research register does not match the confirmed publication');
const s56url='https://thekakisto.wordpress.com/2026/11/25/rbi-ferr-20-percent-forex-hedging-cash-cost-2026/';
const s56=review.events.filter(e=>e.id==='S56');
if(s56.length!==1||s56[0].date!=='2026-10-10'||!s56[0].articles.some(a=>a.id===1841&&a.url===s56url))throw Error('S56 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='oil')?.events.includes('S56'))throw Error('S56 missing from the oil-shock series');
const s56entry=register.entries.filter(e=>e.event_id==='S56'&&e.post_id===1841&&e.post_url===s56url&&e.actual_publication_date==='2026-11-25'&&e.word_count===1995);
if(s56entry.length!==1)throw Error('S56 research register does not match the confirmed publication');

const s29url='https://thekakisto.wordpress.com/2026/11/30/india-gold-duty-six-months-official-unofficial-imports-q3-2026/';
const s29=review.events.filter(e=>e.id==='S29');
if(s29.length!==1||s29[0].date!=='2026-05-13'||!s29[0].articles.some(a=>a.id===1843&&a.url===s29url))throw Error('S29 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='oil')?.events.includes('S29'))throw Error('S29 missing from the oil-shock series');
const s29entry=register.entries.filter(e=>e.event_id==='S29'&&e.post_id===1843&&e.post_url===s29url&&e.actual_publication_date==='2026-11-30'&&e.word_count===1686);
if(s29entry.length!==1)throw Error('S29 research register does not match the confirmed publication');

const s57url='https://thekakisto.wordpress.com/2026/12/02/india-q2-fy2026-27-gdp-growth-spending-mix-measurement/';
const s57=review.events.filter(e=>e.id==='S57');
if(s57.length!==1||s57[0].date!=='2026-11-30'||!s57[0].articles.some(a=>a.id===1844&&a.url===s57url))throw Error('S57 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='measurement')?.events.includes('S57'))throw Error('S57 missing from the measurement series');
const s57entry=register.entries.filter(e=>e.event_id==='S57'&&e.post_id===1844&&e.post_url===s57url&&e.actual_publication_date==='2026-12-02'&&e.word_count===1704);
if(s57entry.length!==1)throw Error('S57 research register does not match the confirmed publication');


const s58url='https://thekakisto.wordpress.com/2026/12/05/india-december-2026-rbi-repo-rate-hike-mpc-inflation-transmission/';
const s58=review.events.filter(e=>e.id==='S58');
if(s58.length!==1||s58[0].date!=='2026-12-04'||!s58[0].articles.some(a=>a.id===1845&&a.url===s58url))throw Error('S58 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S58'))throw Error('S58 missing from the rates series');
const s58entry=register.entries.filter(e=>e.event_id==='S58'&&e.post_id===1845&&e.post_url===s58url&&e.actual_publication_date==='2026-12-05'&&e.word_count===1548);
if(s58entry.length!==1)throw Error('S58 research register does not match the confirmed publication');


const s59url='https://thekakisto.wordpress.com/2026/12/07/india-rbi-december-2026-corporate-bond-market-foreign-investment-bank-funding/';
const s59=review.events.filter(e=>e.id==='S59');
if(s59.length!==1||s59[0].date!=='2026-12-04'||!s59[0].articles.some(a=>a.id===1846&&a.url===s59url))throw Error('S59 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S59'))throw Error('S59 missing from the rates series');
const s59entry=register.entries.filter(e=>e.event_id==='S59'&&e.post_id===1846&&e.post_url===s59url&&e.actual_publication_date==='2026-12-07'&&e.word_count===1790);
if(s59entry.length!==1)throw Error('S59 research register does not match the confirmed publication');
const s60url='https://thekakisto.wordpress.com/2026/12/09/rbi-december-2026-loan-rate-disclosure-comparison-apr/';
const s60=review.events.filter(e=>e.id==='S60');
if(s60.length!==1||s60[0].date!=='2026-12-08'||!s60[0].articles.some(a=>a.id===1847&&a.url===s60url))throw Error('S60 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S60'))throw Error('S60 missing from the rates series');
const s60entry=register.entries.filter(e=>e.event_id==='S60'&&e.post_id===1847&&e.post_url===s60url&&e.actual_publication_date==='2026-12-09'&&e.word_count===1727);
if(s60entry.length!==1)throw Error('S60 research register does not match the confirmed publication');

const s61url='https://thekakisto.wordpress.com/2026/12/12/rbi-ai-financial-sector-governance-model-risk-credit-2026/';
const s61=review.events.filter(e=>e.id==='S61');
if(s61.length!==1||s61[0].date!=='2026-12-10'||!s61[0].articles.some(a=>a.id===1849&&a.url===s61url))throw Error('S61 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S61'))throw Error('S61 missing from the rates series');
const s61entry=register.entries.filter(e=>e.event_id==='S61'&&e.post_id===1849&&e.post_url===s61url&&e.actual_publication_date==='2026-12-12'&&e.word_count===1913);
if(s61entry.length!==1)throw Error('S61 research register does not match the confirmed publication');



const s62url='https://thekakisto.wordpress.com/2026/12/14/rbi-rural-cooperative-banks-concentration-risk-management-directions-2026/';
const s62=review.events.filter(e=>e.id==='S62');
if(s62.length!==1||s62[0].date!=='2026-12-10'||!s62[0].articles.some(a=>a.id===1850&&a.url===s62url))throw Error('S62 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S62'))throw Error('S62 missing from the rates series');
const s62entry=register.entries.filter(e=>e.event_id==='S62'&&e.post_id===1850&&e.post_url===s62url&&e.actual_publication_date==='2026-12-14'&&e.word_count===1876);
if(s62entry.length!==1)throw Error('S62 research register does not match the confirmed publication');

const s63url='https://thekakisto.wordpress.com/2026/12/16/rbi-payments-bank-business-correspondent-outlet-touchpoint-reform-2026/';
const s63=review.events.filter(e=>e.id==='S63');
if(s63.length!==1||s63[0].date!=='2026-12-15'||!s63[0].articles.some(a=>a.id===1853&&a.url===s63url))throw Error('S63 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S63'))throw Error('S63 missing from the rates series');
const s63entry=register.entries.filter(e=>e.event_id==='S63'&&e.post_id===1853&&e.post_url===s63url&&e.actual_publication_date==='2026-12-16'&&e.word_count===1995);
if(s63entry.length!==1)throw Error('S63 research register does not match the confirmed publication');


const s64url='https://thekakisto.wordpress.com/2026/12/19/india-rbi-december-2026-mpc-minutes-two-dissents-policy-stance/';
const s64=review.events.filter(e=>e.id==='S64');
if(s64.length!==1||s64[0].date!=='2026-12-18'||!s64[0].articles.some(a=>a.id===1856&&a.url===s64url))throw Error('S64 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S64'))throw Error('S64 missing from the rates series');
const s64entry=register.entries.filter(e=>e.event_id==='S64'&&e.post_id===1856&&e.post_url===s64url&&e.actual_publication_date==='2026-12-19'&&e.word_count===1947);
if(s64entry.length!==1)throw Error('S64 research register does not match the confirmed publication');


const s65url='https://thekakisto.wordpress.com/2026/12/23/rbi-december-2026-control-functions-risk-compliance-internal-audit/';
const s65=review.events.filter(e=>e.id==='S65');
if(s65.length!==1||s65[0].date!=='2026-12-22'||!s65[0].articles.some(a=>a.id===1860&&a.url===s65url))throw Error('S65 chronology and WordPress publication do not reconcile');
if(!review.series.find(x=>x.id==='rates')?.events.includes('S65'))throw Error('S65 missing from the rates series');
const s65entry=register.entries.filter(e=>e.event_id==='S65'&&e.post_id===1860&&e.post_url===s65url&&e.actual_publication_date==='2026-12-23'&&e.word_count===1940);
if(s65entry.length!==1)throw Error('S65 research register does not match the confirmed publication');

const page=readFileSync('lib/year-review.mjs','utf8'),renderer=readFileSync('lib/outcome-scorecard.mjs','utf8'),build=readFileSync('build.mjs','utf8');
for(const [name,txt] of [['review',page],['build',build]]){
 if(!txt.includes(target))throw Error('Canonical flagship not linked by '+name);
}
if(!renderer.includes("data.flagship"))throw Error('Outcome page has no flagship reader entry');
if(!build.includes('1814: [['))throw Error('Canonical annual article lacks research companions');
console.log('Annual flagship integration OK: WordPress 1814 is canonical, C18 completed at article level, '+review.events.length+' milestones and five outcomes remain distinct.');
