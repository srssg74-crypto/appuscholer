"""Version 185: cover-letter checklist and the after-rejection panel on step F4."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
os.makedirs('/tmp/v185',exist_ok=True)
with sync_playwright() as p:
    for w,h,lang in ((1366,900,'en'),(390,760,'hi')):
        errs=[]; b,pg=harness.new_page(p,errs,{'width':w,'height':h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        if lang=='hi': pg.evaluate("localStorage.setItem('appu_lang','hi')"); pg.evaluate("try{setLang('hi')}catch(e){}"); pg.wait_for_timeout(300)
        pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(300)
        pg.evaluate("subOpen('review')"); pg.wait_for_timeout(300)
        pg.evaluate("f4Go('F4')"); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.querySelectorAll('#f4Cover input').length")==7,'%s seven cover-letter lines'%lang)
        ok(pg.evaluate("!document.getElementById('f4Rej')"),'%s no rejection panel at first'%lang)
        pg.click('#f4Cover input >> nth=0'); pg.wait_for_timeout(200)
        ok(pg.evaluate("studyGet().write.F4.cover.new")==True,'%s tick saved'%lang)
        pg.evaluate("logAdd('submit')"); pg.wait_for_timeout(200)
        pg.evaluate("logCell('submit',0,'to','The Journal of X');logCell('submit',0,'st','Rejected')"); pg.wait_for_timeout(200)
        ok(pg.evaluate("!!document.getElementById('f4Rej')"),'%s panel appears on rejection'%lang)
        pg.evaluate("logAdd('submit');logCell('submit',1,'to','journal of x.')"); pg.wait_for_timeout(200)
        ok(pg.evaluate("!!document.getElementById('f4Again')"),'%s same journal again is pointed out'%lang)
        pg.evaluate("logCell('submit',1,'to','Another Journal')"); pg.wait_for_timeout(200)
        ok(pg.evaluate("!document.getElementById('f4Again')"),'%s different journal is not'%lang)
        pg.evaluate("document.getElementById('f4Rej').scrollIntoView()"); pg.wait_for_timeout(200)
        pg.screenshot(path='/tmp/v185/%d.png'%w)
        ok(pg.evaluate("(()=>{const m=document.getElementById('subMain');return m.scrollWidth<=m.clientWidth+1})()") or w>700,'%s no sideways scroll'%lang)
        pg.evaluate("document.querySelector('#f4Rej button').click()"); pg.wait_for_timeout(500)
        ok(pg.evaluate("!document.getElementById('cmtPaste').hidden && document.getElementById('cmtPasteFrom').value==='Editor'"),'%s opens the paste box for the editor'%lang)
        pg.fill('#cmtPasteT','1. The sample is small.\n2. State the hypotheses.'); pg.evaluate("cmtPasteAdd()"); pg.wait_for_timeout(300)
        pg.evaluate("f4Go('F4')"); pg.wait_for_timeout(300)
        ok('2' in pg.inner_text('#f4RejN'),'%s open comments counted: %s'%(lang,pg.inner_text('#f4RejN')))
        pg.evaluate("f4CoverClear()"); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.querySelectorAll('#f4Cover input:checked').length")==0,'%s ticks cleared'%lang)
        ok(not [e for e in errs if e[0]=='pageerror'],'%s no page errors %s'%(lang,errs[:2])); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
