"""Version 219: while participant data is open, selecting text and pressing 'find papers' sends nothing to OpenAlex;
on an ordinary document it still does."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    errs = []; b, pg = harness.new_page(p, errs); pg.set_default_timeout(20000)
    calls = []
    pg.route('https://api.openalex.org/**', lambda r: (calls.append(r.request.url), r.fulfill(status=200, content_type='application/json', body='{"results":[]}')))
    pg.goto(harness.BASE); pg.wait_for_timeout(1800)
    pg.evaluate("window.confirm=()=>true")
    pg.evaluate("""(()=>{const mk=(id,t,b)=>({id:id,title:t,body:b,updated:Date.now()});
      docsSet([mk('dI','Interview 7','<p>She said the nights are long and the worry stays.</p>'),mk('dN','My chapter','<p>Sleep and anxiety in students.</p>')]);
      docSetCurrent('dI');docRenderList();setEditorHTML(docsGet()[0].body);window.selText2=()=> 'Smith (2020) found that sleep loss raises anxiety in students'})()""")
    pg.evaluate("ptdToggle()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("ptdIsOn()"), 'the interview is marked as participant data')
    pg.evaluate("selFind()"); pg.wait_for_timeout(1500)
    ok(len(calls) == 0, 'no search left the page while participant data was open (%d calls)' % len(calls))
    pg.evaluate("ptdToggle();docSetCurrent('dN');setEditorHTML(docsGet()[1].body)"); pg.wait_for_timeout(300)
    ok(not pg.evaluate("ptdIsOn()"), 'the ordinary chapter is not participant data')
    pg.evaluate("selFind()"); pg.wait_for_timeout(2500)
    ok(len(calls) > 0, 'on an ordinary document the same button still searches (%d calls)' % len(calls))
    b.close()
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
