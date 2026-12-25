// RBI primary-source FCNR(B) facility and half-year balance-of-payments reconciliation.
// Gross facility snapshots and net NRI BoP flows are intentionally separate.
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const usd=(x,signed=false)=>(x<0?'−':signed&&x>0?'+':'')+'US$'+Math.abs(x).toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:3})+'bn';
export function fcnrCsv(data){
 const cells=['release_date','snapshot_as_of','vintage','fcnr_gross_usd_bn','ofcb_gross_usd_bn','ecb_gross_usd_bn','total_gross_usd_bn','original_rbi_release'];
 const rows=data.facility.snapshots.map(s=>[s.release_date,s.as_of,s.vintage,s.fcnr_usd_bn,s.ofcb_usd_bn,s.ecb_usd_bn,s.total_usd_bn,s.source_url]);
 const q=x=>'"'+String(x).replace(/"/g,'""')+'"';
 return [cells,...rows].map(r=>r.map(q).join(',')).join('\n')+'\n';
}
export function financingCsv(data){
 const h=['rbi_component','apr_sep_2026_preliminary_usd_bn','apr_sep_2025_partially_revised_usd_bn','source'];
 const q=x=>'"'+String(x).replace(/"/g,'""')+'"';
 const b=data.bop;
 return [h,...b.financial_flow_components.map(r=>[r.label,r.value,r.prior,b.source_url])].map(r=>r.map(q).join(',')).join('\n')+'\n';
}
export function fcnrFinancingPage({data,pageHead}){
 const b=data.bop,f=data.facility,snap=f.snapshots,rows=b.financial_flow_components;
 const timeline=snap.map(s=>'<div class="fc-snapshot"><div><time datetime="'+esc(s.as_of)+'">'+esc(s.as_of)+'</time><small>Release '+esc(s.release_date)+'</small></div><div><strong>'+usd(s.fcnr_usd_bn)+'</strong><span>FCNR(B) gross facility mobilisations</span></div><div><strong>'+usd(s.total_usd_bn)+'</strong><span>All qualifying scheme inflows</span></div><p>'+esc(s.vintage)+' · <a href="'+esc(s.source_url)+'">RBI release</a></p></div>').join('');
 const shares=rows.map(r=>'<div class="fc-finance-item"><span>'+esc(r.label)+'</span><strong class="'+(r.value<0?'fc-neg':'fc-pos')+'">'+usd(r.value,true)+'</strong><small>Prior half-year: '+usd(r.prior,true)+(r.id==='banking'?'; of which NRI deposits '+usd(r.of_which_nri_deposits,true)+' in current period':'')+'</small></div>').join('');
 const sources=[['Original FCNR(B) swap circular, 8 June 2026',f.primary_notification],...snap.map(s=>['RBI facility mobilisation release, '+s.release_date,s.source_url]),['RBI BoP release, 13 November 2026',b.source_url]];
 const json=JSON.stringify(data).replace(/</g,'\\u003c');
 return pageHead('Research Notebook','What the 2026 dollar-deposit window raised','The RBI paid banks’ hedging cost on three-to-five-year NRI deposits from June 2026. This is what came in, and what it did to the balance of payments.')+
 '<div class="wrap fc-wrap"><p class="fc-notice"><strong>Two different measures.</strong> The window’s total counts every deposit made. The balance of payments counts deposits net of withdrawals, over April to September. Do not subtract one from the other.</p>'+
 '<div class="fc-kpis"><div><span>FCNR(B) gross facility mobilised by 18 September report</span><strong>'+usd(snap.at(-1).fcnr_usd_bn)+'</strong></div><div><span>Net NRI deposits in April–September BoP</span><strong>'+usd(rows.find(r=>r.id==='banking').of_which_nri_deposits)+'</strong></div><div><span>April–September current account</span><strong>'+usd(b.current_account.total)+'</strong></div></div>'+
 '<section><h2>1. The RBI’s facility and its publication dates</h2><p>The facility began on 8 June 2026 for eligible three-to-five-year FCNR(B) deposits. Banks could swap qualifying dollar inflows with the RBI. The RBI subsequently advanced the deposit mobilisation cutoff to 31 August, although reporting and settlement continued later. The snapshots below are cumulative reports <strong>as of different dates</strong>; they are not three independent inflows to be added.</p>'+
 '<div class="fc-snapshots">'+timeline+'</div><p>The RBI also reported external commercial borrowing and overseas foreign-currency borrowing under the wider swap facility. Each snapshot totals those scheme components; it is not the value of all foreign financing transactions by India for the calendar year.</p></section>'+
 '<section><h2>2. Goods, services, transfers and primary income</h2>'+
 '<div class="fc-current"><div><span>Merchandise, net</span><strong>'+usd(b.current_account.goods,true)+'</strong></div><div><span>Services, net</span><strong>'+usd(b.current_account.services,true)+'</strong></div><div><span>Transfers, net</span><strong>'+usd(b.current_account.transfers,true)+'</strong></div><div><span>Primary income, net</span><strong>'+usd(b.current_account.income,true)+'</strong></div><div class="fc-total"><span>Published current account</span><strong>'+usd(b.current_account.total,true)+'</strong></div></div>'+
 '<p>Services and transfers offset much of the goods deficit, but primary income outflows left a current-account deficit. The goods balance is not the current account. All figures are US$ billions for <strong>'+esc(b.current_period)+'</strong>.</p></section>'+
 '<section><h2>3. Where the external financing came from</h2><p>These are the components of the RBI’s published <strong>capital account (B) aggregate</strong>, which includes financial-account transactions. The current period is preliminary, and the previous year is partially revised.</p>'+
 '<div class="fc-financing">'+shares+'</div><div class="fc-overall"><span>RBI reported B aggregate</span><strong>'+usd(b.financial_aggregate,true)+'</strong><span>Overall balance, including current account</span><strong>'+usd(b.overall_balance,true)+'</strong></div>'+
 '<p><strong>Do not double-count the NRI line.</strong> The '+usd(rows.find(r=>r.id==='banking').of_which_nri_deposits)+' of net NRI deposits is a disclosure within banking capital, not an additional item on top of '+usd(rows.find(r=>r.id==='banking').value)+' of net banking capital. It is especially informative because the latter comprises more than the former by a small negative net contribution elsewhere in banking capital.</p></section>'+
 '<section class="fc-tool"><h2>4. What if deposit financing were smaller?</h2><p>Keep every other reported BoP component fixed and change only the hypothetical <em>net NRI deposit</em> line. This sensitivity test illustrates the arithmetic of the RBI ledger; it is not a prediction that those other flows, the exchange rate or central-bank reserves would remain unchanged.</p>'+
 '<div class="fc-tool-input"><label for="fc-nri">Assumed net NRI deposits for April–September, US$ billion<input id="fc-nri" type="range" min="-25" max="150" step=".1" value="'+rows.find(r=>r.id==='banking').of_which_nri_deposits+'"></label><output id="fc-nri-num" for="fc-nri">US$125.6bn</output></div>'+
 '<div class="fc-tool-results"><div><span>Recomputed B aggregate</span><strong id="fc-b">+US$92.6bn</strong></div><div><span>Recomputed overall balance, CA + B</span><strong id="fc-overall">+US$66.8bn</strong></div><div><span>Difference from reported overall balance</span><strong id="fc-gap">US$0.0bn</strong></div></div>'+
 '<button type="button" id="fc-reset">Use reported NRI deposit figure</button><p id="fc-explain" role="status" aria-live="polite"></p></section>'+
 '<section><h2>5. What a stronger-looking balance still cannot prove</h2><ul>'+data.cautions.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>'+
 '<p>Pay particular attention to the <strong>three-to-five-year underlying deposit tenor</strong>. Dollars arriving in a bank can relieve liquidity pressure today, while the maturity, remuneration, bank hedge and eventual repayment create different future exposures. The RBI’s reserve accounting entry has an inverse sign convention: negative monetary movements denote a transaction-flow increase. These movements are not the same as the change in the mark-to-market value of the reserve stock.</p>'+
 '<h3>Original documents</h3><ul>'+sources.map(([n,url])=>'<li><a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(n)+'</a></li>').join('')+'</ul>'+
 '<div class="fc-links"><a href="/api/research/fcnr-2026.json">Download full data and caveats</a><a href="/research/fcnr-2026/facility.csv">Download facility milestones CSV</a><a href="/research/fcnr-2026/bop-financing.csv">Download BoP financing CSV</a>'+data.research_links.map(r=>'<a href="'+esc(r.url)+'">'+esc(r.name)+'</a>').join('')+'</div></section></div>'+
 '<script type="application/json" id="fc-data">'+json+'</script><link rel="stylesheet" href="/fcnr-2026.css"><script defer src="/fcnr-2026.js"></script>';
}
