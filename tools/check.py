"""Checks an update before it goes live.
Use: python3 tools/check.py updates/update-YYYY-MM-DD.json /tmp/notes.json /tmp/skip.txt
notes.json maps each story's url to the facts taken from that page.
skip.txt has one word per line that must not appear."""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT = {'headline': 85, 'lead': 45, 'reason': 110, 'number': 9, 'numberLabel': 100, 'why': 330, 'who': 180, 'next': 260, 'source': 50}
ART = 'cells baby lungs pill elders clinic air tools school lab sun mosquito debt vaccine journey heart sea train chair eye town otter bus bowl orchard stork'.split()
skip = [l.strip() for l in pathlib.Path(sys.argv[3]).read_text('utf-8').splitlines() if l.strip() and not l.startswith('#')]
SKIP = re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, skip)) + r')(?!\w)', re.I)
nums = lambda t: {n.replace(',', '') for n in re.findall(r'\d[\d,]*(?:\.\d+)?', t)}

path, notes = pathlib.Path(sys.argv[1]), json.loads(pathlib.Path(sys.argv[2]).read_text('utf-8'))
up, bad = json.loads(path.read_text('utf-8')), []
used = {s['url']: f.name for f in (ROOT / 'updates').glob('*-*.json') if f.name != path.name for s in json.loads(f.read_text('utf-8'))['stories']}
S = up['stories']
if not 3 <= len(S) <= 8: bad.append(f'{len(S)} stories: there must be 3 to 8')
if not up.get('when'): bad.append('no date line ("when")')
if path.stem not in json.loads((ROOT / 'updates/index.json').read_text('utf-8')): bad.append(f'{path.stem} is missing from updates/index.json')
for i, s in enumerate(S, 1):
    say = lambda m: bad.append(f'story {i}: {m}')
    for k, most in TEXT.items():
        if not s.get(k): say(f'{k} is empty')
        elif len(s[k]) > most: say(f'{k} has {len(s[k])} characters, the most is {most}')
    if not isinstance(s.get('what'), list) or not 2 <= len(s['what']) <= 3: say('"what" needs 2 or 3 paragraphs')
    if s.get('topic') not in ('Health', 'Science', 'Easier lives'): say('unknown topic')
    if s.get('art') not in ART: say('unknown picture')
    if not str(s.get('url', '')).startswith('https://'): say('no https link')
    if s.get('url') in used: say('already used in ' + used[s['url']])
    body = ' '.join([s.get(k, '') for k in [*TEXT, 'note']] + list(s.get('what') or []))
    if hit := SKIP.search(body): say(f'has a word from the skip list: {hit.group()}')
    if re.search(r'[<>]|https?:', body): say('has code or a link in the text')
    if s.get('url') not in notes: say('no notes from the original, so it was not read')
    elif miss := nums(body) - nums(str(notes[s['url']])): say('numbers not in the original: ' + ', '.join(sorted(miss)))
print('\n'.join(bad) if bad else f'All checks passed for {len(S)} stories')
sys.exit(bool(bad))
