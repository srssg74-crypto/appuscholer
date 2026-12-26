"""Version 171: recorded voices for the other library lectures. Every slide has a file in both languages, each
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
    # A lecture that still has field-specific slides (rewritten lectures from 203 on have none).
    K = pg.evaluate("""()=>{LS.set('appu_field','psychology');for(const k of Object.keys(AP_REC)){if(apLecFor(k).length<AP_LECT[k].length)return k}return null}""")
    if K:
        r = pg.evaluate("""k=>{AP.th=AP.th||{};const Ls=AP_LECT[k],sc=apLecFor(k);AP.les.lib=k;const out=[];
          for(let i=0;i<sc.length;i++){const u=thRecUrl(i);const o=Ls.indexOf(sc[i]);out.push([u,o])}return{n:Ls.length,m:sc.length,out}}""", K)
        ok(r['m'] < r['n'], 'the field filter shows fewer slides than the whole lecture (%d of %d)' % (r['m'], r['n']))
        ok(all(u and u.endswith('/%02d.mp3' % o) for u, o in r['out']), 'each shown slide plays the file of its own place in the lecture')
    else:
        ok(True, 'no lecture left with field-specific slides')
    ok(pg.evaluate("()=>{AP.th=AP.th||{};AP.les.lib='lib_power-and-sample-size';return thRecUrl(999)===null}"), 'no file past the last slide')
    # The file each scene plays must hold that scene's own words: checked against index.json for every field group,
    # both languages and every lecture, without using the same lookup the app uses.
    bad = pg.evaluate("""async()=>{const sha=async t=>{const h=await crypto.subtle.digest('SHA-1',new TextEncoder().encode(t));return [...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('').slice(0,12)};
      const fields=['psychology','education','sociology','nursing','commerce','history'],out=[];AP.th=AP.th||{};AP.th.recBad={};
      for(const k of Object.keys(AP_REC)){for(const lg of ['en','hi']){LS.set('appu_lectlang',lg);const man=await (await fetch('assets/voice/'+AP_REC[k]+'_'+lg+'/index.json')).json().catch(()=>null);
        for(const f of fields){LS.set('appu_field',f);AP.les.lib=k;const sc=apLecFor(k);
          for(let i=0;i<sc.length;i++){const u=thRecUrl(i);if(!u){out.push([k,lg,f,i,'no file']);continue}
            if(!man)continue;const nn=u.match(/(\\d+)\\.mp3$/)[1],want=await sha(lg==='hi'?(sc[i].sayH||sc[i].say||''):(sc[i].say||''));
            if(man[nn]!==want)out.push([k,lg,f,i,nn])}}}}
      LS.set('appu_field','psychology');LS.set('appu_lectlang','en');return out}""")
    ok(not bad, 'every scene, in every field and both languages, plays the file made from its own words: %s' % bad[:5])
    if K:
        st = pg.evaluate("""k=>{LS.set('appu_field','psychology');AP.les.lib=k;const Ls=AP_LECT[AP.les.lib],sc=apLecFor(AP.les.lib);
          const i=sc.findIndex((x,j)=>Ls.indexOf(x)!==j);const o=Ls.indexOf(sc[i]);AP.th.recBad={[k+'|en|'+o]:1};
          const r=[i,thRecUrl(i)];AP.th.recBad={[k+'|en|'+i]:1};r.push(thRecUrl(i));AP.th.recBad={};return r}""", K)
        ok(st[0] > 0 and st[1] is None and st[2], 'a broken file is remembered by its own place in the lecture, not by the scene number: %s' % st)
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
