"""Version 193: the student explains the study in plain words; code marks long words and reads it with a device voice."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
FAKE="""(()=>{window.__said=[];window.__cancels=0;const vs=[{lang:'en-IN',localService:true},{lang:'hi-IN',localService:false}];
window.SpeechSynthesisUtterance=function(t){this.text=t};
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{getVoices:()=>vs,speak:u=>window.__said.push(u.text),cancel:()=>{window.__cancels++},addEventListener(){}}})})()"""
T="We ask university students about sleep. The PSQI measures it. <b>Do</b> tired people worry more?"
with sync_playwright() as p:
    for vp,hi in (({'width':1366,'height':900},False),({'width':390,'height':844},True)):
        errs=[]; b,pg=harness.new_page(p,errs,vp)
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        if hi: pg.evaluate("(()=>{studyHi=()=>true})()")
        pg.evaluate(FAKE); pg.evaluate("tmOpen()")
        pg.fill('#tmText',T); pg.wait_for_timeout(200)
        m=pg.evaluate("[...document.querySelectorAll('#tmMarked mark')].map(x=>x.textContent)")
        ok(m==['university','PSQI'],'long word and short form marked: %s'%m)
        ok(pg.evaluate("!document.querySelector('#tmMarked b')"),'student text is escaped')
        ok('15' in pg.inner_text('#tmTime'),'word count: '+pg.inner_text('#tmTime'))
        ok(pg.evaluate("studyGet().story")==T,'saved with the study')
        pg.click('#tmPlay'); ok(len(pg.evaluate("__said"))==3,'read sentence by sentence: %s'%pg.evaluate("__said"))
        ok(pg.evaluate("__cancels")<=3,'stopping other voices does not loop: %s'%pg.evaluate("__cancels"))
        pg.screenshot(path='/tmp/t193_%s.png'%('hi' if hi else 'en'))
        pg.evaluate("(()=>{__cancels=0})()"); pg.click('#tmClose'); pg.wait_for_timeout(200)
        ok(pg.evaluate("__cancels")==1 and pg.evaluate("_tmOn")==False,'closing stops the voice')
        pg.evaluate("tmOpen()"); ok(pg.input_value('#tmText')==T,'text returns on reopening')
        pg.fill('#tmText','हम नींद के बारे में पूछेंगे।'); pg.evaluate("__said.length=0"); pg.click('#tmPlay')
        ok(pg.evaluate("__said")==[],'an online-only voice is never used')
        ok(pg.evaluate("tmSyl('students')")==2 and pg.evaluate("tmSyl('population')")==4,'syllable count')
        ok(not [e for e in errs if e[0]=='pageerror'],'no page errors %s'%errs[:2]); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
