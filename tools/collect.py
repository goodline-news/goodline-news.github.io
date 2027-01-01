"""Collects headlines into inbox/candidates.json. Runs on GitHub, uses no Claude allowance."""
import calendar, html, json, pathlib, re, time, urllib.request
import feedparser

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAYS, KEEP, PER_SITE = 10, 80, 10
lines = lambda f: [l.strip() for l in (ROOT / 'tools' / f).read_text('utf-8').splitlines() if l.strip() and not l.startswith('#')]
words = lambda ws: re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, ws)) + r')(?!\w)', re.I)
BAD = words('killed murder shooting war crash scandal lawsuit outbreak bombing horoscope podcast quiz obituary mice mouse recipe giveaway'.split())
GOOD = words('''cure cured treatment vaccine approved approves approval trial patients eliminated eliminate restored restore
free falls fallen fell drop dropped lowest record cheaper access saved save saves breakthrough first prevent prevents protect
clean solar battery children mothers cancer heart blind sight hearing housing homeless education school transplant recovery
recovers improves improved helps relief survival safer'''.split())
plain = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t or ''))).strip()

used = {s['url'].rstrip('/') for f in (ROOT / 'updates').glob('*-*.json') for s in json.loads(f.read_text('utf-8'))['stories']}
seen, found, report, now = set(), [], [], time.time()
for line in lines('feeds.txt'):
    name, url = [p.strip() for p in line.split('|', 1)]
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; GoodlineBot/1.0; +https://goodline-news.github.io)'})
        entries = feedparser.parse(urllib.request.urlopen(req, timeout=25).read()).entries
    except Exception as e:
        report.append({'site': name, 'problem': type(e).__name__ + ' ' + str(getattr(e, 'code', ''))}); continue
    mine = []
    for e in entries:
        t, link = plain(e.get('title')), e.get('link', '').split('?utm')[0]
        when = e.get('published_parsed') or e.get('updated_parsed')
        text = t + ' ' + plain(e.get('summary'))[:600]
        key = re.sub(r'\W+', '', t.lower())[:60]
        if not t or not when or not link.startswith('https://') or key in seen or link.rstrip('/') in used: continue
        age = (now - calendar.timegm(when)) / 86400
        if age > DAYS or BAD.search(t): continue
        seen.add(key)
        score = len(set(w.lower() for w in GOOD.findall(text))) - age / 10
        mine.append({'title': t, 'url': link, 'site': name, 'date': time.strftime('%Y-%m-%d', when), 'score': round(score, 1)})
    mine.sort(key=lambda x: -x['score'])
    found += mine[:PER_SITE]
    report.append({'site': name, 'read': len(entries), 'kept': len(mine[:PER_SITE])})
found.sort(key=lambda x: -x['score'])
(ROOT / 'inbox').mkdir(exist_ok=True)
out = {'collected': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'sites': report, 'candidates': found[:KEEP]}
(ROOT / 'inbox' / 'candidates.json').write_text(json.dumps(out, ensure_ascii=False, indent=0) + '\n', 'utf-8')
for r in report: print(r)
print(len(out['candidates']), 'candidates')
