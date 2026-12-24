"""Version 170: the guide page made from the gap card."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
os.makedirs('/tmp/v170',exist_ok=True)
Q='"Our sample came from one college only." (p. 7)'
def paper(i,t,s,m,lim): return "await shPut({id:'%s',title:'%s',file:'',size:0,added:'2026-12-24',pages:[],total:0,notes:[],cells:{'Sample':'%s','Method':'%s','Limitations the authors report':%r}});"%(i,t,s,m,lim)
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("openSaveAsProject();document.getElementById('sapName').value='Guide';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("shOpen()"); pg.wait_for_timeout(400)
    J("LS.set('appu_shelf_cols',JSON.stringify(['Sample','Method','Limitations the authors report']))")
    J("(async()=>{"+paper('a','Paper <A>','Adolescents','Survey',Q)+paper('b','Paper B','Adults','Interview','Not stated in the paper')+"await shRefresh();SH.tab='matrix';shRender()})()"); pg.wait_for_timeout(700)
    J("shGmPick(0,1)"); pg.wait_for_timeout(300)
    pg.fill('#shGmWords','Few studies <b>here</b> follow students over time.')
    with pg.expect_download() as d:
        pg.click('text=Save it as a file')
    path='/tmp/v170/guide.html'; d.value.save_as(path); h=open(path,encoding='utf-8').read()
    ok(d.value.suggested_filename=='gap_for_my_guide.html','file name')
    ok('Few studies &lt;b&gt;here&lt;/b&gt; follow' in h,'own words saved and escaped, even straight after typing')
    ok('Paper &lt;A&gt;' in h and 'one college only' in h and '(p. 7)' in h,'quote with its page')
    ok('<td class="pick">1</td>' in h,'chosen square marked')
    ok('From my matrix, for the papers in this square' in h and 'Paper B:' not in h,'filled square quotes its own papers')
    ok('I have not run the outside search yet' in h,'no search claimed when none was run')
    ok('signature' in h and 'Look for another gap' in h,'room for the guide')
    ok('<script' not in h and ' src=' not in h and '<link' not in h,'self-contained, no scripts')
    ok('aria-label="Appuscholar"' in h,'logo on by default')
    J("document.getElementById('rsLogo').checked=false")
    ok('aria-label="Appuscholar"' not in J("shGuideHTML(0,1,shGuideLogo())"),'logo can be switched off')
    ok('for all the papers' in J("shGuideHTML(0,0,false)"),'empty square says the quotes are from all papers')
    J("(()=>{const o=shGmStore(),A=shGmAxes(),k=shGmKey(A,0,1);o[k].out={q:'Adolescents Survey',all:12,rec:3,since:2023,on:'24 Dec 2026',close:[{t:'<img src=x onerror=1>',y:'2025'}]};LS.set('appu_gapcards',JSON.stringify(o));shRender()})()")
    pg.wait_for_timeout(300)
    ok('All years: 12' in J("document.getElementById('shGmOut').innerText"),'search result stays on the card')
    J("shGmAnswer('reach','yes')"); pg.wait_for_timeout(300)
    ok('All years: 12' in J("document.getElementById('shGmOut').innerText"),'and survives an answer')
    h=J("shGuideHTML(0,1,true)")
    ok('All years: 12' in h and '<img src=x' not in h,'search result on the page, escaped')
    w=b.new_page(); w.set_content(h); w.pdf(path='/tmp/v170/guide.pdf',format='A4'); w.set_viewport_size({'width':390,'height':1400}); w.screenshot(path='/tmp/v170/phone.png',full_page=True)
    ok(w.evaluate("document.documentElement.scrollWidth<=390"),'fits a phone screen')
    ok(not [e for e in errors if 'pageerror' in str(e).lower()],'no page errors '+str(errors[:2]))
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
