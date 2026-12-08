"""Version 152: the synopsis writer.
A pane beside the draft: Format (the study's rule pack or the Indian common core; medical PG outline),
Sections (words against limits, gaps, missing sections, go to a section), Committee check (the comments
committees write, checked by code), Research matrix (objective, hypothesis, variables, tool, analysis).
The common-core document is the same one synBuild made before (synParts split)."""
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
  openSaveAsProject();document.getElementById('sapName').value='Synopsis test';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}
  const o=studyGet();o.idea={topic:'Sleep duration and exam anxiety among first-year undergraduates in Jaipur'};
  o.design={type:'correlational',n:'100',pop:'First-year undergraduates in two Jaipur colleges',sampling:'convenience',
    hyp:'H1: Sleep duration is negatively related to exam anxiety.\nH2: Exam anxiety is higher in students who sleep less than six hours.',
    vars:[{name:'Sleep duration',role:'predictor',scale:'own'},{name:'Exam anxiety',role:'outcome',scale:''}]};
  studySet(o)})()"""

with sync_playwright() as p:
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 820}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED); pg.wait_for_timeout(300)
    # the split keeps synBuild's document
    parts = J("Object.keys(synParts(studyGet())).sort().join(',')")
    ok(all(k in parts for k in ['cover','intro','rationale','review','objectives','hypotheses','design','sample','tools','procedure','analysis','ethics','chapters','timeline','references']), 'synParts gives every part (%s)' % parts)
    # open the writer from the Design tools button
    J("synwOpen()"); pg.wait_for_timeout(400)
    r = J("""(()=>{const g=id=>{const e=document.getElementById(id).getBoundingClientRect();return{l:e.left,r:e.right,w:e.width}};return{pane:g('synPane'),doc:g('docPane'),
      vis:getComputedStyle(document.getElementById('synPane')).display!=='none',tab:!document.getElementById('dockTabSyn').hidden,body:document.getElementById('synBody').innerText}})()""")
    ok(r['vis'] and r['tab'], 'the synopsis pane opens beside the draft with its tab')
    ok(r['doc']['r'] <= r['pane']['l'] + 2 and r['pane']['w'] >= 380, 'the pane sits beside the document (%d px)' % r['pane']['w'])
    ok('Appuscholar synopsis template' in r['body'] and 'Make my synopsis document' in r['body'], 'with no synopsis yet it starts on Format, with our own template')
    ok('Indian psychology synopsis (common core)' in J("document.getElementById('synwPack').innerText"), 'the common core is still offered')
    J("synwPackChoose('in-psych-synopsis')"); pg.wait_for_timeout(300)
    pg.click("#synBody button:has-text('Make my synopsis document')"); pg.wait_for_timeout(900)
    ok(J("!!synwDocId()") and J("docCurrentId()===synwDocId()"), 'the synopsis document is made and opened')
    ok('1. Introduction' in J("editor.innerText") and '6.5 Statistical analysis' in J("editor.innerText"), 'the common-core document has its usual sections')
    J("synwTab('sections')"); pg.wait_for_timeout(300)
    t = J("document.getElementById('synBody').innerText")
    ok('Introduction' in t and 'Statistical analysis' in t and 'What examiners look for' in t, 'Sections lists the format\'s sections with notes')
    ok('yellow gaps' in t, 'Sections shows the yellow gaps left')
    ok(J("document.querySelectorAll('#synBody .synw-sec').length") >= 10, 'one row per section of the format')
    # go to a section
    J("window.scrollTo(0,0)"); pg.click("#synBody .synw-sec .linklike >> text=Hypotheses"); pg.wait_for_timeout(500)
    ok(J("(()=>{const s=getSelection();if(!s.rangeCount)return false;const n=s.getRangeAt(0).startContainer;const h=(n.nodeType===1?n:n.parentElement).closest('h1,h2,h3');return !!h&&/Hypotheses/.test(h.textContent)})()"), 'pressing a section puts the cursor at its heading')
    # word counts and limits: write a long introduction
    J("""(()=>{const h=[...editor.querySelectorAll('h2')].find(x=>/Introduction/.test(x.textContent));let n=h.nextElementSibling;while(n&&n.tagName!=='H2'){const x=n.nextElementSibling;n.remove();n=x}
      const p=document.createElement('p');p.textContent=Array(560).fill('word').join(' ');h.after(p);editor.dispatchEvent(new Event('input',{bubbles:true}))})()""")
    J("synwRender()")
    row = J("[...document.querySelectorAll('#synBody .synw-sec')].find(x=>/Introduction/.test(x.innerText)).innerText")
    ok('560 / 500' in row and 'over by 60' in row, 'a section over its suggested limit is flagged (%s)' % row.replace('\n', ' ')[:80])
    # committee check
    J("synwTab('check')"); pg.wait_for_timeout(300)
    t = J("document.getElementById('synBody').innerText")
    ok('"Sample size not justified"' in t and 'Not feasible in the time' in t and 'Statistics plan vague' in t, 'the committee comments are listed')
    ok('No tool for: Exam anxiety' in t, 'a variable without a tool is named')
    J("synwFeas('perMonth','8');synwFeas('months','6')"); pg.wait_for_timeout(200)
    t = J("document.getElementById('synBody').innerText")
    ok('8 a month × 6 months = 48 people; sample size 100' in t, 'feasibility shows the numbers and flags too few people')
    J("synwFeas('perMonth','30')"); pg.wait_for_timeout(200)
    ck = J("[...document.querySelectorAll('#synBody .synw-ck')].find(x=>/feasible/.test(x.innerText)).className")
    ok('ok' in ck and 'bad' not in ck, 'feasibility passes when enough people can be reached')
    # design vs aim
    J("const o=studyGet();o.idea.topic='Effect of sleep on exam anxiety';studySet(o);synwRender()")
    t = J("document.getElementById('synBody').innerText")
    ok('shows association, not cause' in t, 'an "effect" aim with a correlational design is flagged')
    # vague statistics and objectives
    J("""(()=>{const h=[...editor.querySelectorAll('h3')].find(x=>/Statistical analysis/.test(x.textContent));let n=h.nextElementSibling;while(n&&!/^H[123]$/.test(n.tagName)){const x=n.nextElementSibling;n.remove();n=x}
      const p=document.createElement('p');p.textContent='Appropriate statistical tests will be used.';h.after(p);
      const ho=[...editor.querySelectorAll('h2')].find(x=>/objectives/i.test(x.textContent));const ol=document.createElement('ol');ol.innerHTML='<li>To know the sleep habits of students.</li><li>To examine the relationship between sleep and anxiety.</li>';ho.after(ol);
      editor.dispatchEvent(new Event('input',{bubbles:true}))})()""")
    J("synwRender()"); t = J("document.getElementById('synBody').innerText")
    ok('The synopsis says "appropriate tests".' in t, '"appropriate tests" is flagged')
    ok('Not measurable: "To know the sleep habits' in t, 'a "to know" objective is flagged')
    # references: a citation not in the list
    J("""(()=>{const h=[...editor.querySelectorAll('h2')].find(x=>/Need and rationale/.test(x.textContent));const p=document.createElement('p');p.textContent='Poor sleep raises anxiety (Walker, 2017).';h.after(p);editor.dispatchEvent(new Event('input',{bubbles:true}))})()""")
    J("synwRender()"); t = J("document.getElementById('synBody').innerText")
    ok('Not in the list: Walker 2017' in t, 'a citation missing from the reference list is named')
    # research matrix
    J("synwTab('matrix')"); pg.wait_for_timeout(200)
    rows = J("document.querySelectorAll('#synBody table.synw-mx tr').length")
    ok(rows == 3, 'the matrix has one row per hypothesis (%d rows with header)' % rows)
    ok('missing' in J("document.getElementById('synBody').innerText"), 'gaps in the plan show as missing')
    pg.click("#synBody button:has-text('Put the matrix in my synopsis')"); pg.wait_for_timeout(400)
    ok(J("!!editor.querySelector('[data-synw-matrix] table')") and 'Appendix A. Research matrix' in J("editor.innerText"), 'the matrix goes into the synopsis as Appendix A')
    pg.click("#synBody button:has-text('Put the matrix in my synopsis')"); pg.wait_for_timeout(300)
    ok(J("editor.querySelectorAll('[data-synw-matrix]').length") == 1, 'putting it in again replaces it, not doubles it')
    # medical outline as a pack
    J("synwTab('format')"); pg.wait_for_timeout(200)
    ok('Indian medical PG synopsis' in J("document.getElementById('synwPack').innerText"), 'the medical PG outline is offered')
    J("synwPackChoose('in-med-pg-synopsis')"); pg.wait_for_timeout(300)
    t = J("document.getElementById('synBody').innerText")
    ok('Structured summary' in t and '250 words' in t and 'Budget' in t and 'not checked by Appuscholar' in t, 'the medical outline shows its sections, its own limit and that it is not checked')
    J("synBuildFmt()"); pg.wait_for_timeout(800)
    tx = J("editor.innerText")
    ok('1. Structured summary' in tx and 'Research design' in tx and '9. Budget' in tx, 'a synopsis in the medical outline is made')
    # research proposal formats (outside India)
    J("synwTab('format')"); pg.wait_for_timeout(200)
    opts = J("document.getElementById('synwPack').innerText")
    ok('ETH Zurich doctoral plan' in opts and 'Stanford undergraduate project' in opts, 'research proposal formats from ETH Zurich and Stanford are offered')
    J("synwPackChoose('eth-doctoral-plan')"); pg.wait_for_timeout(200)
    t = J("document.getElementById('synBody').innerText")
    ok('Detailed work plan' in t and 'Progress to date' in t and 'not checked' not in t, 'the ETH format shows its sections and is marked as from its source')
    J("synBuildFmt()"); pg.wait_for_timeout(800)
    tx = J("editor.innerText")
    ok('5. Detailed work plan' in tx and 'Research design' in tx and '3. Goals of the thesis' in tx, 'a proposal in the ETH format is made, with the method under the work plan')
    J("synwTab('sections')"); pg.wait_for_timeout(200)
    J("[...document.querySelectorAll('#synBody .synw-sec details')].forEach(d=>d.open=true)")
    t = J("document.getElementById('synBody').innerText")
    ok('what you will do if it does not work' in t, 'the work plan note asks what happens if a package does not work')
    ok(J("synSecId('Goals and objectives')") == 'objectives' and J("synSecId('Time schedule')") == 'timeline' and J("synSecId('Project plan')") == 'workplan', 'proposal headings are recognised')
    ok('population gap' in J("SYN_NOTE.rationale[0]"), 'the rationale note names the kinds of research gap')
    ok('Indian PhD synopsis' in opts, 'an Indian PhD registration outline is offered')
    ok(J("synSecId('Semester-wise schedule')") == 'timeline' and J("synSecId('Scope, delimitations and significance')") == 'rationale', 'its headings are recognised')
    # real university formats sent by Dr Sharma
    ok("Jayoti Vidyapeeth Women's University" in opts and 'PhD synopsis template, sciences (2025)' in opts, 'two real university synopsis formats are offered')
    J("synwPackChoose('jvwu-phd-synopsis')"); pg.wait_for_timeout(200)
    t = J("document.getElementById('synBody').innerText")
    ok('Research methodology and materials' in t and 'Gantt chart' in t and 'not checked' not in t, 'the Jaipur format shows its sections as checked')
    ok(J("synwFmt().style") == 'vancouver' and J("JSON.stringify(synwFmt().pages)") == '[10,25]', 'it carries Vancouver style and 10-25 pages')
    ok(J("synSecId('Gantt chart')") == 'timeline' and J("synSecId('Current status of research (national and international)')") == 'review', 'Gantt chart and current-status headings are recognised')
    J("synBuildFmt();synwTab('sections')"); pg.wait_for_timeout(800)
    t = J("document.getElementById('synBody').innerText")
    ok('pages at 12 pt and 1.5 spacing' in t and 'This format asks for 10–25 pages.' in t, 'Sections estimates pages against the format')
    J("synwTab('check')"); pg.wait_for_timeout(200)
    ok('"Length not as prescribed"' in J("document.getElementById('synBody').innerText"), 'a synopsis far below the page range is flagged once its sections exist')
    # a university pack with word limits
    J("synwTab('format')")
    J("""(()=>{const l=packsCustom();l.push(packClean({id:'test',name:'Test University',src:'Ordinance 12 (2025)',style:'apa',synopsis:['Title','Introduction | 300','Objectives','Methodology | 800','References']}));LS.set('appu_packs',JSON.stringify(l));packUse(l[l.length-1].id);synwRender()})()""")
    t = J("document.getElementById('synBody').innerText")
    ok('Test University' in t and '300 words' in t and '~' not in t.split('Introduction')[1][:20], 'a university pack sets its own word limits')
    # Hindi
    J("toggleLang()"); J("synwTab('check')"); pg.wait_for_timeout(200)
    t = J("document.getElementById('synBody').innerText")
    ok('Sample size का औचित्य नहीं' in t and 'ठीक करने हैं' in t, 'the committee check speaks Hindi')
    J("toggleLang()")
    # close
    pg.click('#synClose'); pg.wait_for_timeout(300)
    ok(J("document.getElementById('synPane').hidden") and J("document.getElementById('dockTabSyn').hidden"), 'Close hides the pane and its tab')
    ok(not [e for e in errors if 'Failed to load resource' not in str(e)], 'no page errors (wide; the offline test cannot reach OpenAlex) %s' % errors[:3])
    b.close()

    # phone
    errors = []; b, pg = new_page(p, errors, {'width': 390, 'height': 844}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500); J(SEED)
    J("synwOpen()"); pg.wait_for_timeout(500)
    r = J("(()=>{const e=document.getElementById('synPane'),r=e.getBoundingClientRect();return{pos:getComputedStyle(e).position,w:r.width,h:r.height}})()")
    ok(r['pos'] == 'fixed' and r['w'] >= 389 and r['h'] >= 800, 'on a phone the pane fills the screen')
    pg.click("#synBody button:has-text('Make my synopsis document')"); pg.wait_for_timeout(800)
    J("synwTab('sections')")
    pg.click('#synBack'); pg.wait_for_timeout(300)
    ok(J("getComputedStyle(document.getElementById('synPane')).display")=='none' and J("!document.getElementById('synSwitch').hidden"), 'Writing shows the draft with a Synopsis switch')
    sw = J("(()=>{const a=document.getElementById('synSwitch').getBoundingClientRect(),n=document.getElementById('phNav');const nb=n&&!n.hidden?n.getBoundingClientRect().top:9999;return[a.right<=390,a.bottom<=nb+1,a.height>=40]})()")
    ok(all(sw), 'the switch is on screen, above the phone bar, big enough to tap')
    pg.click('#synSwitch'); pg.wait_for_timeout(300)
    ok(J("getComputedStyle(document.getElementById('synPane')).display")!='none', 'the switch brings the pane back')
    ok(not [e for e in errors if 'Failed to load resource' not in str(e)], 'no page errors (phone) %s' % errors[:3])
    b.close()
print('ALL PASS' if not fails else 'FAILURES: %d' % len(fails)); sys.exit(1 if fails else 0)
