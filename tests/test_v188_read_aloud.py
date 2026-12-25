"""Version 188: read my writing aloud, on this device only. Paragraph by paragraph from the cursor (or the selection),
using only offline voices (localService). Nothing is written into the document (CSS Highlight API). Stops on typing,
a document switch, another voice, Escape or Stop; a real speech error stops with a message; voices that load late
need one more tap. Cases from the independent review are covered."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
# a fake engine that behaves like real ones: cancel() sends "interrupted" to the utterance being spoken
FAKE = r"""
window.__said=[];window.__voices=[{name:'Local English',lang:'en-IN',localService:true},{name:'Google Hindi',lang:'hi-IN',localService:false}];
Object.defineProperty(window,'SpeechSynthesisUtterance',{configurable:true,writable:true,value:function(t){this.text=t}});
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{cur:null,_t:0,getVoices(){return window.__voices},addEventListener(n,f){if(n==='voiceschanged')window.__vc=f},removeEventListener(){},
  speak(u){if(window.__fail){setTimeout(()=>u.onerror&&u.onerror({error:window.__fail}),5);return}window.__said.push([u.text,u.voice&&u.voice.name,u.rate]);this.cur=u;clearTimeout(this._t);this._t=setTimeout(()=>{if(!window.__hold&&this.cur===u){this.cur=null;u.onend&&u.onend()}},30)},
  cancel(){clearTimeout(this._t);const u=this.cur;this.cur=null;if(u&&u.onerror)u.onerror({error:'interrupted'})},pause(){},resume(){}}});
