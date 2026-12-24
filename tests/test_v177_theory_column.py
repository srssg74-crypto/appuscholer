"""Version 177: a "Theory used" column in the reading matrix. Theory names the paper uses (before its references)
are offered with how often and the first page; a tap adds the name and page; the app counts theories across
papers from what the student wrote; generic phrases (classical test theory, item response theory, grounded
theory, regression model) are not offered."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
A=["Introduction. This study draws on social exchange theory (Blau, 1964). Under social exchange theory, workers return support with effort. We also used the Theory of Planned Behaviour to frame intention.",
   "Method. Reliability was checked with classical test theory and item response theory. A regression model was fitted. Data were coded with grounded theory.\nDiscussion. Social Exchange Theory explains the link well.\n References \nSmith (2019). Self-determination theory at work. J 1, 1-9."]
B=["Introduction. The job demands-resources model guides this study of nurse burnout in Jaipur. Social exchange theory is also discussed."]
C=["Results. Means are in Table 2."]
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true")
    J("openSaveAsProject();document.getElementById('sapName').value='Theory';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("shOpen()"); pg.wait_for_timeout(400)
    J("LS.set('appu_shelf_cols',JSON.stringify(['Sample size','Method']))")
    J("(async()=>{for(const [id,t,pg] of [['t1','Paper one',%s],['t2','Paper two',%s],['t3','Paper three',%s],['t4','Paper four',[]]])await shPut({id,title:t,file:'x.pdf',size:9,added:'2026-12-24',pages:pg,total:pg.length,notes:[],cells:{},sections:[]});await shRefresh();SH.tab='matrix';shRender()})()"%(json.dumps(A),json.dumps(B),json.dumps(C))); pg.wait_for_timeout(700)
    t=J("document.getElementById('shBody').innerText")
    ok('Add a "Theory used" column' in t,'offer to add the column')
    J("Array.from(document.querySelectorAll('#shBody button')).find(x=>x.textContent.indexOf('Theory used')>=0).click()"); pg.wait_for_timeout(500)
    ok(J("shCols()")==['Sample size','Method','Theory used'],'the column is added after the student columns')
    ok('Add a "Theory used" column' not in J("document.getElementById('shBody').innerText"),'the offer goes once it is there')
    n=J("shTheoryNames(SH.papers.find(p=>p.id==='t1')).map(h=>[h.name,h.count,h.page])")
    names=[x[0].lower() for x in n]
    ok(n and n[0][0].lower()=='social exchange theory' and n[0][1]==3 and n[0][2]==1,'social exchange theory first, 3 times, from page 1 (capitals counted together): %s'%n)
    ok('theory of planned behaviour' in names,'"Theory of Planned Behaviour" is found: %s'%names)
    ok(not any(x in ' | '.join(names) for x in ['classical','item response','grounded','regression']),'generic method phrases are not offered: %s'%names)
    ok(not any('self-determination' in x for x in names),'the reference list is not searched')
    n2=J("shTheoryNames(SH.papers.find(p=>p.id==='t2')).map(h=>h.name.toLowerCase())")
    ok('job demands-resources model' in n2 and 'social exchange theory' in n2,'a known model and a theory in paper two: %s'%n2)
    t=J("document.getElementById('shBody').innerText")
    ok('Named in the paper (times):' in t and 'The app found no theory named in the paper' in t and 'No text for this paper yet' in t,'chips, a none-found hint and a no-text hint')
    ok('Theory used filled in 0 of 4 papers' in t,'the count line before any reading')
    def tap(row,label):
        J("(()=>{const r=[...document.querySelectorAll('#shBody tr')].find(tr=>tr.innerText.indexOf(%s)>=0);[...r.querySelectorAll('button')].find(x=>x.textContent.toLowerCase().indexOf(%s)===0).click()})()"%(json.dumps(row),json.dumps(label))); pg.wait_for_timeout(400)
    tap('Paper one','social exchange theory')
    ok(J("SH.papers.find(p=>p.id==='t1').cells['Theory used']")=='Social exchange theory (p. 1)','a tap adds the name and its page')
    tap('Paper one','social exchange theory')
    ok(J("SH.papers.find(p=>p.id==='t1').cells['Theory used']")=='Social exchange theory (p. 1)','a second tap does not repeat it')
    tap('Paper one','theory of planned')
    tap('Paper two','social exchange theory'); tap('Paper two','job demands')
    tap('Paper three','not stated')
    t=J("document.getElementById('shThCount').innerText")
    ok('filled in 3 of 4 papers (1 name no theory)' in t,'filled and none counted: %s'%t)
    ok('Social exchange theory 2 of 4' in t and 'Job demands-resources model 1 of 4' in t,'theories counted across papers: %s'%t)
    ok('a lead, not proof' in t,'the count says recurrence is a lead, not proof')
    # typed by hand, different capitals and "the", with a page: counted together
    J("(async()=>{const p=SH.papers.find(p=>p.id==='t4');p.cells={'Theory used':'the Social Exchange theory (pp. 3-4)\\nAttachment theory'};await shPut(p);shRender()})()"); pg.wait_for_timeout(400)
    t=J("document.getElementById('shThCount').innerText")
    ok('Social exchange theory 3 of 4' in t and 'Attachment theory 1 of 4' in t,'hand-typed names are counted with the same theory: %s'%t)
    ok(J("shIsTheoryCol('Theoretical framework')") and J("shIsTheoryCol('Theories')") and not J("shIsTheoryCol('Method')"),'columns the student named for theory are recognised')
    # sentences from real papers (independent review of 177)
    R=J('''(()=>{const T=%s;return T.map((x,i)=>{SH.gapCache={};return shTheoryNames({id:'r'+i,pages:[x],sections:[]}).map(h=>h.name.toLowerCase()+' x'+h.count)})})()'''%json.dumps([
      "We employed social exchange theory. Researchers invoked attachment theory. However social exchange theory fails.",
      "This study drew upon social exchange theory. Links between theory and practice. Testing theory. Neither theory fits. Well-established theory.",
      "social information processing theory. response styles theory. uses and gratifications theory. general strain theory.",
      "We used the ecological systems theory here. conservation of resources theory.",
      "Ajzen's (1991) theory of planned behaviour predicts intention. Piaget's theory of cognitive development. Beck's cognitive theory of depression.",
      "Bandura's social cognitive theory. Social Cognitive Theory (SCT) guides this. In theory this works. This theory. A regression model."]))
    ok(R[0]==['social exchange theory x2','attachment theory x1'],'a verb or joining word before the name is not part of it: %s'%R[0])
    ok(R[1]==['social exchange theory x1'],'"between theory", "testing theory", "neither theory" are not theories: %s'%R[1])
    ok(R[2]==['social information processing theory x1','response styles theory x1','uses and gratifications theory x1','general strain theory x1'],'whole names are kept: %s'%R[2])
    ok(R[3]==['ecological systems theory x1','conservation of resources theory x1'],'a known name is counted once: %s'%R[3])
    ok(R[4]==['theory of planned behaviour x1','theory of cognitive development x1','cognitive theory of depression x1'],'"theory of" names stop before a verb, without the author: %s'%R[4])
    ok(R[5]==['social cognitive theory x2'],'the author and an acronym do not split a theory: %s'%R[5])
    J("(async()=>{const p=SH.papers.find(p=>p.id==='t4');p.cells={'Theory used':'Attachment theory, social learning theory\\nSocial exchange theory (page 3)'};await shPut(p);shRender()})()"); pg.wait_for_timeout(400)
    t=J("document.getElementById('shThCount').innerText")
    ok('Attachment theory 1 of 4' in t and 'social learning theory 1 of 4' in t.lower() and 'Social exchange theory 3 of 4' in t,'commas between theories and "(page 3)" are handled: %s'%t)
    ok(not J("shIsTheoryCol('Limitations of the theory')") and not J("shIsTheoryCol('Theory-practice gap')") and J("shGapKind('Limitations of the theory')")=='lim','a limitations column that mentions theory keeps its gap chips')
    ok(J("shGapKind('Theory used')")=='' and J("shColKinds('Theory used').length")==0,'the theory column gets no gap or statistic chips')
    # the student's own name for the column works too
    J("LS.set('appu_shelf_cols',JSON.stringify(['Theoretical framework']));shRender()"); pg.wait_for_timeout(300)
    ok('Named in the paper (times):' in J("document.getElementById('shBody').innerText"),'a column named "Theoretical framework" gets the same chips')
    real=[e for e in errors if 'favicon' not in str(e)]
    ok(not real,'no page errors: %s'%real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL'%len(fails)); sys.exit(1 if fails else 0)
