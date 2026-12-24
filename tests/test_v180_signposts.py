"""Version 180: chapter signposts shown in the skeleton view."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def ch(title,first,last): return '<h1>%s</h1><p>%s</p><p>Middle words here.</p><p>%s</p>'%(title,first,last)
GOOD=ch('One','This chapter sets out the problem.','The next chapter reviews the studies.')+ch('Two','इस अध्याय में पिछले अध्ययन हैं।','अगले अध्याय में विधि है।')+ch('Three','In this chapter the method is given.','That is all.')
BAD=ch('One','Stress is common.','It matters a lot.')+ch('Two','This chapter reviews studies.','Chapter 3 describes the method.')+ch('Appendix A','Items follow.','End.')+ch('Three','This chapter ends the thesis.','Done.')
SHORT='<h1>One</h1><p>Just started.</p><h1>Two</h1><p>Also new.</p>'
with sync_playwright() as p:
    for w,h in ((1366,900),(390,760)):
        errs=[]; b,pg=harness.new_page(p,errs,{'width':w,'height':h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500); pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
        def look(doc):
            pg.evaluate("d=>{editor.innerHTML=d;if(innerWidth<700)calmPhGo('write');skOpen()}",doc); pg.wait_for_timeout(200)
            n=pg.evaluate("[...document.querySelectorAll('#skDlg .sk-note')].map(e=>e.previousElementSibling.textContent.slice(0,20)+'|'+e.textContent)")
            pg.evaluate("document.getElementById('skDlg').close()"); return n
        ok(look(GOOD)==[],'%d signposted chapters get no note'%w)
        n=look(BAD)
        ok(len(n)==2 and 'first paragraph' in n[0] and 'comes next' in n[1],'%d chapter one gets two notes, others none: %s'%(w,n))
        ok(look(SHORT)==[],'%d short new chapters are left alone'%w)
        ok(not [e for e in errs if e[0]=='pageerror'],'%d no page errors'%w); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
