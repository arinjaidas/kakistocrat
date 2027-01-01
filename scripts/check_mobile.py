# Loads the main pages at phone width and fails if any page scrolls sideways or throws a script error.
# Usage: python3 scripts/check_mobile.py http://localhost:8811
import sys, asyncio, os
from playwright.async_api import async_playwright
PAGES = ['/', '/government/', '/government/ministries/', '/government/parliament/', '/government/ministries/finance/', '/government/ministries/commerce/', '/desk/decisions/', '/desk/releases/', '/company/yesbank/', '/world/', '/industry/', '/industry/power/', '/industry/houses/', '/daily-life/', '/desk/week/', '/desk/archive/', '/economy/jobs/', '/economy/gst/', '/economy/food/', '/economy/banks/', '/economy/rbi-forecasts/', '/states/government/', '/corrections/', '/magazine/', '/beat-the-rbi/', '/quiz/', '/desk/', '/markets/', '/companies/', '/commodities/', '/economy/', '/economy/prices/', '/economy/growth/', '/economy/rates/', '/economy/industry/', '/economy/money/', '/external/balance-of-payments/', '/economy/budget/', '/external/', '/trade/', '/hormuz/',
         '/states/', '/districts/', '/world/', '/ledger/', '/charts/', '/explore/', '/s/fx-usdinr/', '/state/kerala/', '/country/china/', '/company/hdfcbank/', '/topic/world/', '/research/oil-rupee/', '/guess/', '/following/', '/history/', '/history/repo-rate/', '/history/inflation/', '/history/gst/', '/history/rupee-dollar/']

async def check_menu(pg, base):
    await pg.goto(base + '/economy/jobs/', wait_until='load')
    if await pg.locator('#menu').is_visible(): return 'the menu is open before anyone taps it'
    await pg.locator('.menu-btn').click()
    await pg.wait_for_timeout(400)
    if not await pg.locator('#menu').is_visible(): return 'the menu button does not open the menu'
    links = await pg.evaluate("[...document.querySelectorAll('#menu a[href]')].map(a => a.getAttribute('href'))")
    need = ['/archive/', '/government/', '/industry/', '/daily-life/', '/desk/', '/economy/jobs/', '/economy/rates/', '/markets/', '/trade/', '/states/', '/explore/']
    gone = [u for u in need if u not in links]
    if gone: return 'missing from the menu: ' + ', '.join(gone)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    if await pg.locator('#menu').is_visible(): return 'Escape does not close the menu'

async def main(base):
    bad = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.getenv('KAKISTOCRAT_CHROMIUM')); pg = await b.new_page(viewport={'width': 360, 'height': 780})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        for u in PAGES:
            errs.clear()
            try: await pg.goto(base + u, wait_until='networkidle', timeout=45000)
            except Exception as e: bad.append((u, f'load: {e}'[:120])); continue
            await pg.wait_for_timeout(700)
            w = await pg.evaluate('document.documentElement.scrollWidth')
            if w > 365: bad.append((u, f'scrolls sideways: {w}px wide'))
            cut = await pg.evaluate("[...document.querySelectorAll('main .ip-tw, main .tbl-wrap, main article, main button, main input')].filter(e => { const r = e.getBoundingClientRect(); if (!r.width || r.right <= innerWidth + 4) return false; for (let a = e.parentElement; a && a.id !== 'main'; a = a.parentElement) if (/auto|scroll|hidden/.test(getComputedStyle(a).overflowX)) return false; return true; }).length")
            if cut: bad.append((u, f'{cut} boxes or controls cut off at the right edge'))
            if errs: bad.append((u, 'script error: ' + errs[0][:120]))
        try:
            why = await check_menu(pg, base)
            if why: bad.append(('menu', why))
        except Exception as e:
            bad.append(('menu', f'menu test: {e}'[:150]))
        await b.close()
    print(f'Mobile: {len(PAGES)} pages, {len(bad)} problems')
    for u, why in bad: print(' ', u, why)
    sys.exit(1 if bad else 0)
asyncio.run(main(sys.argv[1].rstrip('/')))
