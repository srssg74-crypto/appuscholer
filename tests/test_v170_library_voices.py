"""Version 170: recorded voices for the other library lectures. Every slide has a file in both languages, each
file still matches the slide text it was made from (index.json holds a hash of the text), and a field-specific
slide plays the file of its own place in the whole lecture."""
import sys, os, json, hashlib, re
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, BASE
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
L = {}
for l in src.split('\n'):
    if l.startswith('apLibAdd({'):
        o = json.loads(l[9:l.rstrip().rfind(')')]); L[o['id']] = o
rec = dict(re.findall(r"'lib_([a-z0-9-]+)':'([a-z0-9-]+)'", src[src.index('const AP_REC='):src.index('};', src.index('const AP_REC='))]))
ok(len(rec) == 21 and set(rec) == set(L), 'every library lecture has recorded voices (%d of %d)' % (len(rec), len(L)))
stale = []; missing = []
for lid, d in rec.items():
    if d in ('pvalue', 'nullhyp'): continue
    for lang, key in (('hi', 'sayH'), ('en', 'say')):
        folder = os.path.join(ROOT, 'assets', 'voice', d + '_' + lang)
        man = json.load(open(os.path.join(folder, 'index.json')))
        for i, sl in enumerate(L[lid]['slides']):
            k = '%02d' % i
            if not os.path.exists(os.path.join(folder, k + '.mp3')): missing.append((lid, lang, k)); continue
            txt = sl.get(key) or sl.get('say') or ''
            if man.get(k) != hashlib.sha1(txt.encode()).hexdigest()[:12]: stale.append((lid, lang, k))
ok(not missing, 'a file for every slide in Hindi and English: %s' % missing[:5])
ok(not stale, 'every file matches its slide text (remake the listed slides after an edit): %s' % stale[:5])
with sync_playwright() as p:
    errs = []; b, pg = new_page(p, errs); pg.goto(BASE); pg.wait_for_timeout(1500)
    r = pg.evaluate("""()=>{AP.th=AP.th||{};const k='lib_power-and-sample-size',Ls=AP_LECT[k],sc=apLecFor(k);AP.les.lib=k;const out=[];
      for(let i=0;i<sc.length;i++){const u=thRecUrl(i);const o=Ls.indexOf(sc[i]);out.push([u,o])}return{n:Ls.length,m:sc.length,out}}""")
    ok(r['m'] < r['n'], 'the field filter shows fewer slides than the whole lecture (%d of %d)' % (r['m'], r['n']))
    ok(all(u and u.endswith('/%02d.mp3' % o) for u, o in r['out']), 'each shown slide plays the file of its own place in the lecture')
    ok(pg.evaluate("()=>{AP.th=AP.th||{};AP.les.lib='lib_power-and-sample-size';return thRecUrl(999)===null}"), 'no file past the last slide')
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
