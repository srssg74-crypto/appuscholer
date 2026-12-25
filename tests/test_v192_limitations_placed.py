"""Version 192: A17 in Check my argument. When the Methods say nothing about limits and three or more limitations are
listed later (a Limitations heading, or limitation sentences in the Discussion), one "Look at this" suggests naming
method-born limits in the Methods beside what was done about them. Silent otherwise."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
METH = '<h1>Methods</h1><p>A cross-sectional survey was done in one medical college in Jaipur. First-year students were invited in class. The PSQI and a sleep diary were filled in during the second week of term. Data were analysed with t tests.</p>'
METH_LIM = '<h1>Methods</h1><p>A cross-sectional survey was done in one medical college in Jaipur. First-year students were invited in class. To reduce recall bias, students kept a sleep diary for seven nights. Data were analysed with t tests.</p>'
LIMS = '<h2>Limitations</h2><ul><li>Only one college was studied, so results may not apply elsewhere.</li><li>Sleep was self-reported by the students.</li><li>The design cannot show cause and effect.</li></ul>'
LIMS2 = '<h2>Limitations</h2><ul><li>Only one college was studied, so results may not apply elsewhere.</li><li>Sleep was self-reported.</li></ul>'
DISC = '<h1>Discussion</h1><p>Hostel residents slept less. %s</p>'
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Limits';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def run(h):
        J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
        return J("argCheck().filter(r=>r.id==='A17').map(r=>[r.q,r.det,r.kind])")
    r = run('<h1>Introduction</h1><p>Sleep matters.</p>' + METH + '<h1>Results</h1><p>Numbers.</p>' + DISC % 'It fits earlier work.' + LIMS)
    ok(len(r) == 1 and r[0][0] == 'Limitations' and '3 limitations' in r[0][1] and r[0][2] == 'L', 'three limitations at the end, none in Methods: one Look at this: %s' % r)
    r = run(METH_LIM + DISC % 'It fits earlier work.' + LIMS)
    ok(r == [], 'Methods already say what was done about a limit: nothing said')
    r = run(METH + DISC % 'It fits earlier work.' + LIMS2)
    ok(r == [], 'only two limitations: nothing said')
    r = run(METH + DISC % 'A limitation is the single college. Another limitation is self-report. A third limitation is the cross-sectional design.')
    ok(len(r) == 1 and '3 limitations' in r[0][1], 'limitation sentences in the Discussion count when there is no heading: %s' % r)
    r = run('<h1>Introduction</h1><p>x.</p>' + DISC % 'fine.' + LIMS)
    ok(r == [], 'no Methods section: nothing said')
    r = run('<h1>Methods</h1><p>Survey.</p>' + LIMS)
    ok(r == [], 'Methods too short to judge: nothing said')
    r = run('<h1>Abstract</h1><h2>Methods</h2><p>One college. Students invited. PSQI used. t tests.</p><h2>Limitations</h2><p>One college only was studied here. Sleep was self-reported by all students. The design is cross-sectional in nature.</p>')
    ok(r == [], 'a structured abstract is skipped')
    r = run('<h1>2. Materials and methods</h1><h2>2.1 Design</h2><p>A cross-sectional survey was done in one college.</p><h2>2.2 Tools</h2><p>The PSQI was used. A sleep diary was kept. Data were analysed with t tests.</p><h1>4. Discussion</h1><p>Text.</p><h2>4.1 Limitations of the study</h2>' + LIMS.replace('<h2>Limitations</h2>', ''))
    ok(len(r) == 1, 'numbered headings and subsections of Methods: %s' % r)
    HI = '<h1>शोध पद्धति</h1><p>जयपुर के एक medical college में cross-sectional survey किया गया। प्रथम वर्ष के छात्रों को कक्षा में बुलाया गया। PSQI भरवाया गया। t test से विश्लेषण हुआ।</p><h1>चर्चा</h1><p>छात्रावास के छात्र कम सोए।</p><h2>अध्ययन की सीमाएँ</h2><ol><li>केवल एक college का अध्ययन हुआ।</li><li>नींद की जानकारी छात्रों ने ख़ुद दी।</li><li>यह design कारण और असर नहीं दिखा सकता।</li></ol>'
    r = run(HI)
    ok(len(r) == 1 and 'सीमाएँ' in r[0][0], 'Hindi headings: %s' % r)
    J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
    r = J("argCheck().filter(r=>r.id==='A17').map(r=>r.name+'|'+r.det)")
    ok(len(r) == 1 and 'अंत में' in r[0], 'Hindi wording: %s' % r)
    real = [e for e in errors if 'favicon' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
