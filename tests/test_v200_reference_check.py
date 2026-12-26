"""Version 200: whole author list, DOI registry before "does not exist", unfinished and stale entries.
Network is replaced by a fake fetch."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright

fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

def W(doi, title, *names):
    return {'DOI': doi, 'title': [title], 'issued': {'date-parts': [[2020]]}, 'author': [{'family': n} for n in names]}
CR = {w['DOI']: w for w in [
    W('10.1111/all', 'Exam anxiety in nursing students', 'Sharma', 'García-López', 'van der Berg'),
    W('10.1111/second', 'Sleep and memory in adults', 'Lee', 'Williams'),
    W('10.1111/count', 'Coping styles of interns', 'Rao', 'Iyer', 'Khan'),
    W('10.1111/etal', 'Stress among resident doctors', 'Das', 'Roy', 'Sen'),
    W('10.1111/real', 'Loneliness and phone use in college students', 'Meena'),
]}
def E(cid, author, title, doi, **kw):
    d = {'cid': cid, 'author': author, 'year': '2020', 'title': title, 'source': '', 'doi': doi, 'type': 'Journal article'}
    d.update(kw); return d
LIB = [
    E('a', 'Sharma, R.; Garcia, M.; Berg, J.', 'Exam anxiety in nursing students', '10.1111/all'),
    E('b', 'Lee, K.; Li, T.', 'Sleep and memory in adults', '10.1111/second'),
    E('c', 'Rao, A.; Iyer, B.', 'Coping styles of interns', '10.1111/count'),
    E('d', 'Das, P. et al.', 'Stress among resident doctors', '10.1111/etal', pages='in press'),
    E('e', 'Meena, S.', 'Loneliness and phone use in college students', '10.1111/typo'),
    E('f', 'Nobody, Q.', 'A study that was never written anywhere', '10.1111/nothing'),
    E('g', 'Verma, A.', 'A thesis registered elsewhere', '10.5555/thesis'),
    E('h', 'Gupta, A.', 'Registry cannot be reached', '10.1111/down'),
]

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1280, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("""(cr)=>{window.fetch=async(u)=>{u=String(u);
      const J=(o,st)=>new Response(JSON.stringify(o),{status:st||200,headers:{'Content-Type':'application/json'}});
      let m=u.match(/api\\.crossref\\.org\\/works\\/(.+)$/);if(m){const d=decodeURIComponent(m[1]);return cr[d]?J({message:cr[d]}):new Response('',{status:404})}
      if(/crossref\\.org\\/works\\?/.test(u))return J({message:{items:Object.values(cr)}});
      m=u.match(/doi\\.org\\/api\\/handles\\/([^?]+)/);if(m){if(m[1]==='10.1111/down')return new Response('',{status:500});return m[1]==='10.5555/thesis'?J({responseCode:1}):J({responseCode:100},404)}
      return new Response('',{status:404})}}""", CR)
    pg.evaluate("l=>citSaveLib(l)", LIB)
    pg.evaluate("showTool('cite')"); pg.wait_for_timeout(200)
    pg.evaluate("rcRun(true)"); pg.wait_for_timeout(3500)
    c = pg.evaluate("(()=>{const c=rcCache();return citGetLib().map(d=>c[citKey(d)])})()")
    ks = lambda i: [x['k'] for x in c[i].get('m', [])]
    ok(c[0]['s'] == 'ok', 'accents, double surnames and particles still match: %s' % c[0].get('m'))
    ok(ks(1) == ['authors'] and c[1]['m'][0]['v'] == '2: Williams', 'second author Li does not pass for Williams: %s' % c[1].get('m'))
    ok(ks(2) == ['count'] and c[2]['m'][0]['v'] == '3', 'a missing author is reported: %s' % c[2].get('m'))
    ok(c[3]['s'] == 'ok', 'et al. is allowed to be shorter: %s' % c[3].get('m'))
    ok(c[4]['s'] == 'baddoi' and c[4]['f']['doi'] == '10.1111/real', 'wrong DOI on a real paper: %s' % c[4]['s'])
    ok(c[5]['s'] == 'nodoi', 'unknown DOI and unknown title: %s' % c[5]['s'])
    ok(c[6]['s'] == 'other', 'DOI held by another agency is not called missing: %s' % c[6]['s'])
    ok(c[7]['s'] == 'err', 'registry down means could not check: %s' % c[7]['s'])
    html = pg.inner_html('#citLib')
    ok('looks unfinished' in html and 'in press' in html, '"in press" is flagged')
    ok('This DOI does not exist. Crossref has a paper' in html and 'registered, but not with Crossref' in html, 'the two DOI messages are shown')
    pg.evaluate("(()=>{const l=citGetLib();l[0].pages='1-9';citSaveLib(l);citRender()})()")
    ok('Edited since it was checked' in pg.inner_html('#citLib'), 'an edited entry says the check is out of date')
    pg.evaluate("rcRun(false)"); pg.wait_for_timeout(2500)
    ok('Edited since it was checked' not in pg.inner_html('#citLib'), 'running again rechecks the edited entry')
    pg.evaluate("toggleLang()"); pg.wait_for_timeout(300); pg.evaluate("citRender()")
    ok('अधूरा' in pg.inner_html('#citLib'), 'Hindi messages')
    bad = [e for e in errs if e[0] == 'pageerror']
    ok(not bad, 'no page errors %s' % bad[:3])
    b.close()
sys.exit(1 if fails else 0)
