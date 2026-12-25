"""Version 191: a journal article gets a four-move introduction map; a thesis keeps three."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
DOC=('<h1>Introduction</h1><p>Poor sleep is common in college students (Rao, 2020).</p>'
 '<p>However, little is known about how it relates to examination stress in India.</p>'
 '<p>This study aims to examine that link in 200 students.</p>'
 '<p>It adds to the evidence from north Indian colleges.</p><h1>Method</h1><p>A survey was used.</p>')
with sync_playwright() as p:
    for vp,hi in (({'width':1366,'height':900},False),({'width':390,'height':844},True)):
        errs=[]; b,pg=harness.new_page(p,errs,vp)
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        if hi: pg.evaluate("(()=>{window.getLang=()=>'hi';studyHi=()=>true})()")
        pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(300)
        pg.evaluate("h=>{editor.innerHTML=h;argOpen()}",DOC); pg.wait_for_timeout(700)
        bands=lambda: pg.evaluate("[...document.querySelectorAll('#argOut .pmap-band')].map(x=>x.className.split('pm-').pop())")
        ids=lambda: pg.evaluate("[...document.querySelectorAll('#argOut .arg-f')].map(x=>x.dataset.id)")
        ok(len(bands())==3,'thesis keeps three moves: %s'%bands())
        ok('A10' in ids(),'thesis: not ending on the aim is flagged')
        pg.click("#argDocPick button:nth-child(2)"); pg.wait_for_timeout(500)
        ok(bands()==['done']*4,'article: four moves all found: %s'%bands())
        ok('A10' not in ids(),'article: no end-on-the-aim flag')
        why=pg.inner_text('#argOut .pmap-why')
        ok(('मुख्य नतीजा नहीं' if hi else 'No main finding') in why,'missing finding is a note: '+why[:80])
        ok(pg.evaluate("studyGet().argDoc")=='article','choice saved')
        pg.screenshot(path='/tmp/t191_%s.png'%('hi' if hi else 'en'))
        pg.evaluate("h=>{editor.innerHTML=h.replace('It adds to the evidence from north Indian colleges.','We found that poor sleep was common.');argRun()}",DOC); pg.wait_for_timeout(400)
        ok(bands()==['done','done','done','now'],'no contribution: %s'%bands())
        pg.click("#argDocPick button:nth-child(1)"); pg.wait_for_timeout(400)
        ok(len(bands())==3 and pg.evaluate("studyGet().argDoc")=='','back to thesis')
        ok(not [e for e in errs if e[0]=='pageerror'],'no page errors %s'%errs[:2]); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
