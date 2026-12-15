"""Version 154: the kit link (?kit=1) no longer skips the sign-in. A first-time student who opens it meets the same
gate as everyone else; an old saved pass is cleared; the kit page links to the plain address. Runs WITHOUT the
harness's test code, as a real first-time student would."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

ROOT = harness.BASE.rsplit('/', 1)[0] + '/'

def fresh(p):
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    harness.prepare(ctx)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    return b, pg, errs

gate = "document.getElementById('loginDlg').open"
with sync_playwright() as p:
    b, pg, errs = fresh(p)
    pg.goto(ROOT + 'index.html?kit=1'); pg.wait_for_timeout(2500)
    ok(pg.evaluate(gate), 'the kit link still meets the sign-in window')
    ok(pg.evaluate("document.getElementById('licenseBadge').textContent") != 'Test version', 'no Test version badge')
    ok('kit=1' not in pg.url, 'the kit marker is removed from the address bar')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()

    b, pg, errs = fresh(p)
    pg.add_init_script("try{localStorage.setItem('appu_kitpass','1')}catch(e){}")
    pg.goto(ROOT + 'index.html'); pg.wait_for_timeout(2500)
    ok(pg.evaluate(gate), 'an old saved kit pass no longer skips the sign-in window')
    ok(pg.evaluate("localStorage.getItem('appu_kitpass')") in (None, ''), 'and it is cleared')
    b.close()

    b, pg, errs = fresh(p)
    pg.goto(ROOT + 'kit.html'); pg.wait_for_timeout(800)
    ok(pg.evaluate("/const APP='https:\\/\\/app\\.appuscholar\\.com\\/'/.test(document.documentElement.innerHTML)"), 'kit buttons point at the plain address')
    b.close()
sys.exit(1 if fails else 0)
