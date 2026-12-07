"""5 Dec 2026 (Dr Sharma): the old paste-an-access-code window is removed. A first-time visitor sees one
window that leads to email sign-in or account creation with an invite code. A signed access code already
saved in the browser still opens the app until it expires. Runs WITHOUT the harness's test code, as a real
first-time student would, except for the case of an existing saved code."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

ROOT = harness.BASE.rsplit('/', 1)[0] + '/'

def fresh(p, init=None, lang=None):
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    harness.prepare(ctx)
    if lang: ctx.add_init_script("try{localStorage.setItem('appu_lang','%s')}catch(e){}" % lang)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    return b, pg, errs

gate = "document.getElementById('loginDlg').open"
with sync_playwright() as p:
    b, pg, errs = fresh(p)
    pg.goto(ROOT + 'index.html'); pg.wait_for_timeout(2500)
    ok(pg.evaluate(gate), 'a first-time visitor sees the sign-in window')
    ok(pg.evaluate("!document.getElementById('loginInput')&&!document.getElementById('loginSubmit')"), 'no access-code box and no Unlock button')
    ok(pg.evaluate("typeof openRequestCode==='undefined'"), 'the request-an-access-code mail link is gone')
    txt = pg.evaluate("document.getElementById('loginDlg').innerText")
    ok('access code' not in txt.lower(), 'the window never mentions an access code')
    ok('invite code' in txt.lower(), 'the window says where the invite code goes')
    btn = pg.evaluate("(()=>{const x=document.getElementById('acctOpenBtn');return x&&x.offsetParent!==null&&x.closest('#loginDlg')!==null})()")
    ok(btn, 'one visible Sign in or create account button')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    ok(pg.evaluate(gate), 'Escape does not close the window')
    pg.click('#acctOpenBtn'); pg.wait_for_timeout(800)
    ok(pg.evaluate("document.getElementById('acctDlg').open&&/auth\\.html/.test(document.getElementById('acctFrame').getAttribute('src')||'')"), 'the button opens the account page')
    faq = pg.evaluate("I18N.en.faq_q_code+' '+I18N.en.faq_a_code")
    ok('invite code' in faq and 'dot in the middle' not in faq, 'help answer is about the invite code')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()

    b, pg, errs = fresh(p, lang='hi')
    pg.goto(ROOT + 'index.html'); pg.wait_for_timeout(2500)
    txt = pg.evaluate("document.getElementById('loginDlg').innerText")
    ok('invite code' in txt and 'account बनाएँ' in txt and 'एक्सेस कोड' not in txt, 'Hindi window reads right')
    ok(pg.evaluate("Object.keys(I18N.en).filter(k=>k.startsWith('login_')).every(k=>k in I18N.hi)"), 'every login_ text has a Hindi version')
    b.close()

    # A browser that already holds a signed access code still gets in (the harness fakes the signature check).
    b, pg, errs = fresh(p, init=harness.GATE_BYPASS)
    pg.goto(ROOT + 'index.html'); pg.wait_for_timeout(2500)
    ok(not pg.evaluate(gate), 'a saved access code still opens the app')
    b.close()

    # A saved code that has expired: the window asks for an account, in plain words.
    EXPIRED = harness.GATE_BYPASS.replace("2030-01-01", "2020-01-01")
    b, pg, errs = fresh(p, init=EXPIRED)
    pg.goto(ROOT + 'index.html'); pg.wait_for_timeout(2500)
    ok(pg.evaluate(gate), 'an expired saved code shows the sign-in window')
    ok('sign in with an account' in pg.evaluate("document.getElementById('loginMsg').textContent").lower(), 'it says the old code has ended')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
sys.exit(1 if fails else 0)
