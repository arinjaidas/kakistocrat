"""Post new data releases, new articles and the weekly quiz to a Telegram channel. Runs after each build in the markets workflow.
Needs one GitHub secret the owner creates: TELEGRAM_BOT_TOKEN (from @BotFather). TELEGRAM_CHAT_ID is optional and replaces the channel below.
Without the token it does nothing. On the first run it records what is already out and posts nothing."""
import datetime, html, json, os, re, sys, urllib.parse, urllib.request
TOKEN, CHAT = os.environ.get('TELEGRAM_BOT_TOKEN'), os.environ.get('TELEGRAM_CHAT_ID') or '@kakistocrat_india'
if not TOKEN: print('notify: no Telegram token, skipped'); sys.exit(0)
feed = open('dist/feeds/data.xml', encoding='utf8').read()
items = re.findall(r'<item><title>(.*?)</title><link>(.*?)</link><guid[^>]*>(.*?)</guid>', feed)
SITE = 'https://kakistocrat.pages.dev'
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
recent = lambda d: 0 <= (today - datetime.date.fromisoformat(d[:10])).days <= 3
# articles from the last three days only, so older pieces are never announced as new
for p in json.load(open('data/wp-cache.json', encoding='utf8'))['posts']:
    if recent(p['date']):
        title = html.unescape(re.sub(r'<[^>]+>', '', p['title']['rendered'])).replace('\xa0', ' ')
        items.append((title, f"{SITE}/a/{p['slug']}/", f"article:{p['id']}"))
for q in json.load(open('data/quiz.json', encoding='utf8'))['sets']:
    if recent(q['id']): items.append((f"This week's quiz: {q['title']}. Five questions.", f'{SITE}/quiz/', f"quiz:{q['id']}"))
path = 'data/notified.json'; seen = set(json.load(open(path))) if os.path.exists(path) else None
unesc = lambda t: t.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&apos;', "'").replace('&amp;', '&')
new = [] if seen is None else [(t, l, g) for t, l, g in items if g not in seen]
failed = {g for _, _, g in new[8:]}
for t, l, g in new[:8]:
    body = urllib.parse.urlencode({'chat_id': CHAT, 'text': f'{unesc(t)}\n{unesc(l)}', 'disable_web_page_preview': 'true'}).encode()
    try: urllib.request.urlopen(f'https://api.telegram.org/bot{TOKEN}/sendMessage', data=body, timeout=30); print('notify: posted', unesc(t))
    except Exception as e: failed.add(g); print('notify: failed', type(e).__name__)
json.dump(sorted(({g for _, _, g in items} | (seen or set())) - failed), open(path, 'w'))
print('notify:', 'initialised' if seen is None else f'{len(new)} new')
