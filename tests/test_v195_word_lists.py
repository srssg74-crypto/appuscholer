"""Version 195: list items pasted from Google Docs, Word Online or LibreOffice (<li><p>…</p></li>) are read by Check my argument. Before, the item and its
paragraph were both skipped, so aims, limitations and praise words inside such lists were never seen. Each item is read
once."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
def wl(items): return '<ol>' + ''.join('<li><p class="MsoListParagraph">%s</p></li>' % x for x in items) + '</ol>'
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Word';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def run(h, ids):
        J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
        return J("argCheck().filter(r=>%s.includes(r.id)).map(r=>r.id+'|'+r.q.slice(0,50))" % json.dumps(ids))
    n = J("(h=>{const d=document.createElement('div');d.innerHTML=h;return argBlocks(d).length})(%s)" % json.dumps(wl(['One.', 'Two.', 'Three.'])))
    ok(n == 3, 'three Word list items give three blocks, not zero and not six: %s' % n)
    AIMS = '<h1>Introduction</h1><h2>Objectives</h2>' + wl(['To assess the prevalence of exam anxiety among first-year medical students.', 'To compare sleep duration between hostel residents and day scholars.'])
    CONC = '<h1>Conclusion</h1><p>Exam anxiety was common: 42% of first-year medical students reached the cut-off on the scale used here. Colleges could set quiet hours and teach simple sleep habits early in the first term.</p>'
    r = run(AIMS + '<h1>Results</h1><p>Text.</p>' + CONC, ['A14'])
    ok(len(r) == 1 and 'compare sleep' in r[0], 'an aim in a Word list is checked against the conclusion: %s' % r)
    METH = '<h1>Methods</h1><p>A cross-sectional survey was done in one college. Students were invited in class. The PSQI was used.</p>'
    LIMS = '<h1>Discussion</h1><p>Text.</p><h2>Limitations</h2>' + wl(['Only one college was studied here.', 'Sleep was self-reported by students.', 'The design was cross-sectional only.'])
    r = run(METH + LIMS, ['A17'])
    ok(len(r) == 1, 'limitations in a Word list are counted: %s' % r)
    r = run('<h1>Discussion</h1>' + wl(['This holistic approach sheds light on student life.']), ['A15'])
    ok(len(r) == 1, 'a praise word inside a Word list item is seen once: %s' % r)
    r = run('<h1>Discussion</h1><blockquote><p>This holistic approach sheds light on student life.</p></blockquote>', ['A15'])
    ok(len(r) == 1, 'a quote block is still read once: %s' % r)
    # review cases
    DOCS = '<ul><li role="presentation" dir="ltr"><p role="presentation" dir="ltr"><span>This holistic approach sheds light on student life.</span></p></li></ul>'
    r = run('<h1>Discussion</h1>' + DOCS, ['A15'])
    ok(len(r) == 1, 'the Google Docs list shape is read once: %s' % r)
    NEST = '<h1>Discussion</h1><ul><li><p>The sample was drawn from two colleges.</p><ul><li><p>A comprehensive study of hostel life was done.</p></li></ul></li></ul>'
    r = run(NEST, ['A15'])
    ok(len(r) == 1, 'a nested sub-item is not read twice: %s' % r)
    r = run('<h1>Discussion</h1><ul><li><p>Sharma (2020) found more stress.</p><ul><li><p>Gupta (2019) found less sleep.</p></li></ul></li></ul><p>We saw the same.</p>', ['A3'])
    ok(r == [], 'two author-year items are not counted as three: %s' % r)
    r = run('<h1>Discussion</h1><blockquote><ol><li><p>This holistic approach sheds light on student life.</p></li></ol></blockquote>', ['A15'])
    ok(len(r) == 1, 'a list inside a quote block is read once: %s' % r)
    INTRO = '<h1>Introduction</h1><p>Exam anxiety is common in Indian medical colleges (Rao, 2019).</p><p>Little is known about hostel residents.</p><p>The objectives of this study are:</p>' + wl(['To assess the prevalence of exam anxiety.', 'To compare sleep duration between hostel residents and day scholars.']) + '<h1>Methods</h1><p>Survey.</p>'
    r = run(INTRO, ['A10', 'A1'])
    ok(r == [], 'an introduction ending on a list of objectives ends on its aim, and the aims are not unsourced claims: %s' % r)
    INTRO2 = '<h1>Introduction</h1><p>Exam anxiety is common in Indian medical colleges (Rao, 2019).</p><p>Little is known about hostel residents.</p>' + wl(['Hostels are noisy at night.', 'Day scholars travel far.']) + '<h1>Methods</h1><p>Survey.</p>'
    r = run(INTRO2, ['A10'])
    ok(len(r) == 1, 'an introduction ending on a list that is not aims still gets A10: %s' % r)
    real = [e for e in errors if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
