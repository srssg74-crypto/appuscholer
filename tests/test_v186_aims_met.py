"""Version 186: A14 in Check my argument. Each aim, objective or research question listed under its heading comes back
in the conclusion; one that does not is a "Look at this", with the words not found. Silent when there is no aims list or
no conclusion section."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
AIMS = '<h2>Objectives</h2><ol><li>To assess the prevalence of exam anxiety among first-year medical students.</li><li>To compare sleep duration between hostel residents and day scholars.</li><li>To examine the association of screen time with poor sleep quality.</li></ol>'
CONC_OK = '<h1>Summary and conclusions</h1><p>Exam anxiety was common: 42% of first-year medical students reached the cut-off. Hostel residents slept about forty minutes less than day scholars. Screen time after midnight was linked with poor sleep quality, so colleges could set quiet hours and teach sleep habits in the first term.</p>'
CONC_MISS = '<h1>Conclusion</h1><p>Exam anxiety was common: 42% of first-year medical students reached the cut-off on the scale used in this study. Screen time after midnight went with poor sleep quality. Colleges could set quiet hours and teach students simple sleep habits early in the first term.</p>'
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Aims';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def run(h):
        J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
        return J("argCheck().filter(r=>r.id==='A14').map(r=>[r.q.slice(0,40),r.det])")
    r = run('<h1>Introduction</h1>' + AIMS + '<h1>Results</h1><p>Text.</p>' + CONC_OK)
    ok(r == [], 'every aim met in the conclusion: nothing said: %s' % r)
    r = run('<h1>Introduction</h1>' + AIMS + '<h1>Results</h1><p>Text.</p>' + CONC_MISS)
    ok(len(r) == 1 and 'compare sleep duration' in r[0][0] and 'Aim 2' in r[0][1] and 'hostel' in r[0][1] and 'duration' in r[0][1], 'the aim left out of the conclusion is pointed out with its missing words: %s' % r)
    r = run('<h1>Introduction</h1>' + AIMS + '<h1>Results</h1><p>Text.</p>')
    ok(r == [], 'no conclusion section yet: nothing said')
    r = run('<h1>Introduction</h1><p>We study sleep.</p>' + CONC_MISS)
    ok(r == [], 'no aims list: nothing said')
    r = run('<h1>Introduction</h1><h2>Research questions</h2><p>RQ1. Do hostel residents sleep less than day scholars? RQ2. Is screen time linked with poor sleep quality?</p>' + CONC_MISS)
    ok(len(r) == 1 and 'RQ1' in r[0][0], 'research questions written in a paragraph are read too: %s' % r)
    r = run('<h1>Introduction</h1>' + AIMS + '<h1>Chapter 5 Summary and conclusions</h1><p>Exam anxiety was common: 42% of first-year medical students reached the cut-off. Hostel residents slept less than day scholars by about forty minutes on average. Late screen time was associated with poorer sleep quality in both groups.</p>')
    ok(r == [], 'word forms (associated/association, slept/sleep) and a numbered conclusion heading: %s' % r)
    HI = '<h1>परिचय</h1><h2>उद्देश्य</h2><ol><li>प्रथम वर्ष के छात्रों में परीक्षा चिंता का प्रसार जानना।</li><li>छात्रावास और घर से आने वाले छात्रों की नींद की तुलना करना।</li></ol><h1>निष्कर्ष</h1><p>प्रथम वर्ष के छात्रों में परीक्षा चिंता आम थी, लगभग 42% छात्र सीमा से ऊपर थे। कॉलेज पहले सत्र में शांत घंटे तय कर सकते हैं और नींद की आदतें सिखा सकते हैं, ताकि चिंता कम हो।</p>'
    r = run(HI)
    ok(len(r) == 1 and 'छात्रावास' in r[0][0], 'Hindi: the objective about hostels is pointed out: %s' % r)
    ok(len(r) == 1 and '।' not in r[0][1].split(':',1)[1].rstrip('।') and 'करना' not in r[0][1], 'Hindi missing words have no danda or study verbs: %s' % r)
    # cases from the independent review of 186: none of these may be flagged
    CONC_LONG = '<h1>Conclusion</h1><p>Depression, anxiety and stress were common among the students, and their correlates were family income, hostel stay and year of study. Higher BMI went with higher PHQ-9 scores. Female students reported more anxiety than males. Yoga lowered blood pressure in the elderly.</p>'
    NEG = {
      'subheadings under Objectives': '<h1>Materials and methods</h1><h2>Objectives</h2><ol><li>To estimate depression and anxiety among students.</li></ol><h3>Inclusion criteria</h3><ul><li>Students aged 18 to 25 years who gave consent</li></ul><h3>Exclusion criteria</h3><ul><li>Students on psychiatric treatment in the last year</li></ul>' + CONC_LONG,
      'Hypothesis testing heading': '<h1>Introduction</h1><p>We studied anxiety.</p><h2>Hypothesis testing</h2><p>Chi-square test was used for categorical variables.</p><h2>Objective assessment of sleep</h2><p>Polysomnography records brain waves all night.</p>' + CONC_LONG,
      'synopsis objectives first': '<h1>Synopsis</h1><h2>Objectives</h2><ol><li>To study yoga and blood pressure in elderly hypertensives of old-age homes.</li></ol><h1>Introduction</h1><h2>Objectives</h2><ol><li>To estimate depression and anxiety among students.</li></ol>' + CONC_LONG,
      'abbreviations': '<h2>Objectives</h2><ol><li>To correlate BMI with PHQ-9 scores.</li></ol>' + CONC_LONG,
      'null hypothesis': '<h2>Hypotheses</h2><p>Ho1: There is no significant difference in anxiety scores between male and female students.</p>' + CONC_LONG,
      'long MD objective': '<h2>Objectives</h2><ol><li>To estimate the prevalence and socio-demographic correlates of depression, anxiety and stress using DASS-21 among undergraduate medical students of a government medical college in Jaipur, Rajasthan.</li></ol>' + CONC_LONG,
      'stopword with full stop': '<h2>Objectives</h2><ol><li>To assess anxiety and its relationship.</li><li>To estimate depression among students.</li></ol>' + CONC_LONG,
      'To achieve these aims': '<h2>Aims and objectives</h2><p>To achieve these aims, the following objectives were framed.</p><ol><li>To estimate depression and anxiety among students.</li></ol>' + CONC_LONG,
      'nested list': '<h2>Objectives</h2><ol><li>General objective: mental health of students<ol><li>To estimate depression and anxiety.</li><li>To find the correlates of stress.</li></ol></li></ol>' + CONC_LONG}
    bad = {k: run(v) for k, v in NEG.items()}
    bad = {k: v for k, v in bad.items() if v}
    ok(not bad, 'realistic theses: no false aims: %s' % bad)
    r = run('<h2>Objectives</h2><p>1. To assess anxiety among students. 2. To compare sleep duration between hostel residents and day scholars.</p>' + CONC_MISS)
    ok(len(r) == 1 and 'Aim 2' in r[0][1], 'numbered aims in a paragraph are numbered right: %s' % r)
    J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps('<h1>Introduction</h1>' + AIMS + CONC_MISS))
    J("argOpen()"); pg.wait_for_timeout(300)
    t = J("document.getElementById('argOut').innerText")
    ok('An aim the conclusion does not answer' in t, 'the finding shows in Check my argument')
    real = [e for e in errors if 'favicon' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
