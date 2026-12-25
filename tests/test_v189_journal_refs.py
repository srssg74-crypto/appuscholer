"""Version 189: the submission step counts references from the target journal."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
DOC=('<h1>Paper</h1><p>Stress, 2020 is not a reference here.</p><h2>References</h2>'
 '<p>Rao, K. (2024). Sleep and stress. Stress and Health, 40(2), 1-9.</p>'
 '<p>Sen, A. (2009). Stress. Stress &amp; Health, 25, 4-8.</p>'
 '<p>Das, P. (2023). Work stress in nurses. Work &amp; Stress, 37(1), 2-5.</p>'
 '<p>Iyer, M. Stress and health in students. J Coll Health. 2022;70:11-9.</p>'
 '<h2>Appendix</h2><p>Stress and Health, 2025.</p>')
with sync_playwright() as p:
    for vp,hi in (({'width':1366,'height':900},False),({'width':390,'height':844},True)):
        errs=[]; b,pg=harness.new_page(p,errs,vp)
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        c=lambda n: pg.evaluate("([h,n])=>{const d=document.createElement('div');d.innerHTML=h;const c=f4JCount(f4Refs(d),n,2026);return [c.all,c.from,c.recent]}",[DOC,n])
        ok(c('Stress and Health')==[4,2,1],'name and & form, year window: %s'%c('Stress and Health'))
        ok(c('Stress')==[4,0,0],'a word inside a title or a longer name does not count: %s'%c('Stress'))
        ok(c('Work and Stress')==[4,1,1],'Work & Stress: %s'%c('Work and Stress'))
        ok(c('J Coll Health')==[4,1,1],'Vancouver style')
        if hi: pg.evaluate("(()=>{studyHi=()=>true})()")
        pg.evaluate("h=>{editor.innerHTML=h;const d=document.createElement('div');d.id='t189';d.style.cssText='position:fixed;left:0;top:0;width:100%;max-width:520px;background:#fff;color:#000;z-index:2147483647;padding:8px;box-sizing:border-box';d.innerHTML=wExtra2HTML('F4',studyGet());document.body.appendChild(d)}",DOC)
        pg.evaluate("(()=>{const i=document.getElementById('f4Jn');i.value='Indian Journal of Psychology';i.onchange()})()")
        out=pg.inner_text('#f4FitOut') if pg.query_selector('#f4FitOut') else ''
        ok(('इसे देखें' if hi else 'Look at this') in out,'zero note: '+out[:60])
        pg.evaluate("(()=>{const i=document.getElementById('f4Jn');i.value='Stress and Health';i.onchange()})()")
        out=pg.inner_text('#f4FitOut'); ok('2' in out and '4' in out,'count shown: '+out)
        ok(pg.evaluate("studyGet().write.F4.journal")=='Stress and Health','saved in the study')
        pg.screenshot(path='/tmp/t189_%s.png'%('hi' if hi else 'en'),clip={'x':0,'y':0,'width':min(vp['width'],520),'height':560})
        pg.evaluate("(()=>{editor.innerHTML='<p>nothing</p>';f4Journal('Stress')})()")
        ok(('नहीं मिली' if hi else 'No reference list') in pg.inner_text('#f4FitOut'),'no reference list')
        ok(not [e for e in errs if e[0]=='pageerror'],'no page errors %s'%errs[:2]); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
