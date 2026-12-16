"""Version 157: the introduction's three moves as a map in Check my argument; the two ICMR questions in the
approvals checker (power over participants, 6.9; distress and the limits of confidentiality, 2.3.2 and Box 9.1);
the Focus button no longer covered by the document's More menu at tablet width."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
def setdoc(J, html):
    J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(html))
def bands(J):
    return J("[...document.querySelectorAll('#argOut .pmap-band')].map(b=>b.className.match(/pm-(\\w+)/)[1])")

with sync_playwright() as p:
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 820}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1800)
    setdoc(J, '<h2>Introduction</h2><p>Exam anxiety is common among first-year students (Sharma, 2021).</p><p>Sleep affects mood in young adults (Walker, 2022).</p>')
    J("argOpen()"); pg.wait_for_timeout(200)
    ok(bands(J) == ['done', 'now', 'next'], 'known found, gap is the current step, aim waits: %s' % bands(J))
    ok('Without a gap' in J("document.querySelector('#argOut .pmap-why').innerText"), 'map says why the gap comes next')
    setdoc(J, '<h2>Introduction</h2><p>Exam anxiety is common among first-year students (Sharma, 2021).</p><p>However, little is known about sleep and exam anxiety in Indian undergraduates.</p><p>The aim of this study is to examine sleep and exam anxiety.</p>')
    J("argRun()")
    ok(bands(J) == ['done', 'done', 'done'], 'all three moves found')
    ok('polish this part last' in J("document.querySelector('#argOut .pmap-why').innerText"), 'complete introduction: first-impression reminder')
    setdoc(J, '<h2>Results</h2><p>Scores were higher in group A.</p>')
    J("argRun()")
    ok(J("document.querySelector('#argOut .pmap')") is None, 'no map when the document has no introduction')
    J("LS.set('appu_lang','hi')"); setdoc(J, '<h2>Introduction</h2><p>Exam anxiety is common (Sharma, 2021).</p><p>More text here about students (Rao, 2020).</p>'); J("argRun()")
    ok('जो अभी पता नहीं' in J("document.querySelector('#argOut .pmap').innerText"), 'Hindi map')
    J("LS.set('appu_lang','en')")
    J("document.getElementById('argDlg').close()")
    # ICMR questions
    J("document.getElementById('regDlg').showModal();regRender()")
    J("document.getElementById('regPower').checked=true;document.getElementById('regSens').checked=true;regCompute()")
    t = J("document.getElementById('regResult').innerText")
    ok('section 6.9' in t and 'someone else takes consent' in t, 'power over participants: ICMR 6.9 and ways to avoid pressure')
    ok('Tele-MANAS, 14416' in t and 'where confidentiality ends' in t and 'Box 9.1' in t, 'distress plan and limits of confidentiality')
    J("document.getElementById('regDlg').close();document.getElementById('regPower').checked=false;regRender()")
    ok(J("document.getElementById('regPower').checked") is True, 'the answers are saved with the study')
    b.close()
    real = [e for e in errors if 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    # Focus button not covered
    for w in [1100, 1180, 1280, 1366]:
        b, pg = new_page(p, [], {'width': w, 'height': 820}); pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(300)
        hit = pg.evaluate("(()=>{const r=document.getElementById('focusBtn').getBoundingClientRect();const e=document.elementFromPoint(r.right-3,r.top+r.height/2);return !!e&&(e.id==='focusBtn'||!!e.closest('#focusBtn'))})()")
        ok(hit, 'Focus button not covered at %d px' % w)
        b.close()
print('\n%d failures' % len(fails)); sys.exit(1 if fails else 0)
