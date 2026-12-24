"""Version 179: "Do what you said" in Check my argument. A12: a promised count ("three reasons", "four factors",
"तीन कारण") that a list, numbered points, a colon list or First/Second/Third does not match. A13: "see Chapter 5" or
"section 3.2" when the document has numbered headings of that chapter but not that one. Nothing is flagged when
the count is unclear or the document has no numbered headings."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
SEED = r"""(()=>{window.confirm=()=>true;
  openSaveAsProject();document.getElementById('sapName').value='Do what you said';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}
  const o=studyGet();o.idea={topic:'Sleep duration and exam anxiety among first-year undergraduates'};
  o.design={type:'correlational',n:'120',vars:[{name:'Sleep duration',role:'predictor'},{name:'Exam anxiety',role:'outcome'}]};studySet(o)})()"""
def setdoc(J, html):
    J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(html))
def a(J, ids=('A12','A13')):
    return J("argCheck().filter(r=>%s.indexOf(r.id)>=0).map(r=>[r.id,r.q.slice(0,50),r.det])" % json.dumps(list(ids)))
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J(SEED); pg.wait_for_timeout(300)
    # colon list
    setdoc(J, '<p>Exam anxiety has four factors: sleep, diet and exercise.</p>')
    r = a(J); ok(len(r) == 1 and r[0][0] == 'A12' and 'Promised: 4. Counted: 3.' in r[0][2], 'a colon list with fewer items is flagged: %s' % r)
    setdoc(J, '<p>Exam anxiety has three factors: sleep, diet and exercise.</p>'); ok(a(J) == [], 'a colon list that matches is not flagged')
    # a list after the paragraph
    setdoc(J, '<p>We give three reasons for this study:</p><ul><li>Anxiety is common.</li><li>Sleep is short.</li></ul>')
    r = a(J); ok(len(r) == 1 and 'Counted: 2' in r[0][2], 'a list after the sentence is counted: %s' % r)
    setdoc(J, '<p>We give two reasons for this study:</p><ol><li>Anxiety is common.</li><li>Sleep is short.</li></ol>'); ok(a(J) == [], 'a matching list is not flagged')
    # First / Second / Finally across paragraphs
    setdoc(J, '<p>There are three reasons to study sleep in students.</p><p>First, sleep is often short in hostels.</p><p>Second, exams come in clusters.</p><p>Third, anxiety peaks in the first year.</p><p>Finally, little Indian data exist.</p>')
    r = a(J); ok(len(r) == 1 and 'Counted: 4' in r[0][2], 'First/Second/Third/Finally counted across paragraphs: %s' % r)
    setdoc(J, '<p>There are three reasons to study sleep in students.</p><p>First, sleep is often short in hostels.</p><p>Second, exams come in clusters.</p><p>Finally, little Indian data exist.</p>')
    ok(a(J) == [], 'First, Second, Finally makes three')
    # numbered points in the sentence
    setdoc(J, '<p>The study has two aims: (1) to measure sleep, (2) to measure anxiety, and (3) to relate them.</p>')
    r = a(J); ok(len(r) == 1 and 'Counted: 3' in r[0][2], 'numbered points (1) (2) (3) counted: %s' % r)
    # Hindi
    setdoc(J, '<p>इस अध्ययन के तीन कारण हैं।</p><p>पहला, छात्रों की नींद कम है।</p><p>दूसरा, परीक्षा पास-पास होती हैं।</p>')
    r = a(J); ok(len(r) == 1 and 'Counted: 2' in r[0][2] or (len(r) == 1 and 'गिने गए: 2' in r[0][2]), 'Hindi count with पहला/दूसरा: %s' % r)
    # nothing to count, or unrelated "first"
    setdoc(J, '<p>We compared two groups of first-year students (n = 60 each).</p><p>The first author coded the data. Second-year students were not included.</p>')
    ok(a(J) == [], 'no flag when the count is unclear; "first-year", "the first author", "Second-year" are not ordinals')
    setdoc(J, '<p>Earlier work named three factors (Sharma, 2019: sleep, diet).</p>'); ok(a(J) == [], 'a cited sentence is not checked')
    # cross-references
    THESIS = '<h1>Chapter 1 Introduction</h1><h2>1.1 Background</h2><p>%s</p><h1>Chapter 2 Method</h1><h2>2.1 Sample</h2><h2>2.2 Tools</h2><p>Text.</p><h1>Chapter 3 Results</h1><p>Text.</p><h1>Chapter 4 Summary and conclusions</h1><p>Text.</p>'
    setdoc(J, THESIS % 'The tools are described in Chapter 5, and the sample in section 2.3.')
    r = a(J); ok([x[0] for x in r] == ['A13'] and 'no Chapter 5' in r[0][2], 'a missing chapter is pointed out once per sentence: %s' % r)
    setdoc(J, THESIS % 'The sample is in section 2.3.')
    r = a(J); ok(len(r) == 1 and 'no section 2.3' in r[0][2], 'a missing section of a chapter that is here: %s' % r)
    setdoc(J, THESIS % 'See Chapter 2 and section 2.2 for the tools; Chapter III gives the results.')
    ok(a(J) == [], 'chapters and sections that exist, including Roman numerals, are not flagged')
    setdoc(J, THESIS % 'Section 4.2 of the manual lists the norms.')
    ok(a(J) == [], 'a section of a chapter not in this document is not judged')
    setdoc(J, '<h2>Introduction</h2><p>Details are in Chapter 4 and section 3.2.</p>')
    ok(a(J) == [], 'a single chapter with no numbered headings is not judged')
    setdoc(J, '<h2>1. Introduction</h2><p>Details are in Chapter 4.</p><h2>2. Method</h2><p>Text.</p><h2>3. Conclusion</h2><p>Text.</p>')
    r = a(J); ok(len(r) == 1 and 'no Chapter 4' in r[0][2], 'numbered top headings count as chapters: %s' % r)
    # review of 179: sentences from real theses that must not be flagged
    NEG = [
      '<p>The study has two objectives: to assess the prevalence of anxiety and depression among medical students, and to find its correlates.</p>',
      '<p>Participants formed two groups: those who slept less than 6 hours, and those who slept 6 hours or more.</p>',
      '<p>BMI was put in three categories: normal (18.5 to 24.9), overweight (25 to 29.9) and obese (30 or more).</p>',
      '<p>The questionnaire has three parts: demographics (age, sex, class), sleep and anxiety.</p>',
      '<p>दो उद्देश्य हैं: नींद और चिंता को मापना, और उनके संबंध को देखना।</p>',
      '<p>Participants were divided into two groups.</p><p>The procedure had three stages. First, consent. Second, the scale. Third, the interview.</p>',
      '<p>We give two reasons. First, sleep is short. Second, exams cluster.</p><p>Data came from two colleges.</p><p>Finally, the data were entered in SPSS.</p>',
      '<p>इस अध्ययन के दो कारण हैं।</p><p>पहली बार भारत में यह देखा गया।</p><p>दूसरी ओर, कम आँकड़े हैं।</p><p>पहला, नींद कम है।</p><p>दूसरा, परीक्षा पास-पास हैं।</p>',
      '<p>The three groups differed in anxiety, χ2(2) = 8.1, p = .02, and in sleep, χ2(2) = 6.3, p = .04.</p>',
      '<p>Two groups are shown in Figure 3(a), 3(b) and 3(c).</p>',
      '<p>Scores rose by 2.5 points: (a) at week 2 and (b) at week 4.</p>',
      '<p>Students came from 12 groups: hostel boys, hostel girls, day scholars and others.</p>']
    bad = []
    for h in NEG:
        setdoc(J, h); r = a(J, ('A12',))
        if r: bad.append((h[:60], r))
    ok(not bad, 'ordinary thesis sentences are not flagged: %s' % bad)
    setdoc(J, '<p>Two groups were compared. The study tested three hypotheses: (1) sleep, (2) anxiety and (3) both.</p>')
    ok(a(J, ('A12',)) == [], 'numbered points belong to their own promise, not an earlier one')
    T2 = '<h1>Chapter 1 Introduction</h1><h2>1.1 Aim</h2><p>%s</p><h1>Chapter 2 Method</h1><h2>2.1 Sample</h2><h2>2.4 Consent</h2><p>Text.</p><h1>Chapter 3 Results</h1><p>Text.</p><h1>Chapter 4 Conclusion</h1><p>Text.</p>'
    bad = []
    for x in ['Chapter V of the Mental Healthcare Act, 2017 lists the rights of patients.', 'ICD-10 Chapter 5 covers mental and behavioural disorders.', 'As per section 2.3 of the ICMR guidelines, consent was taken.', 'This chapter in short sets out the aim.']:
        setdoc(J, T2 % x); r = a(J, ('A13',))
        if r: bad.append((x, r))
    ok(not bad, 'chapters and sections of other documents are left alone: %s' % bad)
    setdoc(J, '<h1>CHAPTER-I INTRODUCTION</h1><p>The results are in Chapter III and the method in Chapter 2.</p><h2>1. Sample</h2><h2>2. Tools</h2><h1>CHAPTER - II METHOD</h1><p>Text.</p><h1>CHAPTER THREE RESULTS</h1><p>Text.</p>')
    ok(a(J, ('A13',)) == [], 'CHAPTER-I, CHAPTER - II and CHAPTER THREE are read as chapters; numbered sub-headings are not')
    setdoc(J, '<h1>Chapter 1 Introduction</h1><p>Chapter 3 describes the method and Chapter 4 the results.</p><h1>Chapter 2 Review</h1><p>Text.</p>')
    ok(a(J, ('A13',)) == [], 'a draft with later chapters still to write is not flagged')
    setdoc(J, '<h1>अध्याय 1 परिचय</h1><p>विधि अध्याय 5 में है।</p><h1>अध्याय 2 विधि</h1><p>Text.</p><h1>अध्याय 3 निष्कर्ष</h1><p>Text.</p>')
    r = a(J, ('A13',)); ok(len(r) == 1, 'Hindi: अध्याय 5 in a three-chapter thesis is pointed out: %s' % r)
    # shows in the dialog, in Hindi too
    setdoc(J, '<p>Exam anxiety has four factors: sleep, diet and exercise.</p>')
    J("argOpen()"); pg.wait_for_timeout(300)
    t = J("document.getElementById('argOut').innerText")
    ok('The count does not match' in t and 'Promised: 4. Counted: 3.' in t, 'the finding shows in Check my argument')
    J("document.getElementById('argDlg').close();LS.set('appu_lang','hi');try{applyLang&&applyLang()}catch(e){}")
    hi = J("argCheck().filter(r=>r.id==='A12').map(r=>[r.name,r.det])")
    ok(J("studyHi()") is True and hi and hi[0][0] == 'गिनती मेल नहीं खाती', 'Hindi name when the app is in Hindi: %s' % hi)
    real = [e for e in errors if 'favicon' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
