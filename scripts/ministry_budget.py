# What each ministry is given to spend, read from the Union Budget's own book of ministry estimates (one PDF, once a year).
# Usage: python3 scripts/ministry_budget.py [allsbe.pdf]   writes data/ministry_budget.json. Needs pdftotext.
# It stops if the departments do not add up to the Budget's printed total. A department's schemes are kept only if they add up to its total.
import sys, re, json, subprocess, tempfile, os, collections
URL = 'https://www.indiabudget.gov.in/doc/eb/allsbe.pdf'; pdf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.mkdtemp(), 'allsbe.pdf')
if len(sys.argv) < 2: subprocess.run(['curl', '-sSfL', '-m', '180', '-A', 'Mozilla/5.0', '-o', pdf, URL], check=True)
T = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
N = r'(?:-?[\d,]*\d\.\d\d|\.\.\.)'; f = lambda s: 0.0 if s == '...' else float(s.replace(',', ''))
years = re.search(r'Actual (\d{4})-\d{4}\s+Budget (\d{4})-(\d{4})\s+Revised \d{4}-\d{4}\s+Budget (\d{4})-(\d{4})', T)
# 1. the list of ministries and their departments, at the front of the book
head = T[:T.index('DEMAND NO. 1\n')]; M, cur = [], None
for l in head.split('\n'):
    m = re.match(rf'^((?:MINISTRY|DEPARTMENT|THE PRESIDENT)[A-Z ,&-]+?)\s{{2,}}({N})\s+({N})\s+({N})', l)
    d = re.match(rf'^\s*(\d+)\.\s+(.+?)\s{{2,}}({N})\s+({N})\s+({N})\s+\d+-\d+', l)
    if m: cur = {'name': m[1].strip(), 'total': f(m[4]), 'departments': []}; M.append(cur)
    elif d: cur['departments'].append({'no': int(d[1]), 'name': re.sub(r'\s+', ' ', d[2]), 'now': f(d[5])})
grand = f(re.search(rf'GRAND TOTAL\s+{N}\s+{N}\s+({N})', head)[1])
# 2. each department's own pages: last year's budget and revised estimate, then its schemes
parts = re.split(r'(?:DEMAND NO\. *|\n *No\. *)(\d+)(?: \(APPROPRIATION\))? *\n', T); body = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
row = re.compile(rf'^(.*?)\s+((?:{N}\s+){{11}}{N})\s*$')
for m in M:
    for d in m['departments']:
        B = body[d['no']]; net = next((r for r in (row.match(l) for l in B.split('\n')) if r and r[1].strip() == 'Net'), None) or sys.exit(f"no net line: {d['no']} {d['name']}"); v = [f(x) for x in net[2].split()]
        d['was'], d['revised'] = v[5], v[8]; assert abs(v[11] - d['now']) < .02, (d, v)
        A = re.split(r'\nB\. +(?:Developmental|Investment)', B)[0].split('A. The Budget allocations')[-1]; it, k = [], None
        for l in A.split('\n'):
            r = row.match(l); name, x = (r[1], [f(y) for y in r[2].split()]) if r else (l, None); s = name.strip()
            top = re.match(r'^\s*(\d+)\.\s+(\D.*)$', name)
            if top and int(top[1]) == len(it) + 1: k = {'name': top[2].strip(), 'v': x, 'sub': [], 'wrap': True, 'less': False, 'at': name.index(top[2])}; it.append(k); continue
            if not k: continue
            if re.match(r'^\s*\d+\.\d+\s', name): k['wrap'] = False; k['less'] = False; k['sub'].append(x or [0] * 12); continue
            if re.match(r'^Total\b', s):
                key = re.sub(r'\W', '', s[5:]).lower(); own = re.sub(r'\W', '', k['name']).lower()
                if x and k['v'] is None and (not key or own.startswith(key[:18])): k['v'] = x
                k['wrap'] = False; continue
            if s == 'Net' and x:
                if k['less'] and k['sub'] and k['v'] is None: k['sub'][-1] = x
                else: k['v'] = x
                k['less'] = False; continue
            if x and not s: k['less'] = True; continue # money recovered, taken off in the "Net" line that follows
            if s and k['wrap'] and len(s) < 90 and len(name) - len(name.lstrip()) >= k['at'] - 1 and not re.match(r'^(No\. \d|Notes on|\(In|Actual|Revenue|Central|Centre|Other|Autonomous|Establishment|Grand|Transfers|Statutory|Public Sector)', s):
                k['name'] += ' ' + s
                if x and k['v'] is None: k['v'] = x
            else: k['wrap'] = False
        for z in it:
            if z['v'] is None and z['sub']: z['v'] = [sum(c) for c in zip(*z['sub'])]
        ok = it and all(z['v'] for z in it) and abs(sum(z['v'][11] for z in it) - d['now']) < .1
        if ok: d['items'] = [{'name': re.sub(r'\s+', ' ', z['name']), 'now': z['v'][11], 'revised': z['v'][8], 'was': z['v'][5]} for z in sorted(it, key=lambda z: -z['v'][11])[:8] if z['v'][11] >= 1]
        else: print('no scheme list:', d['no'], d['name'], len(it), [z['name'][:30] for z in it if not z['v']][:4], round(sum((z['v'] or [0] * 12)[11] for z in it), 2), d['now'])
    s = sum(d['now'] for d in m['departments']); assert abs(s - m['total']) < .1, (m['name'], s, m['total'])
    m['was'], m['revised'] = (round(sum(d[k] for d in m['departments']), 2) for k in ('was', 'revised'))
tot = sum(m['total'] for m in M); assert abs(tot - grand) < .5, (tot, grand)
json.dump({'year': f'{years[4]}-{years[5][2:]}', 'before': f'{years[2]}-{years[3][2:]}', 'total': grand, 'source': URL, 'sourceName': f'Expenditure Budget {years[4]}-{years[5][2:]}, Ministry of Finance', 'ministries': M}, open('data/ministry_budget.json', 'w'), ensure_ascii=False, indent=1)
print(len(M), 'ministries,', sum(len(m['departments']) for m in M), 'departments,', grand, 'crore;', sum('items' in d for m in M for d in m['departments']), 'with schemes')
