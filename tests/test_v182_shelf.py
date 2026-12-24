"""Version 182: a shelf in My papers for papers that are not for this study."""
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
LIB=[P('a',{'mp_theory':'JD-R','mp_read':'2026-12-01'}),P('b',{'mp_theory':'JD-R'})]
os.makedirs('/tmp/v182',exist_ok=True)
with sync_playwright() as p:
    for w,h in ((1366,900),(390,760)):
        errs=[]; b,pg=harness.new_page(p,errs,{'width':w,'height':h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500); pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
        pg.evaluate("LS.set(pkey('appu_citations'),%r);LS.set('appu_bb_out','1');LS.set('appu_ol_tab','papers');if(innerWidth<700)calmPhGo('write')"%json.dumps(LIB))
        pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(500)
        ids="[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)"
        pg.evaluate("mpToggle('a')"); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#mpList .mp-park').click()"); pg.wait_for_timeout(300)
        ok(pg.evaluate(ids)==['b'],'%d shelved paper leaves the list'%w)
        ok(pg.evaluate("citGetLib().length")==2 and pg.evaluate("citGetLib().find(x=>x.cid==='a').mp_shelf")==True,'%d still in the library'%w)
        t=pg.inner_text('#mpRoot')
        ok('not for this study (1)' in t.lower() and '1 of 1 paper' in t and 'Included (1)' in t,'%d shelf counted apart'%w)
        pg.evaluate("document.querySelector('.mp-shelf').open=true"); pg.wait_for_timeout(200)
        pg.screenshot(path='/tmp/v182/%d.png'%w)
        with pg.expect_download() as dl: pg.evaluate("mpExport()")
        ok('"shelf"' in open(dl.value.path(),encoding='utf-8-sig').read(),'%d marked in the evidence table'%w)
        pg.evaluate("mpShelve('b',true)"); pg.wait_for_timeout(300)
        ok('on the shelf below' in pg.inner_text('#mpList'),'%d empty list points to the shelf'%w)
        pg.evaluate("mpShelve('a',false);mpShelve('b',false)"); pg.wait_for_timeout(300)
        ok(pg.evaluate(ids)==['a','b'] and pg.evaluate("!document.querySelector('.mp-shelf')"),'%d brought back'%w)
        pg.evaluate("editor.innerHTML='<p></p>';mpShelve('a',true)")
        pg.evaluate("(()=>{const r=document.createRange();r.selectNodeContents(editor.querySelector('p'));const s=getSelection();s.removeAllRanges();s.addRange(r);mpCite('a');bbOutlineRender()})()"); pg.wait_for_timeout(400)
        print('  cited html:',pg.evaluate("editor.innerHTML")[:160])
        ok('shelf is still cited' in pg.inner_text('#mpRoot'),'%d warns when a shelved paper is cited'%w)
        ok(not [e for e in errs if e[0]=='pageerror'],'%d no page errors %s'%(w,errs[:2])); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
