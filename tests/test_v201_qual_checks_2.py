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
    # review cases
    r = run('<h1>Review</h1><p>A grounded theory study from Kerala found that stigma delayed help-seeking (Rao, 2019). Using a grounded theory approach, Iyer et al. (2021) built a model of resilience. Framework analysis was used by Sharma et al. (2020) to study ASHA workers.</p>' + M % 'A qualitative descriptive design was used, with reflexive thematic analysis.')
    ok(r == [], 'review sentences about other studies are left alone: %s' % r)
    r = run('<h1>Methods</h1><p>A cross-sectional survey of 300 students was done.</p><h1>Review</h1><p>A grounded theory study from Kerala found that stigma delayed help-seeking (Rao, 2019).</p>')
    ok(r == [], 'a survey thesis citing a grounded theory study is not touched: %s' % r)
    r = run(M % 'The grounded theory approach was developed by Glaser and Strauss (1967) to build theory from data. This study used interpretative phenomenological analysis.')
    ok('A24' not in r, 'a textbook sentence about grounded theory is left alone: %s' % r)
    r = run(M % 'A qualitative descriptive design was used. Future studies could adopt a grounded theory approach.')
    ok('A24' not in r, 'a future-studies sentence is left alone: %s' % r)
    r = run(M % 'We used grounded theory techniques of open, axial and selective coding, with memo writing. Codes were constantly compared across transcripts.')
    ok('A24' not in r, 'partial grounded theory explained: nothing: %s' % r)
    r = run(M % 'A qualitative descriptive design was used. The conceptual framework analysis was done to choose the domains of the interview guide.')
    ok('A25' not in r, '"conceptual framework analysis" is not framework analysis: %s' % r)
    r = run(M % 'Data का विश्लेषण framework analysis approach से किया गया। प्रतिभागियों और विषयों की एक मैट्रिक्स तालिका बनाई गई।')
    ok('A25' not in r, 'a Hindi description of the matrix counts: %s' % r)
    for t in ['Interview method was used as the research design.', 'Research design: in-depth interviews with 12 mothers.', 'The research design was FGD with ASHA workers.']:
        r = run(M % t)
        ok('A23' in r, 'common phrasing caught: %s -> %s' % (t, r))
    r = run(M % 'A qualitative description design (Sandelowski, 2000) was used. The design was semi-structured interviews.')
    ok('A23' not in r, '"qualitative description" counts as a design: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'qualitative'});studySet(o)})()")
    r = run(M % 'The study design was semi-structured interviews with twelve nurses.')
    ok('A23' in r, 'runs when the plan says qualitative: %s' % r)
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
