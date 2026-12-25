"""Version 188: read my writing aloud, on this device only. Reads paragraph by paragraph from the cursor (or only the
selection), marks the paragraph being read, and uses only voices the device provides (localService). With only an
online voice, nothing is read and the student is told why. Pause, speed, Stop, Escape and typing all work."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
FAKE = r"""
window.__said=[];window.__voices=[{name:'Local English',lang:'en-IN',localService:true},{name:'Google Hindi',lang:'hi-IN',localService:false}];
Object.defineProperty(window,'SpeechSynthesisUtterance',{configurable:true,writable:true,value:function(t){this.text=t}});
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{_q:[],_t:0,speaking:false,getVoices(){return window.__voices},addEventListener(){},removeEventListener(){},
  speak(u){window.__said.push([u.text,u.voice&&u.voice.name,u.rate]);clearTimeout(this._t);this._t=setTimeout(()=>{if(!window.__hold)u.onend&&u.onend()},40)},
  cancel(){clearTimeout(this._t)},pause(){},resume(){}}});
"""
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.add_init_script(FAKE)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Read';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("""editor.innerHTML='<h1>Chapter 1</h1><p>First paragraph here. It has two sentences.</p><p>Second paragraph.</p><p>Third paragraph.</p>';editor.dispatchEvent(new Event('input',{bubbles:true}))""")
    # cursor in the second paragraph
    J("(()=>{const p=editor.querySelectorAll('p')[1];const r=document.createRange();r.setStart(p.firstChild,3);r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r)})()")
    J("__hold=true;rdStart()"); pg.wait_for_timeout(300)
    ok(J("RDA.on") and J("!!document.getElementById('rdBar')"), 'reading starts with a control bar')
    ok(J("editor.querySelector('.rd-now')&&editor.querySelector('.rd-now').textContent") == 'Second paragraph.', 'it starts at the paragraph with the cursor and marks it')
    ok(J("__said[0]") == ['Second paragraph.', 'Local English', 1], 'it uses the offline English voice: %s' % J("__said[0]"))
    J("__hold=false"); J("__said.length=0;RDA.run++;rdNext()"); pg.wait_for_timeout(600)
    ok(not J("RDA.on") and not J("!!document.getElementById('rdBar')") and not J("!!editor.querySelector('.rd-now')"), 'at the end it stops, removes the bar and the mark')
    ok(J("editor.innerHTML").find('rd-now') < 0 and J("editor.innerHTML").find('class=""') < 0, 'the document is left exactly as it was')
    # selection only
    J("__said.length=0;(()=>{const p=editor.querySelectorAll('p')[0];const r=document.createRange();r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();s.addRange(r)})()")
    J("rdStart()"); pg.wait_for_timeout(500)
    ok([x[0] for x in J("__said")] == ['First paragraph here.', 'It has two sentences.'], 'a selection reads only the selection, sentence by sentence: %s' % J("__said"))
    # Hindi with only an online voice: nothing read
    J("""editor.innerHTML='<p>यह मेरा पहला अनुच्छेद है।</p>';editor.dispatchEvent(new Event('input',{bubbles:true}))""")
    J("getSelection().removeAllRanges();__said.length=0;rdStart()"); pg.wait_for_timeout(400)
    ok(J("__said.length") == 0 and not J("RDA.on"), 'with only an online Hindi voice nothing is sent or read')
    t = J("(document.querySelector('.toast')||document.getElementById('toast')||{}).textContent||''")
    ok('offline' in t or 'never sent' in t, 'the student is told why: %s' % t[:80])
    J("__voices.push({name:'Local Hindi',lang:'hi-IN',localService:true});__said.length=0;__hold=true;rdStart()"); pg.wait_for_timeout(300)
    ok(J("__said[0]") and J("__said[0][1]") == 'Local Hindi', 'with an offline Hindi voice, Hindi is read with it')
    # pause, speed, typing and Escape
    J("rdPause()"); ok(J("RDA.paused") and 'Go on' in J("document.getElementById('rdBar').innerText"), 'Pause shows "Go on"')
    J("__said.length=0;rdPause()"); pg.wait_for_timeout(100); ok(J("__said.length") == 1, 'Go on carries on reading')
    J("__said.length=0;rdSetRate('0.8')"); pg.wait_for_timeout(100); ok(J("__said[0][2]") == 0.8 and J("localStorage.getItem('appu_rdrate')") == '0.8', 'speed changes and is remembered')
    J("editor.dispatchEvent(new Event('input',{bubbles:true}))"); ok(not J("RDA.on"), 'typing stops the reading')
    J("rdStart()"); pg.wait_for_timeout(200); pg.keyboard.press('Escape'); ok(not J("RDA.on"), 'Escape stops the reading')
    # the final-read button
    J("subOpen('review','F4')"); pg.wait_for_timeout(300)
    ok('Read my writing aloud' in J("document.getElementById('f4Read').innerText"), 'the final read offers "Read my writing aloud"')
    J("[...document.querySelectorAll('#f4Read button')].find(x=>x.textContent.indexOf('Read my writing')>=0).click()"); pg.wait_for_timeout(300)
    ok(J("RDA.on") and not J("document.getElementById('subDlg').open"), 'the button closes the step and starts reading')
    J("rdStop()")
    real = [e for e in errors if 'favicon' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
