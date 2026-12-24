"""Version 178: two claims in one hypothesis; skeleton view."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
FLAG=['H1: Perceived stress predicts poor sleep and low grades.','H2: Sleep and exercise predict anxiety.','Stress increases anxiety and reduces sleep.',
 'H3: Social support is related to stress, and resilience moderates this relationship.','There is no significant difference between boys and girls in stress and anxiety.','तनाव नींद और अंकों को प्रभावित करता है।']
CLEAN=['H1: Perceived stress predicts sleep quality.','There is a significant relationship between perceived stress and sleep quality.','Boys and girls differ in exam anxiety.',
 'There is no significant difference between urban and rural students in resilience.','There is a correlation between screen time and sleep among college students.','तनाव और नींद के बीच संबंध है।','लड़कों और लड़कियों की चिंता में अंतर है।','']
DOC=('<h1>Introduction</h1><p>Stress is common. Many students report it. This study asks why.</p><p>One sentence only.</p>'
     '<h2>Method</h2><ul><li>not a paragraph</li></ul><table><tr><td><p>cell text</p></td></tr></table><p>Dr. Rao found 3.5 points. It matters.</p><h1>References</h1><p>Hidden ref.</p>')
os.makedirs('/tmp/v178',exist_ok=True)
with sync_playwright() as p:
    for w,h in ((1366,900),(390,760)):
        errs=[]; b,pg=harness.new_page(p,errs,{'width':w,'height':h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500); pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
        for t in FLAG: ok(pg.evaluate("t=>spCompound(t)",t),'%d flagged: %s'%(w,t))
        for t in CLEAN: ok(not pg.evaluate("t=>spCompound(t)",t),'%d left alone: %s'%(w,t))
        ok(pg.evaluate("(()=>{const w=[];spCompoundNote(w,'A predicts B.\\nA predicts B and C.',false);return w.length===1&&w[0].includes('hypothesis 2:')})()"),'%d note names the line'%w)
        pg.evaluate("d=>{editor.innerHTML=d;if(innerWidth<700)calmPhGo('write')}",DOC); before=pg.evaluate("editor.innerHTML")
        pg.evaluate("skOpen()"); pg.wait_for_timeout(300)
        t=pg.inner_text('#skDlg')
        ok('Stress is common.' in t and 'This study asks why.' in t and 'Many students report it' not in t,'%d first and last sentence only'%w)
        ok('One sentence only.' in t and 'Dr. Rao found 3.5 points.' in t and 'Hidden ref' not in t and 'cell text' not in t and 'not a paragraph' not in t,'%d paragraphs only, references left out'%w)
        ok(pg.evaluate("document.querySelectorAll('#skDlg .spd-x, #skDlg .dlg-x').length")==1,'%d one close button'%w)
        ok(pg.evaluate("document.querySelector('#skDlg').scrollWidth<=document.querySelector('#skDlg').clientWidth+1"),'%d no sideways scroll'%w)
        pg.screenshot(path='/tmp/v178/%d.png'%w)
        pg.click('#skDlg .sk-p >> nth=0'); pg.wait_for_timeout(2000)
        ok(not pg.evaluate("document.getElementById('skDlg').open"),'%d tap closes and goes to the paragraph'%w)
        ok(pg.evaluate("editor.innerHTML")==before,'%d document unchanged'%w)
        ok(not [e for e in errs if e[0]=='pageerror'],'%d no page errors %s'%(w,errs[:2])); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