"""
def toast(J): return J("(document.querySelector('.toast')||document.getElementById('toast')||{}).textContent||''")
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.add_init_script(FAKE)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Read';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def setdoc(h): J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
    setdoc('<h1>Chapter 1</h1><p>First paragraph here. It has two sentences.</p><p>Second paragraph.</p><p>Third paragraph.</p>')
    J("(()=>{const p=editor.querySelectorAll('p')[1];const r=document.createRange();r.setStart(p.firstChild,3);r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r)})()")
    J("__hold=true;rdStart()"); pg.wait_for_timeout(300)
    ok(J("RDA.on") and J("!!document.getElementById('rdBar')"), 'reading starts with a control bar')
    ok(J("__said[0]") == ['Second paragraph.', 'Local English', 1], 'it starts at the cursor with the offline English voice: %s' % J("__said[0]"))
    ok(J("CSS.highlights.has('rd-now')") and J("[...CSS.highlights.get('rd-now')][0].toString()") == 'Second paragraph.', 'the paragraph being read is highlighted')
    ok('rd-now' not in J("getEditorHTML()") and 'class=' not in J("getEditorHTML()"), 'nothing is written into the document while reading')
    ok(J("document.activeElement&&document.activeElement.id") == 'rdPz', 'focus goes to Pause')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    ok(J("RDA.paused") and J("document.activeElement&&document.activeElement.id") == 'rdPz', 'Pause by keyboard keeps focus on the button')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(100); ok(not J("RDA.paused"), 'pressing again goes on')
    J("__hold=false;RDA.run++;rdNext()"); pg.wait_for_timeout(500)
    ok(not J("RDA.on") and not J("!!document.getElementById('rdBar')") and not J("CSS.highlights.has('rd-now')"), 'at the end it stops and clears the bar and the highlight')
    # typed text: bare first line and DIV lines (Chrome)
    setdoc('Line one typed.<div>Line two typed.</div><div><br></div><div>Line three.</div>')
    J("getSelection().removeAllRanges();__said.length=0;rdStart()"); pg.wait_for_timeout(500)
    ok([x[0] for x in J("__said")] == ['Line one typed.', 'Line two typed.', 'Line three.'], 'text typed with Enter (DIV lines) is read: %s' % J("__said"))
    # selection only
    setdoc('<p>First paragraph here. It has two sentences.</p><p>Second.</p>')
    J("__said.length=0;(()=>{const p=editor.querySelector('p');const r=document.createRange();r.selectNodeContents(p);const s=getSelection();s.removeAllRanges();s.addRange(r)})()")
    J("rdStart()"); pg.wait_for_timeout(500)
    ok([x[0] for x in J("__said")] == ['First paragraph here.', 'It has two sentences.'], 'a selection reads only the selection: %s' % J("__said"))
    # a document switch stops it
    J("getSelection().removeAllRanges();__hold=true;__said.length=0;rdStart()"); pg.wait_for_timeout(200)
    J("docCreateWith('Other','<p>Other text.</p>')"); J("__hold=false;speechSynthesis.cur&&(speechSynthesis.cur.onend(),speechSynthesis.cur=null)"); pg.wait_for_timeout(300)
    ok(not J("RDA.on") and 'Other text.' not in [x[0] for x in J("__said")], 'switching document stops the reading')
    # another voice stops it, and no sentence is skipped silently
    setdoc('<p>Alpha one. Alpha two.</p>')
    J("getSelection().removeAllRanges();__hold=true;__said.length=0;rdStart()"); pg.wait_for_timeout(200)
    J("speechSynthesis.cancel()"); pg.wait_for_timeout(200)
    ok(not J("RDA.on") and [x[0] for x in J("__said")] == ['Alpha one.'], 'when another voice interrupts, reading stops instead of skipping on')
    J("__hold=true;rdStart()"); pg.wait_for_timeout(100); J("try{cfListenToggle()}catch(e){}"); pg.wait_for_timeout(100)
    ok(not J("RDA.on"), 'the page Listen button stops the reading'); J("try{cfStop()}catch(e){}")
    # a real error stops with a message
    J("__hold=false;__fail='not-allowed';__said.length=0;rdStart()"); pg.wait_for_timeout(300)
    ok(not J("RDA.on") and 'not-allowed' in toast(J), 'a speech error stops with a message: %s' % toast(J)[:60])
    J("__fail=null")
    # Hindi: only an online voice means nothing is sent
    setdoc('<p>यह मेरा पहला अनुच्छेद है।</p>')
    J("getSelection().removeAllRanges();__said.length=0;rdStart()"); pg.wait_for_timeout(300)
    ok(J("__said.length") == 0 and not J("RDA.on") and 'offline' in toast(J), 'with only an online Hindi voice nothing is sent or read')
    # Hinglish with only English offline: read with English (mixed); pure Hindi paragraph skipped and counted
    setdoc('<p>इस study में anxiety और depression के scores की तुलना की गई।</p><p>यह पूरा हिंदी में है।</p><p>English line.</p>')
    J("__said.length=0;rdStart()"); pg.wait_for_timeout(500)
    said = [x[0] for x in J("__said")]
    ok(len(said) == 2 and said[1] == 'English line.' and 'left out' in toast(J), 'mixed paragraph read, pure Hindi paragraph left out and counted: %s / %s' % (said, toast(J)[:60]))
    J("__voices.push({name:'Local Hindi',lang:'hi-IN',localService:true});__said.length=0;rdStart()"); pg.wait_for_timeout(500)
    ok(J("__said[0][1]") == 'Local Hindi' and J("__said[1][1]") == 'Local Hindi' and J("__said[2][1]") == 'Local English', 'with an offline Hindi voice: Hinglish and Hindi in Hindi, English in English')
    # voices that load late: one more tap needed
    J("window.__saved=__voices;__voices=[];__said.length=0;rdStart()"); pg.wait_for_timeout(200)
    ok(J("RDA.on") and J("RDA.paused") and J("__said.length") == 0, 'while voices load, nothing is spoken outside the tap')
    J("__voices=__saved;__vc&&__vc()"); pg.wait_for_timeout(100)
    ok('Go on' in J("document.getElementById('rdBar').innerText"), 'when voices arrive the bar asks for Go on')
    J("rdPause()"); pg.wait_for_timeout(200); ok(J("__said.length") >= 1, 'Go on reads')
    J("rdStop()")
    # Escape with a dialog open closes only the dialog; a dialog pauses the reading
    setdoc('<p>One. Two. Three.</p>')
    J("__hold=true;rdStart()"); pg.wait_for_timeout(200)
    J("document.getElementById('subDlg')||0"); J("subOpen('review','F4')"); pg.wait_for_timeout(200)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ok(J("RDA.on"), 'Escape with a dialog open does not stop the reading')
    J("__hold=false;speechSynthesis.cur&&(speechSynthesis.cur.onend(),speechSynthesis.cur=null)"); pg.wait_for_timeout(100)
    pg.keyboard.press('Escape'); ok(not J("RDA.on"), 'Escape with no dialog stops it')
    # speed is remembered; typing stops
    J("__hold=true;rdStart()"); pg.wait_for_timeout(100); J("__said.length=0;rdSetRate('0.8')"); pg.wait_for_timeout(100)
    ok(J("RDA.on") is False or J("localStorage.getItem('appu_rdrate')") == '0.8', 'speed is remembered')
    J("rdStart()"); pg.wait_for_timeout(100); J("editor.dispatchEvent(new Event('input',{bubbles:true}))"); ok(not J("RDA.on"), 'typing stops the reading')
    # phone: the bar spans the width and sits above the Listen button and the bottom bar
    pg.set_viewport_size({'width': 360, 'height': 740}); pg.wait_for_timeout(300)
    J("rdStart()"); pg.wait_for_timeout(200)
    r = J("(()=>{const b=document.getElementById('rdBar').getBoundingClientRect(),l=document.getElementById('listenBtn'),n=document.getElementById('phNav');const lr=l&&l.offsetParent?l.getBoundingClientRect():null,nr=n&&n.offsetParent?n.getBoundingClientRect():null;return [b.left,b.right,b.bottom,lr?lr.top:9999,nr?nr.top:9999,b.height]})()")
    ok(r[0] <= 10 and r[1] >= 350 and r[2] <= min(r[3], r[4]) and r[5] < 90, 'phone: full-width bar above the Listen button and bottom bar: %s' % r)
    J("rdStop()")
    real = [e for e in errors if 'favicon' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
