"""Version 176: the student notes the theory each paper used; My papers counts them."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def P(c,extra=None):
    d={'cid':c,'author':'A'+c+', B.','year':'2020','title':'Paper '+c,'type':'Journal article','scr':{'st':'included'}}
    d.update(extra or {}); return d
LIB=[P('a'),P('b',{'mp_theory':'social  exchange theory; JD-R'}),P('c',{'mp_theory':'None'}),P('d'),P('e',{'mp_theory':'Hidden theory','scr':{'st':'excluded'}})]
os.makedirs('/tmp/v176',exist_ok=True)
with sync_playwright() as p:
    errs=[]
    for w,h in ((1366,900),(390,760)):
        b,pg=harness.new_page(p,errs,{'width':w,'height':h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
        pg.evaluate("LS.set(pkey('appu_citations'),%r);LS.set('appu_bb_out','1');LS.set('appu_ol_tab','papers');if(innerWidth<700)calmPhGo('write')"%json.dumps(LIB))
        pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(500)
        pg.evaluate("mpToggle('a')"); pg.wait_for_timeout(300)
        box='#mpList .mp-row[data-cid=a] input.mp-thin'
        pg.fill(box,'Social Exchange Theory'); pg.wait_for_timeout(900)
        t=pg.inner_text('#mpTh')
        ok('2 of 4 papers' in t and 'JD-R: 1 of 4' in t,'%d: same theory counted together: %s'%(w,t))
        ok('3 of 4' in t and 'no theory in 1' in t and 'Hidden' not in t,'%d: noted and none counted, excluded paper left out'%w)
        ok(pg.evaluate("citGetLib().find(x=>x.cid==='a').mp_theory")=='Social Exchange Theory','%d: saved on the paper'%w)
        ok(pg.evaluate("document.querySelectorAll('#mpThOpts option').length")==2,'%d: names offered again'%w)
        pg.evaluate("mpSearch('jd-r')"); ok(pg.evaluate("[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)")==['b'],'%d: search finds a theory'%w); pg.evaluate("mpSearch('')")
        with pg.expect_download() as dl: pg.evaluate("mpExport()")
        csv=open(dl.value.path(),encoding='utf-8-sig').read()
        ok('Theory used' in csv and 'Social Exchange Theory' in csv,'%d: in the evidence table'%w)
        ok('mp_' not in pg.evaluate("getEditorHTML()"),'%d: nothing enters the document'%w)
        pg.evaluate("mpTheory('b','<img src=x onerror=window.__p=1>\"',true)"); pg.wait_for_timeout(300)
        ok(not pg.evaluate("!!window.__p") and pg.evaluate("!document.querySelector('#mpTh img')"),'%d: typed text stays text'%w)
        pg.screenshot(path='/tmp/v176/%d.png'%w); b.close()
    ok(not [e for e in errs if 'pageerror' in str(e).lower()],'no page errors '+str(errs[:2]))
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
