"""Version 150: the Reader beside the Writer.
Wide screens: the shelf reader moves into a pane beside the document (Paper | Writer), the stage list folds,
Tools / AI / Paper tabs switch the right column, Close puts everything back.
Phones: one area at a time, with a Paper / Writing switch.
From the pane: a selection becomes evidence for the section the cursor is in, and a quote goes into the draft."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

SEED = r"""(async()=>{
  window.confirm=()=>true;
  openSaveAsProject();document.getElementById('sapName').value='Reader beside';saveAsProject();
  try{document.getElementById('stageIntroDlg').close()}catch(e){}
  citSaveLib([{author:'Lee, A.',year:'2019',title:'Sleep duration and academic performance in university students',type:'Journal article',style:'apa'}]);
  const r={id:'pT',title:'Sleep duration and academic performance in university students',file:'a.pdf',size:1,added:'2026-12-07',
    pages:['Sleep predicted burnout in the first year. A small sample was used.','Page two text about grades.'],total:2,notes:[],cells:{}};
  shLinkLib(r);await shPut(r);
  editor.innerHTML='<h1>Introduction</h1><p>Students sleep less in exam weeks.</p><h1>Method</h1><p>We asked 120 students.</p>';
  editor.dispatchEvent(new Event('input',{bubbles:true}));
})()"""

def caret_in(J, text):
    J("""(()=>{const p=[...editor.querySelectorAll('p')].find(x=>x.textContent.indexOf(%s)>=0);editor.focus();
      const r=document.createRange();r.setStart(p.firstChild,3);r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r);
      try{savedRange=r.cloneRange()}catch(e){}document.dispatchEvent(new Event('selectionchange'))})()""" % json.dumps(text))

def select_in_page(J, words):
    J("""(()=>{const t=document.getElementById('shText');const w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT);let n;
      while((n=w.nextNode())){const i=n.textContent.indexOf(%s);if(i>=0){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+%d);
      const s=getSelection();s.removeAllRanges();s.addRange(r);return}}})()""" % (json.dumps(words), len(words)))

with sync_playwright() as p:
    # ---------- wide screen ----------
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 800}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED); pg.wait_for_timeout(800)
    lib = json.loads(J("JSON.stringify(citGetLib())")); A = lib[0]['cid']
    J("shOpenAt('pT',1)"); pg.wait_for_timeout(700)
    ok(J("document.getElementById('shelfDlg').open"), 'the shelf reader opens in its dialog as before')
    ok('Read beside my writing' in J("document.getElementById('shBody').innerText"), 'the reader offers "Read beside my writing"')
    pg.click("#shBody .rd-bar button"); pg.wait_for_timeout(800)
    ok(not J("document.getElementById('shelfDlg').open"), 'the dialog closes')
    r = J("""(()=>{const g=id=>{const e=document.getElementById(id);const r=e.getBoundingClientRect();return {l:r.left,r:r.right,w:r.width,v:e.offsetParent!==null||getComputedStyle(e).position==='fixed'}};
       return {pane:g('rdPane'),doc:g('docPane'),inHost:!!document.querySelector('#rdHost #shText'),sb:document.getElementById('toolSidebar').classList.contains('collapsed'),
       tab:!document.getElementById('dockTabRead').hidden&&document.getElementById('dockTabRead').classList.contains('active'),
       tools:getComputedStyle(document.querySelector('main .tool-main')).display,title:document.getElementById('rdTitle').textContent}})()""")
    ok(r['pane']['v'] and r['doc']['v'], 'paper pane and document are both on screen')
    ok(r['doc']['r'] <= r['pane']['l'] + 2, 'the paper sits beside the document, not over it')
    ok(r['pane']['w'] >= 380 and r['doc']['w'] >= 420, 'both are wide enough to use (paper %d px, document %d px)' % (r['pane']['w'], r['doc']['w']))
    ok(r['pane']['r'] <= 1366, 'nothing runs off the screen')
    ok(r['inHost'], 'the page text is inside the pane')
    ok(r['sb'], 'the stage list folds to its rail')
    ok(r['tab'], 'the Paper tab is shown and active')
    ok(r['tools'] == 'none', 'the tool panel steps aside')
    ok('Sleep duration' in r['title'], 'the pane names the paper')
    ok(J("getComputedStyle(document.getElementById('shTabs')).display==='none'"), 'the shelf tabs step aside while a paper is open')
    # evidence from a selection
    caret_in(J, 'We asked'); pg.wait_for_timeout(400)
    ok('Method' in J("(document.getElementById('rdSec')||{}).innerText||''"), 'the pane shows the section the cursor is in')
    select_in_page(J, 'Sleep predicted burnout'); pg.wait_for_timeout(200)
    pg.click("#rdHost .rd-bar button"); pg.wait_for_timeout(500)
    ev = json.loads(J("JSON.stringify(evdAll())"))
    ok(len(ev) == 1 and ev[0]['cid'] == A and ev[0]['words'] == 'Sleep predicted burnout' and ev[0]['sec'] == J("evdHKey(evdHeads()[1])"),
       'the selection is saved as evidence for Method, with its paper (%s)' % (ev[:1],))
    ok(ev and ev[0]['page'] == '1' and ev[0]['chk'] and ev[0]['chk']['ok'], 'with its page, marked as found in the paper')
    select_in_page(J, 'Sleep predicted burnout'); pg.click("#rdHost .rd-bar button"); pg.wait_for_timeout(300)
    ok(len(json.loads(J("JSON.stringify(evdAll())"))) == 1, 'the same evidence is not saved twice')
    # a quote into the draft while reading
    caret_in(J, 'Students sleep'); select_in_page(J, 'A small sample was used'); J("shQuoteToDraft()"); pg.wait_for_timeout(400)
    ok('“A small sample was used' in J("editor.innerText"), 'a quote goes into the draft without leaving the paper')
    ok(J("!!document.querySelector('#rdHost #shText')"), 'the paper stays open after the quote')
    # tabs
    pg.click('#dockTabTools'); pg.wait_for_timeout(300)
    ok(J("getComputedStyle(document.getElementById('rdPane')).display==='none'") and J("getComputedStyle(document.querySelector('main .tool-main')).display!=='none'"), 'Tools tab brings the tools back')
    pg.click('#dockTabRead'); pg.wait_for_timeout(300)
    ok(J("getComputedStyle(document.getElementById('rdPane')).display!=='none'"), 'Paper tab brings the paper back')
    # opening the shelf while reading stays in the pane
    J("shOpen()"); pg.wait_for_timeout(500)
    ok(not J("document.getElementById('shelfDlg').open") and 'Remove from shelf' in J("document.getElementById('rdHost').innerText"), 'Reading shelf opens its list in the pane while reading')
    # close
    pg.click('#rdClose'); pg.wait_for_timeout(400)
    r = J("""(()=>({hidden:document.getElementById('rdPane').hidden,back:!!document.querySelector('#shelfDlg #shBody')&&!!document.querySelector('#shelfDlg #shTabs'),
       order:[...document.querySelector('#shelfDlg .dlg-body').children].map(x=>x.id||x.tagName).join(','),
       sb:document.getElementById('toolSidebar').classList.contains('collapsed'),tab:document.getElementById('dockTabRead').hidden}))()""")
    ok(r['hidden'] and r['back'], 'Close puts the reader back in its dialog')
    ok(r['order'].index('shTabs') < r['order'].index('shBody') < len(r['order']) - 1, 'in its old place (%s)' % r['order'])
    ok(not r['sb'], 'the stage list opens again')
    ok(r['tab'], 'the Paper tab goes away')
    J("shOpen()"); pg.wait_for_timeout(500)
    ok(J("document.getElementById('shelfDlg').open"), 'after Close the shelf opens in its dialog again')
    J("document.getElementById('shelfDlg').close()")
    # My papers
    J("MP_OPEN=%s" % json.dumps(A))
    ok('Read beside my writing' in J("mpRowHTML(citGetLib()[0],{},[])"), 'My papers offers "Read beside my writing" for a paper on the shelf')
    J("toggleLang()"); pg.wait_for_timeout(300)
    ok('लेखन के बगल में पढ़ें' in J("mpRowHTML(citGetLib()[0],{},[])"), 'and says it in Hindi')
    J("toggleLang()")
    ok(not errors, 'no page errors (wide) %s' % errors[:3])
    b.close()

    # ---------- phone ----------
    errors = []; b, pg = new_page(p, errors, {'width': 390, 'height': 844}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED); pg.wait_for_timeout(800)
    J("rdOpen('pT',1)"); pg.wait_for_timeout(800)
    r = J("""(()=>{const e=document.getElementById('rdPane'),r=e.getBoundingClientRect();return {fixed:getComputedStyle(e).position,w:r.width,h:r.height,
      back:getComputedStyle(document.getElementById('rdBack')).display!=='none',txt:!!document.querySelector('#rdHost #shText')}})()""")
    ok(r['fixed'] == 'fixed' and r['w'] >= 389 and r['h'] >= 800, 'on a phone the paper fills the screen')
    ok(r['back'] and r['txt'], 'with a Writing button and the page text')
    pg.click('#rdBack'); pg.wait_for_timeout(300)
    r = J("""(()=>({pane:getComputedStyle(document.getElementById('rdPane')).display,sw:!document.getElementById('rdSwitch').hidden&&getComputedStyle(document.getElementById('rdSwitch')).display!=='none'}))()""")
    ok(r['pane'] == 'none' and r['sw'], 'Writing shows the draft, with a Paper switch to go back')
    sw = J("(()=>{const r=document.getElementById('rdSwitch').getBoundingClientRect();return [r.right<=390,r.bottom<=844,r.height>=40]})()")
    ok(all(sw), 'the switch is on screen and big enough to tap')
    ok(J("(()=>{const n=document.getElementById('phNav');if(!n||n.hidden)return true;const a=n.getBoundingClientRect(),b=document.getElementById('rdSwitch').getBoundingClientRect();return b.bottom<=a.top+1})()"), 'the switch does not cover the phone bar')
    ok(J("document.body.classList.contains('ph-v-write')||window.innerWidth>=760"), 'Writing opens the page itself on a phone')
    pg.click('#rdSwitch'); pg.wait_for_timeout(300)
    ok(J("getComputedStyle(document.getElementById('rdPane')).display!=='none'"), 'Paper switch brings the paper back')
    pg.click('#rdClose'); pg.wait_for_timeout(300)
    ok(J("document.getElementById('rdSwitch').hidden&&document.getElementById('rdPane').hidden"), 'Close ends reading on the phone too')
    ok(not errors, 'no page errors (phone) %s' % errors[:3])
    b.close()
print('ALL PASS' if not fails else 'FAILURES: %d' % len(fails)); sys.exit(1 if fails else 0)
