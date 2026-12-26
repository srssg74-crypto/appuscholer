"""Version 200: three more qualitative checks in Check my argument. A23: interviews or focus groups named as the study
design with no design named anywhere. A24: grounded theory used with no theoretical sampling or constant comparison.
A25: framework analysis used with no matrix or charting. Negated sentences and other studies are left alone."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
IDS = ['A23', 'A24', 'A25']
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Q2';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def run(h):
        J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
        return J("argCheck().filter(r=>%s.includes(r.id)).map(r=>r.id)" % json.dumps(IDS))
    M = '<h1>Methods</h1><p>This qualitative study took place in two colleges in Jaipur. %s</p>'
    r = run(M % 'The study design was semi-structured interviews with twelve nurses.')
    ok(r == ['A23'], 'interviews named as the design: A23: %s' % r)
    r = run(M % 'A qualitative descriptive design was used. Data were collected through semi-structured interviews; the study design was interviews at the bedside.')
    ok('A23' not in r, 'a design named anywhere: nothing: %s' % r)
    r = run(M % 'This study used a constructivist grounded theory approach with fourteen interviews.')
    ok(r == ['A24'], 'grounded theory with no theoretical sampling: A24: %s' % r)
    r = run(M % 'This study used a constructivist grounded theory approach. Later participants were chosen by theoretical sampling.')
    ok('A24' not in r, 'theoretical sampling named: nothing: %s' % r)
    r = run(M % 'Data were analysed using framework analysis.')
    ok('A25' in r, 'framework analysis with no matrix: A25: %s' % r)
    r = run(M % 'Data were analysed using framework analysis; a matrix of participants by themes was revised twice.')
    ok('A25' not in r, 'framework analysis with its matrix: nothing: %s' % r)
    r = run(M % 'We did not use grounded theory, because the aim was descriptive. A qualitative descriptive design was used.')
    ok(r == [], 'grounded theory turned down: nothing: %s' % r)
    r = run('<h1>Review of literature</h1><p>Rao (2019) used a grounded theory approach with nurses (Rao, 2019).</p>' + M % 'A qualitative descriptive design was used with thematic analysis (Braun & Clarke, 2006).')
    ok(r == [], 'another study using grounded theory: nothing: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'survey'});studySet(o)})()")
    r = run(M % 'The study design was semi-structured interviews with twelve nurses.')
    ok(r == [], 'a study planned as a survey is not touched: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:''});studySet(o)})()")
    J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
    run(M % 'Data were analysed using framework analysis.')
    hi = J("argCheck().filter(r=>r.id==='A25').map(r=>r.name+'|'+r.msg)")
    ok(len(hi) == 1 and 'Matrix' in hi[0], 'Hindi wording: %s' % hi)
    real = [e for e in errors if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
