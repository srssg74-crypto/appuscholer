"""Version 221: a browser too old for the app shows a calm notice (English and Hindi) that works even when the main
page cannot run, can be set aside for the session, and is silent on a current browser."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
src = open(os.path.join(ROOT, 'oldbrowser.js'), encoding='utf-8').read()
ok('fetch(' not in src and 'XMLHttpRequest' not in src and 'sendBeacon' not in src, 'the notice file makes no network call')
ok('=>' not in src and 'const ' not in src and 'let ' not in src and '`' not in src and '?.' not in src, 'the notice file uses only old JavaScript, so an old browser can read it')
ok("./oldbrowser.js" in open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read(), 'the service worker keeps the notice file for offline use')
for p in ['index.html', 'form.html']:
    t = open(os.path.join(ROOT, p), encoding='utf-8').read()
    i = t.find('<script src="oldbrowser.js"></script>'); j = t.find('<script', i + 10)
    ok(i > 0 and t.find('<script') == i, p + ': the notice loads before every other script')

def ctx_for(p, ua=None, init=None):
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 400, 'height': 800}, service_workers='block', **({'user_agent': ua} if ua else {}))
    harness.prepare(c); c.add_init_script(harness.GATE_BYPASS)
    if init: c.add_init_script(init)
    return b, c, c.new_page()

BASE = harness.BASE.rsplit('/', 1)[0] + '/'
with sync_playwright() as p:
    # current browser: silent
    b, c, pg = ctx_for(p); pg.goto(BASE + 'index.html'); pg.wait_for_timeout(1500)
    ok(pg.evaluate("window.__appuOldBrowser.length") == 0 and pg.locator('#appuOldBrowser').count() == 0, 'a current browser sees no notice')
    b.close()
    # an old browser: a feature is missing
    b, c, pg = ctx_for(p, init="delete String.prototype.replaceAll")
    pg.goto(BASE + 'index.html'); pg.wait_for_timeout(1500)
    ok(pg.locator('#appuOldBrowser').count() == 1, 'a browser without a feature the app needs sees the notice')
    txt = pg.locator('#appuOldBrowser').inner_text()
    ok('out of date' in txt and 'पुराना' in txt and 'saved work stays on this device' in txt, 'the notice says so in English and Hindi, and that saved work stays')
    ok(pg.evaluate("window.__appuOldBrowser").count('replaceAll') == 1, 'the notice knows which feature is missing')
    pg.locator('#appuOldBrowser button').click(); pg.wait_for_timeout(200)
    ok(pg.locator('#appuOldBrowser').count() == 0, '"Continue anyway" sets the notice aside')
    pg.reload(); pg.wait_for_timeout(1200)
    ok(pg.locator('#appuOldBrowser').count() == 0, 'it stays away for the rest of the session')
    pg2 = c.new_page(); pg2.goto(BASE + 'index.html'); pg2.wait_for_timeout(1200)
    ok(pg2.locator('#appuOldBrowser').count() == 1, 'a new session shows it again')
    b.close()
    # the notice works even when the main page cannot run
    b, c, pg = ctx_for(p, init="delete String.prototype.replaceAll")
    pg.route('**/index.html', lambda r: r.fulfill(response=r.fetch(), body=r.fetch().text().replace('const APP_VERSION=221;', 'const APP_VERSION=221;)))(((')))
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_timeout(1500)
    ok(len(errs) > 0, 'setup: the main page really failed to run (%d errors)' % len(errs))
    ok(pg.locator('#appuOldBrowser').count() == 1, 'the notice still appears when the main page cannot run')
    b.close()
    # Firefox before 105 cannot run click handlers once the edge script is on
    for ver, want in [('100', 1), ('104', 1), ('105', 0), ('128', 0)]:
        b, c, pg = ctx_for(p, ua='Mozilla/5.0 (X11; Linux x86_64; rv:%s.0) Gecko/20100101 Firefox/%s.0' % (ver, ver))
        pg.goto(BASE + 'index.html'); pg.wait_for_timeout(1200)
        ok(pg.locator('#appuOldBrowser').count() == want, 'Firefox %s: notice %s' % (ver, 'shown' if want else 'not shown'))
        b.close()
    # the participant form
    b, c, pg = ctx_for(p, init="delete String.prototype.replaceAll")
    pg.goto(BASE + 'form.html'); pg.wait_for_timeout(1200)
    ok(pg.locator('#appuOldBrowser').count() == 1, 'the participant form shows the notice too')
    b.close()
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
