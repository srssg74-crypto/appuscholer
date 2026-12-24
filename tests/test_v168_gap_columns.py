"""Version 168: the two gap columns in the reading matrix. Sentences on limitations and on what to study next are
found in the paper's own text with their page; a tap adds the quote and page; 'Not stated in the paper' mark;
the reference list is not searched; a coverage line counts the papers read."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
P1="Introduction. Exam anxiety is common among students in India. We studied 120 students in Jaipur."
P2=("Discussion. Sleep predicted anxiety. One limitation of this study is that all data were self-reported. "
    "The sample was drawn from one college, so the findings cannot be generalized to all students. "
    "Future research should follow students across the whole semester.\n References \n"
    "Smith, J. (2019). Limitations of self-report in future research on sleep. Journal of Sleep, 4, 1-9.")
P3="Results. Means are in Table 2. Nothing here about weaknesses."
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true")
    J("openSaveAsProject();document.getElementById('sapName').value='Gap';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("shOpen()"); pg.wait_for_timeout(400)
    J("LS.set('appu_shelf_cols',JSON.stringify(['Sample size','Method']))")
    J("(async()=>{await shPut({id:'g1',title:'Paper one',file:'a.pdf',size:9,added:'2026-12-24',pages:%s,total:2,notes:[],cells:{},sections:[]});await shPut({id:'g2',title:'Paper two',file:'b.pdf',size:9,added:'2026-12-24',pages:%s,total:1,notes:[],cells:{},sections:[]});await shPut({id:'g3',title:'Paper three',file:'',size:0,added:'2026-12-24',pages:[],total:0,notes:[],cells:{},sections:[]});await shRefresh();SH.tab='matrix';shRender()})()"%(json.dumps([P1,P2]),json.dumps([P3]))); pg.wait_for_timeout(700)
    t=J("document.getElementById('shBody').innerText")
    ok('Add the two gap columns' in t,'offer to add the two columns')
    J("Array.from(document.querySelectorAll('#shBody button')).find(x=>x.textContent==='Add the two gap columns').click()"); pg.wait_for_timeout(500)
    ok(J("shCols()")==['Sample size','Method','Limitations the authors report','What they say to study next'],'the two columns are added after the student columns')
    ok('Add the two gap columns' not in J("document.getElementById('shBody').innerText"),'the offer goes once they are there')
    lim=J("shGapSentences(SH.papers.find(p=>p.id==='g1'),'lim').map(h=>[h.text,h.page])")
    ok(len(lim)==2 and all(x[1]==2 for x in lim) and 'self-reported' in lim[0][0],'two limitation sentences, page 2: %s'%lim)
    ok(not any('Journal of Sleep' in x[0] for x in lim),'the reference list is not searched')
    nxt=J("shGapSentences(SH.papers.find(p=>p.id==='g1'),'next').map(h=>h.text)")
    ok(len(nxt)==1 and nxt[0].startswith('Future research should follow'),'one sentence on what to study next')
    t=J("document.getElementById('shBody').innerText")
    ok('The paper says (2), Discussion first:' in t and 'The app found no such sentence' in t and 'No text for this paper yet' in t,'chips, a no-sentence hint and a no-text hint')
    ok('Limitations read in 0 of 3 papers' in t and 'not yet in the whole field' in t,'coverage line before any reading')
    J("Array.from(document.querySelectorAll('#shBody td button')).find(x=>x.textContent.indexOf('self-reported')>=0).click()"); pg.wait_for_timeout(400)
    cell=J("SH.papers.find(p=>p.id==='g1').cells['Limitations the authors report']")
    ok(cell.startswith('"One limitation of this study') and cell.endswith('(p. 2)'),'a tap adds the quote and its page: %s'%cell[:60])
    J("Array.from(document.querySelectorAll('#shBody td button')).find(x=>x.textContent.indexOf('self-reported')>=0).click()"); pg.wait_for_timeout(300)
    ok(J("SH.papers.find(p=>p.id==='g1').cells['Limitations the authors report'].split('\\n').length")==1,'a second tap does not repeat it')
    J("(()=>{const r=[...document.querySelectorAll('#shBody tr')].find(tr=>tr.innerText.indexOf('Paper two')>=0);[...r.querySelectorAll('button')].find(x=>x.textContent==='Not stated in the paper').click()})()"); pg.wait_for_timeout(400)
    ok(J("SH.papers.find(p=>p.id==='g2').cells['Limitations the authors report']")=='Not stated in the paper','the not-stated mark')
    ok('Limitations read in 2 of 3 papers' in J("document.getElementById('shBody').innerText"),'coverage counts the marked paper')
    J("(()=>{const r=[...document.querySelectorAll('#shBody tr')].find(tr=>tr.innerText.indexOf('Paper two')>=0);[...r.querySelectorAll('button')].find(x=>x.textContent==='Not stated in the paper').click()})()"); pg.wait_for_timeout(400)
    ok(J("SH.papers.find(p=>p.id==='g2').cells['Limitations the authors report']")=='','a second press clears the mark')
    # ranking: a Methods line about questionnaires and a cited 'limitation' come after the authors' own
    P4=["Methods. Participants completed self-report questionnaires in class.","Introduction. Smith et al. noted a limitation of earlier work (Smith, 2019).","Discussion. A limitation of the present study is its single site. Future longitudinal studies should test this in other cities.\n7. References\nJones (2020). Limitations of future research. Psych 1, 2."]
    J("(async()=>{await shPut({id:'g4',title:'Paper four',file:'d.pdf',size:9,added:'2026-12-24',pages:%s,total:3,notes:[],cells:{},sections:[{kind:'discussion',title:'Discussion',page:3,subs:[]}]});await shRefresh();shRender()})()"%json.dumps(P4)); pg.wait_for_timeout(500)
    r=J("shGapSentences(SH.papers.find(p=>p.id==='g4'),'lim').map(h=>h.text)")
    ok(r and r[0].startswith('A limitation of the present study'),'the authors\' own Discussion line comes first: %s'%r)
    ok(not any('Psych 1' in x for x in r),'a numbered References heading stops the search')
    n=J("shGapSentences(SH.papers.find(p=>p.id==='g4'),'next').map(h=>h.text)")
    ok(n and n[0].startswith('Future longitudinal studies'),'"Future longitudinal studies" is found')
    ok(J("shGapKind('Recommended dose')")=='' and J("shGapKind('Future plans')")=='','other column names are not taken for gap columns')
    # abbreviations do not cut a sentence: "et al. (2019)" and "e.g." stay whole
    P5=["Discussion. Smith et al. (2019) reported that a small sample was the main limitation of their trial. One limitation of our study is that some groups, e.g. Rural students, were few."]
    J("(async()=>{await shPut({id:'g5',title:'Paper five',file:'e.pdf',size:9,added:'2026-12-24',pages:%s,total:1,notes:[],cells:{},sections:[]});await shRefresh();shRender()})()"%json.dumps(P5)); pg.wait_for_timeout(500)
    r5=J("shGapSentences(SH.papers.find(p=>p.id==='g5'),'lim').map(h=>h.text)")
    ok(any(x.startswith('Smith et al. (2019) reported') for x in r5),'"et al. (2019)" keeps the author with the sentence: %s'%r5)
    ok(any(x.startswith('One limitation of our study') and x.endswith('were few.') for x in r5),'"e.g." does not cut the sentence')
    ok(r5 and r5[0].startswith('One limitation of our study'),'the paper\'s own limitation ranks above the cited one')
    csv=J("(()=>{let out='';const o=window.pdDownload;window.pdDownload=(n,t)=>{out=t};shMatrixCsv();window.pdDownload=o;return out})()")
    ok('Limitations the authors report' in csv and '(p. 2)' in csv,'the columns and quotes go into the CSV')
    ok(J("shGapKind('Sample size')")=='' and J("shStatSuggest(SH.papers[0],'Limitations the authors report').length")==0,'statistic chips and gap chips stay apart')
    J("(async()=>{const p=SH.papers.find(x=>x.id==='g1');p.title='<img src=x onerror=alert(1)>';await shPut(p);shRender()})()"); pg.wait_for_timeout(400)
    ok(J("!document.querySelector('#shBody img[src=x]')"),'titles stay escaped')
    ok(not [e for e in errors if e[0]=='pageerror'],'no page errors %s'%errors[:3])
    b.close()
print('failures:',len(fails)); sys.exit(1 if fails else 0)
