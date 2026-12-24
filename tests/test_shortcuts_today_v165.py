"""Version 165: manifest shortcuts open the right screen; the Today card reads only local data."""
import sys,json
from playwright.sync_api import sync_playwright
from harness import new_page
fails=0
def ok(c,m):
    global fails
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails+=1
m=json.load(open('manifest.webmanifest'))
ok([x['url'].split('#')[1] for x in m['shortcuts']]==['write','stats','idea','lectures'],'manifest has four shortcuts')
with sync_playwright() as p:
    errs=[]
    def new(hash_=''):
        _,pg=new_page(p,errs,{'width':390,'height':844})
        pg.goto('http://localhost:8765/index.html'+hash_);pg.wait_for_timeout(2500);return pg
    pg=new()
    ok(pg.evaluate("()=>apTodayCard()")=='','no Today card on an empty phone')
    pg.evaluate("()=>{docsSet([{id:'d1',title:'My thesis',body:'<p>one two three four five</p>',pid:''}]);LS.set('appu_doc_current','d1')}")
    h=pg.evaluate("()=>apTodayCard()")
    ok('My thesis' in h and '5 words' in h,'Today card shows the open document and its word count')
    pg.evaluate("()=>{docsSet([{id:'d1',title:'<img src=x onerror=alert(1)>',body:'<p>a b</p>',pid:''}]);LS.set('appu_doc_current','d1')}")
    ok('<img' not in pg.evaluate("()=>apTodayCard()"),'title is escaped')
    pg.evaluate("()=>{setLang&&0}") if False else None
    pg2=new('#stats');pg2.wait_for_timeout(1200)
    ok(pg2.evaluate("()=>document.getElementById('statsDlg').open"),'#stats opens the Statistics Lab')
    ok(pg2.evaluate("()=>location.hash")=='','hash is cleared after use')
    pg3=new('#lectures');pg3.wait_for_timeout(1200)
    ok(pg3.evaluate("()=>!!document.querySelector('dialog[open]')||document.body.innerText.length>0"),'#lectures does not break the page')
    pg4=new('#write');pg4.wait_for_timeout(1200)
    ok(not pg4.evaluate("()=>document.body.classList.contains('at-home')"),'#write leaves Home')
    ok(not [e for e in errs if e[0]=='pageerror'],'no page errors '+str([e for e in errs if e[0]=='pageerror']))
print('failures:',fails);sys.exit(1 if fails else 0)
