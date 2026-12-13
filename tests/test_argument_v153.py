"""Version 153: Check my argument (code, no AI) and Challenge my argument (AI opinion, quotes checked by code).
Ideas from Penn LPS Online, Wiley's reviewer guide, Tetzner, Toulmin, Wallwork, Swales; the checks are Appuscholar's own."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

SEED = r"""(()=>{window.confirm=()=>true;
  openSaveAsProject();document.getElementById('sapName').value='Argument checks';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}
  const o=studyGet();o.idea={topic:'Sleep duration and exam anxiety among first-year undergraduates'};
  o.design={type:'correlational',n:'120',vars:[{name:'Sleep duration',role:'predictor'},{name:'Exam anxiety',role:'outcome'}]};studySet(o)})()"""
def setdoc(J, html):
    J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(html))
def ids(J):
    return J("argCheck().map(r=>r.id)")

BAD = ('<h2>1. Introduction</h2>'
 '<p>Studies show that exam anxiety is increasing among students. Sleep matters for mood and memory in young adults.</p>'
 '<p>Sharma (2019) found poor sleep in students. Rao (2020) reported anxiety before exams. Kumar et al. (2021) linked the two in Delhi.</p>'
 '<p>The aim of this study is to examine sleep duration and exam anxiety.</p>'
  '<h2>2. Results</h2>'
 '<p>In this study, short sleep causes exam anxiety. The correlation may possibly reflect stress. Our results show that 45% of participants might sleep less than six hours. There is no relationship between age and anxiety.</p>'
 '<p>All students always feel anxious before exams.</p>'
 '<p>Cricket is played in many towns of Rajasthan during the winter months, and families often travel to watch the matches together on weekends and holidays near their homes.</p>')
GOOD = ('<h2>1. Introduction</h2>'
 '<p>Exam anxiety is common among first-year students (Sharma, 2021). Short sleep worsens mood in young adults (Walker, 2022).</p>'
 '<p>However, little is known about sleep duration and exam anxiety in Indian undergraduates, so the link remains unclear for this group.</p>'
 '<p>The aim of this study is to examine whether sleep duration is related to exam anxiety among first-year undergraduates.</p>'
 '<h2>2. Results</h2>'
 '<p>In this study, shorter sleep duration was associated with higher exam anxiety, r = -.32, p = .001.</p>')

with sync_playwright() as p:
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 820}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED)
    setdoc(J, BAD); f = ids(J)
    for k, m in [('A1','unsupported claim ("Studies show … increasing") is flagged'),
                 ('A3','three sentences in a row opening with an author and year are flagged'),
                 ('A4','"causes" in a correlational study is flagged'),
                 ('A4w','"All students always" is flagged'),
                 ('A4b','"no relationship" from a non-significant result is flagged'),
                 ('A5','stacked hedge "may possibly" is flagged'),
                 ('A6','a paragraph with none of the study terms is flagged'),
                 ('A11','an introduction with no gap sentence is flagged')]:
        ok(k in f, m)
    ok(f.count('A5') >= 2, 'a hedge on the student\'s own number is flagged too')
    ok('A10' not in f, 'introduction ending on the aim is not flagged as a surprise')
    setdoc(J, GOOD); g = ids(J)
    ok(g == [], 'a well-built introduction and result raise nothing: %s' % g)
    setdoc(J, '<h2>Introduction</h2><p>Exam anxiety is common (Sharma, 2021).</p><p>Little is known about sleep in Indian students (Rao, 2020). The aim of this study is to examine sleep and anxiety.</p><p>Exams are stressful for many families (Gupta, 2019).</p>')
    ok('A10' in ids(J), 'an introduction that does not end on the aim is flagged')
    setdoc(J, '<p>Sleep loss raises anxiety (Walker, 2017). Students sleep less before exams (Rao, 2020). Anxiety peaks in the exam week (Gupta, 2019).</p>')
    ok('A2' in ids(J), 'a paragraph of cited sentences with no linking reasoning is a "look at this"')
    # Dialog, Hindi
    setdoc(J, BAD); J("argOpen()"); pg.wait_for_timeout(200)
    t = J("document.getElementById('argOut').innerText")
    ok('Unsupported claim' in t and 'who says so' in t and 'Studies show' in t, 'dialog lists the finding, the message and the sentence')
    ok('Fix' in t and 'Look at this' in t, 'errors and look-at-this findings are labelled differently')
    J("argShow(0)"); pg.wait_for_timeout(300)
    ok(J("window.getSelection().toString().length>5"), '"Show in my text" selects the sentence in the document')
    J("LS.set('appu_lang','hi')"); J("argRun()")
    th = J("document.getElementById('argOut').innerText")
    ok('यह किसने कहा' in th, 'messages in Hindi')
    J("LS.set('appu_lang','en')")
    # B1 quote validation with a fake AI
    passage = 'Short sleep causes exam anxiety in first-year students, as Walker (2017) showed that sleep loss raises anxiety in adults, so the same must hold for our sample of students in Jaipur this year.'
    fake = {'claim': {'quote': 'Short sleep causes exam anxiety', 'none': False},
            'evidence': [{'quote': 'Walker (2017) showed that sleep loss raises anxiety in adults'}],
            'warrant': 'Adults and students respond the same way.', 'backing': 'Studies in students.', 'qualifier': 'Association only.', 'fails': 'If students differ from adults.',
            'objections': [{'quote': 'the same must hold', 'kind': 'assumption', 'point': 'Students may differ from adults in how sleep affects anxiety.'},
                           {'quote': 'sleep never matters at all', 'kind': 'counter', 'point': 'Invented quote.'}],
            'question': 'Why should a finding in adults hold for these students?'}
    J("(r=>{window.callAI=async()=>r})(%s)" % json.dumps(json.dumps(fake)))
    J("(t=>{editor.innerHTML='<p>'+t+'</p>';const rg=document.createRange();rg.selectNodeContents(editor.firstChild);savedRange=rg})(%s)" % json.dumps(passage))
    J("document.getElementById('argMine').value='Students may differ from adults in how sleep affects anxiety before their exams'")
    J("devilTool()"); pg.wait_for_timeout(400)
    out = J("aiOut.textContent")
    ok('Claim: "Short sleep causes exam anxiety"' in out, 'B1 shows the claim quoted from the text')
    ok('1 point(s) removed' in out and 'Invented quote' not in out, 'an objection whose quote is not in the text is dropped and counted')
    ok('You saw this one' in out, 'B3: the student\'s own objection is matched to the AI\'s')
    ok('Hidden assumption' in out, 'objection kind named in plain words')
    sent = J("argPrompt('x','a correlational study')")
    ok('rewrite' in sent and 'a correlational study' in sent and 'JSON' in sent, 'prompt forbids rewriting, carries the design, asks for JSON')
    b.close()
real = [e for e in errors if 'Failed to load resource' not in str(e)]
ok(not real, 'no page errors: %s' % real[:3])
print('\n%d failures' % len(fails)); sys.exit(1 if fails else 0)
