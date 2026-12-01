"""Version after 1 Dec 2026: the AI quote rewrite is switched off. Tapping a quote shows no rewrite button, and sqRewrite changes nothing."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
Q="Students who slept less than six hours reported the highest anxiety scores of the whole sample."
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true")
    ok(J("SQ_REWRITE")==False,'the rewrite switch is off')
    J("document.getElementById('editor').innerHTML='<p>My sentence. <span class=\"sq\" data-orig=\"x\">\u201c%s\u201d</span></p>'"%Q)
    J("window._aiCalled=0;window.callAI=async()=>{window._aiCalled++;return 'Those who got under six hours of sleep scored highest.'};true")
    pg.click('#editor span.sq'); pg.wait_for_timeout(200)
    ok(J("!document.getElementById('sqBar')||document.getElementById('sqBar').style.display!=='block'"),'tapping a quote shows no rewrite button')
    J("window._sqSpan=document.querySelector('#editor span.sq');sqRewrite()"); pg.wait_for_timeout(300)
    ok(J("document.querySelectorAll('#editor span.sq').length")==1,'the quote stays a quote')
    ok(J("window._aiCalled")==0,'no AI call is made')
    ok('rewrite another author' in J("document.documentElement.innerHTML"),'the help says the app does not rewrite for the student')
    ok(not [e for e in errors if e[0]=='pageerror'],'no page errors %s'%errors[:3])
    b.close()
print('FAILURES:',len(fails)); sys.exit(1 if fails else 0)
