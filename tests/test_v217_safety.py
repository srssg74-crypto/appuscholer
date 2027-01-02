"""Version 217: only web links open, the offline cache stores paths only, the participant form warns and caps size."""
import base64, json, sys, zlib
import harness
from playwright.sync_api import sync_playwright
fails, errs = [], []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
def link(obj):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = b'z' + c.compress(json.dumps(obj).encode()) + c.flush()
    return base64.urlsafe_b64encode(raw).decode().rstrip('=')
sw = open('sw.js', encoding='utf-8').read()
ok('url.search ? url.origin + url.pathname : req' in sw, 'offline cache saves a page under its path, not its query')
with sync_playwright() as p:
    b, pg = harness.new_page(p, errs, {'width': 390, 'height': 844})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J = pg.evaluate
    for bad in ['javascript:alert(1)', 'JavaScript:alert(1)', 'data:text/html,x', 'vbscript:x', ' javascript:alert(1)']:
        ok(J("u=>doiUrl({url:u})", bad) == '', f'not opened: {bad.strip()[:20]}')
    ok(J("()=>doiUrl({url:'https://example.org/a'})") == 'https://example.org/a', 'an ordinary link still opens')
    ok(J("()=>doiUrl({url:'www.example.org/a'})") == 'https://www.example.org/a', 'a www address gets https')
    ok(J("()=>doiUrl({doi:'10.1000/xyz'})") == 'https://doi.org/10.1000/xyz', 'a DOI is unchanged')
    J("()=>{const o=tpGet();o.dept='javascript:alert(1)';tpSet(o);const d=document.createElement('div');d.id='tpPeople';document.body.prepend(d);tpPeopleRender()}")
    bad_links = J("()=>[...document.querySelectorAll('a')].filter(a=>a.id!=='citBookmarklet'&&/^javascript:/i.test(a.getAttribute('href')||'')).map(a=>a.outerHTML.slice(0,160))")
    ok(not bad_links, f'{bad_links} a restored department link that is not a web address is not shown')
    base = harness.BASE.replace('index.html', 'form.html')
    f = {'v': 1, 'sid': 't', 't': 'Study', 'n': 'Consent text', 'q': []}
    pg.goto(base + '#f=' + link(f)); pg.wait_for_timeout(700)
    ok('not Appuscholar. Never type a password' in pg.inner_text('#app'), 'the form says who made it and warns about passwords')
    pg.reload(); pg.wait_for_timeout(200)
    pg.goto(base + '?again=1' + '#x')
    pg.goto(base + '?big=1#f=' + link(dict(f, n='x' * 3000000))); pg.wait_for_timeout(1200)
    ok('Never type a password' not in pg.inner_text('#app'), 'an oversized link is refused')
    b.close()
ok(not [e for e in errs if 'too big' not in e], f'no page errors {errs[:3]}')
print('FAILURES:', len(fails)); sys.exit(1 if fails else 0)
