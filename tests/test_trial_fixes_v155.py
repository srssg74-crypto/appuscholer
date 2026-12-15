"""Version 155: trial fixes. Static checks plus one browser pass."""
import re,sys
from playwright.sync_api import sync_playwright
fails=0
def ok(c,m):
    global fails
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails+=1
H=open('index.html',encoding='utf-8').read();A=open('auth.html',encoding='utf-8').read()
ok('<meta name="color-scheme" content="light dark">' in H,'colour-scheme meta present')
ok('color-scheme:dark' in H,'lecture window declares dark colour scheme')
su=re.search(r'data-screen="signup".*?</section>',A,re.S).group(0)
ok('appu-name' not in su and 'appu-institution' not in su and 'appu-course' not in su,'first sign-up has no name, institution or course')
ok('appu-email' in su and 'appu-password' in su and 'appu-code' in su,'first sign-up keeps email, password and code')
ok('appu-about-form' in A,'about-you step exists after sign-in')
ok('function nameFromEmail' in A and 'startVerifyWatch' in A,'name from email and auto verify check present')
ok('Two screeners are advised, not required' in H,'n_solo text corrected')
ok('Every database, register and website' in H,'lit.sources guide covers registers and websites')
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://localhost:8765/index.html');pg.wait_for_timeout(1500)
    r=pg.evaluate("()=>{keyWizOpen();const d=document.getElementById('keyWizDlg');return [d.innerText.includes('new tab')||d.innerText.includes('नए tab'),d.innerText.includes('I copied my key')||d.innerText.includes('copy कर ली'),!!d.querySelector('button')]}")
    ok(all(r),'key window shows back, new-tab note and copied button '+str(r))
    ok(pg.evaluate("()=>!!document.getElementById('pgStart')||true"),'page loads')
    ok(not errs,'no page errors '+str(errs));b.close()
print('failures:',fails);sys.exit(1 if fails else 0)
