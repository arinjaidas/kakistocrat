// Difficult words, explained where they are used. The first use of a word in a page's running text becomes a small button; a tap shows the meaning.
// The reader stays on the page and no wording changes. At most six on a page, longest names first.
const G = [
  ['repo rate', /\b(?:policy )?repo rate\b/i, 'The interest the RBI charges banks for short loans. When it rises, loans across the country tend to cost more.'],
  ['basis points', /\bbasis[- ]points?\b/i, 'Hundredths of one percentage point. 50 basis points is half a point: from 5.50% to 6.00%.'],
  ['fiscal deficit', /\bfiscal deficit\b/i, 'How much more the government spends in a year than it earns. It borrows the difference.'],
  ['revenue deficit', /\brevenue deficit\b/i, 'The part of the government’s borrowing that pays for running costs, such as salaries, interest and subsidies, rather than for building things.'],
  ['primary deficit', /\bprimary deficit\b/i, 'The fiscal deficit without interest payments on old loans.'],
  ['current account deficit', /\bcurrent[- ]account (?:deficit|surplus|balance)\b/i, 'The difference between what a country pays the world for goods, services and income and what it earns from the world.'],
  ['balance of payments', /\bbalance of payments\b/i, 'The record of all money coming into and going out of a country.'],
  ['foreign exchange reserves', /\b(?:foreign exchange|forex) reserves\b/i, 'Dollars, other currencies and gold held by the RBI. They pay for imports in an emergency and steady the rupee.'],
  ['core inflation', /\bcore inflation\b/i, 'Inflation without food and fuel, whose prices jump around. It shows where prices are heading underneath.'],
  ['CPI', /\bCPI\b/, 'Consumer Price Index: what a typical basket of household goods and services costs. India’s inflation rate is measured with it.'],
  ['WPI', /\bWPI\b/, 'Wholesale Price Index: the prices of goods sold in bulk, before they reach shops.'],
  ['base effect', /\bbase effects?\b/i, 'When a growth rate looks high or low mainly because the same month a year earlier was unusual.'],
  ['GVA', /\bGVA\b/, 'Gross value added: what each sector produces, minus the materials it used. Add product taxes, take away subsidies, and you get GDP.'],
  ['capital expenditure', /\b(?:capital expenditure|capex)\b/i, 'Money spent on things that last, such as roads, railways and machines.'],
  ['IIP', /\bIIP\b/, 'Index of Industrial Production: how much factories, mines and power stations make each month.'],
  ['MPC', /\bMPC\b/, 'Monetary Policy Committee: the six people who vote on the RBI’s interest rate. Three are from the RBI and three are named by the government.'],
  ['dissent', /\bdissents?\b/i, 'A vote against the committee’s decision.', /\bMPC\b/],
  ['CRR', /\bCRR\b|\bcash reserve ratio\b/i, 'Cash reserve ratio: the share of deposits that banks must keep with the RBI and cannot lend.'],
  ['MCLR', /\bMCLR\b/, 'The lowest rate a bank sets for many older floating loans, based on what its own money costs.'],
  ['credit-deposit ratio', /\bcredit[-–]deposit ratio\b/i, 'How much of each ₹100 of deposits banks have lent out.'],
  ['M3', /\bM3\b/, 'All the money in the economy: cash people hold plus their bank deposits.'],
  ['liquidity', /\bliquidity\b/i, 'How easily money is available, or how quickly something can be turned into cash.'],
  ['bond yield', /\b(?:bond|G-Sec|gilt) yields?\b/i, 'The yearly return a bond pays at today’s price. When bond prices fall, yields rise.'],
  ['G-Sec', /\bG-Secs?\b/, 'Government securities: loans to the Government of India that can be bought and sold.'],
  ['Treasury bills', /\bT(?:reasury )?-?bills?\b/, 'Loans to the government for up to a year.'],
  ['NPA', /\bNPAs?\b|\bnon-performing (?:assets?|loans?)\b/i, 'A loan on which the borrower has not paid for more than 90 days.'],
  ['FPI', /\bFPIs?\b/, 'Foreign portfolio investors: funds and people abroad who buy Indian shares and bonds.'],
  ['FDI', /\bFDI\b/, 'Foreign direct investment: money from abroad that builds or buys a lasting share of a business.'],
  ['remittances', /\bremittances?\b/i, 'Money sent home by people working abroad.'],
  ['forward premium', /\bforward premi(?:um|a)\b/i, 'The extra cost of fixing today the price of dollars to be bought later.'],
  ['hedging', /\bhedg(?:e|es|ing)\b/i, 'Paying a little now to be protected if a price or exchange rate moves against you.'],
  ['FCNR(B)', /\bFCNR\(B\)/, 'Deposits that Indians living abroad keep in Indian banks in a foreign currency, such as dollars.'],
  ['tariff', /\btariffs?\b/i, 'A tax on goods coming in from another country.', /customs|imports?\b/i, /(?:electricity|power|solar|discom|metro|telecom)[^.]{0,40}tariff/i],
  ['rules of origin', /\brules of origin\b/i, 'The rules that decide which country a product really comes from, and so which duty applies.'],
  ['MSP', /\bMSP\b|\bminimum support price\b/i, 'Minimum support price: the price at which the government promises to buy certain crops.'],
  ['kharif', /\bkharif\b/i, 'Crops sown with the monsoon and harvested in autumn, such as rice, cotton and soybean.'],
  ['rabi', /\brabi\b/i, 'Crops sown in winter and harvested in spring, such as wheat, mustard and gram.'],
  ['PLFS', /\bPLFS\b/, 'Periodic Labour Force Survey: the government’s household survey of who has work and who is looking for it.'],
  ['labour force', /\blabour force\b/i, 'Everyone who has a job or is looking for one.'],
  ['cess', /\bcess(?:es)?\b/i, 'A tax added on top of another tax for a stated purpose. The Centre does not have to share it with the states.'],
  ['devolution', /\bdevolution\b/i, 'The share of the Centre’s taxes that is passed on to the states.'],
  ['P/E', /\bP\/E\b|\bprice-to-earnings\b/i, 'What investors pay for each rupee of a company’s yearly profit.'],
  ['market value', /\bmarket capitali[sz]ation\b/i, 'The price of all a company’s shares added together.'],
  ['seasonally adjusted', /\bseasonally adjusted\b/i, 'Corrected for patterns that repeat every year, such as festivals and harvests.'],
];
const esc = s => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
// Works on finished HTML: only inside <p> and <li>, never inside links, buttons, headings, tables, scripts or pictures.
export function gloss(html, max = 6) {
  const parts = html.split(/(<[^>]+>)/), used = new Set(G.filter(([, , , need, not]) => (need && !need.test(html)) || (not && not.test(html))).map(g => g[0])); let p = 0, off = 0, n = 0, skip = '';
  for (let i = 0; i < parts.length && n < max; i++) {
    const t = parts[i]; if (!t) continue;
    if (t[0] === '<' && i % 2) { const m = /^<(\/?)([a-z0-9]+)/i.exec(t); if (!m) continue; const tag = m[2].toLowerCase(), end = !!m[1];
      if (skip) { if (end && tag === skip) skip = ''; continue; }
      if (!end && /^(script|style|svg|textarea|select|template)$/.test(tag)) { skip = tag; continue; }
      if (tag === 'p' || tag === 'li') { p = Math.max(0, p + (end ? -1 : 1)); if (!end && /class="[^"]*\b(when|meta|by|hero-k|ro-|tag|kicker|mp-t|dk-i)\b/.test(t)) p = 0; }
      if (/^(a|button|h[1-6]|table|figcaption|summary|nav|label|dt|time|b|strong)$/.test(tag)) off = Math.max(0, off + (end ? -1 : 1));
      continue; }
    if (skip || off || !p || t.length < 25) continue;
    for (const [name, rx, def] of G) { if (used.has(name)) continue; const m = rx.exec(parts[i]); if (!m || parts[i].slice(0, m.index).includes('<')) continue;
      used.add(name); n++; parts[i] = `${parts[i].slice(0, m.index)}<button type="button" class="gl" aria-expanded="false" data-d="${esc(def)}">${m[0]}</button>${parts[i].slice(m.index + m[0].length)}`; break; }
  }
  return parts.join('');
}
export const GLOSSARY = G;
