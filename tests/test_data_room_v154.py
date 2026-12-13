"""Version 154: participant data room and the security fixes from the 8 Dec code review."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import harness
harness._ensure_server()
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

SRC = open(os.path.join(os.path.dirname(__file__), '..', 'index.html'), encoding='utf-8').read()
TRANSCRIPT = "Interviewer: how did you feel on the first day at the hostel. Participant seven: honestly I felt very alone and I cried in the bathroom because nobody spoke to me"
HI_LINE = "मुझे पहले दिन बहुत अकेलापन लगा और मैं किसी से बात नहीं कर पाई क्योंकि सब लोग अपने समूह में व्यस्त थे"

# static checks on the page source
ok(not re.search(r"\\\\''\+\s*esc(HTML|Attr)\(", SRC), 'no quoted handler argument is escaped with escHTML or escAttr')
ok(not re.search(r"JSON\.stringify\([^)]*\)\.replace\(/\"/g,'&quot;'\)", SRC), 'no JSON string is escaped with only a quote replacement')
ok("kit=1" not in open(os.path.join(os.path.dirname(__file__), '..', 'kit.html'), encoding='utf-8').read(), 'the kit page no longer links with ?kit=1')

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs)
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url) if not r.url.startswith('http://localhost') and not r.url.startswith('data:') else None)
    pg.goto(harness.BASE); pg.wait_for_timeout(1800)
    pg.evaluate("window.confirm=()=>true")
    # two documents: one interview, one ordinary
    pg.evaluate("""(()=>{const mk=(id,t,b)=>({id:id,title:t,body:b,updated:Date.now()});
      docsSet([mk('dI','Interview 7','<p>%s</p><p>%s</p>'),mk('dN','My chapter','<p>This chapter explains the sampling plan in plain words and gives the reasons for it.</p>')]);
      docSetCurrent('dI');docRenderList();setEditorHTML(docsGet()[0].body)})()""" % (TRANSCRIPT, HI_LINE))
    ok(pg.evaluate("!document.body.classList.contains('ptd-room')"), 'an unmarked document opens in the normal screen')
    ok(pg.evaluate("getComputedStyle(document.querySelector('.toolbar .ai-btn')).display")!='none', 'the AI buttons show on an unmarked document')
    pg.evaluate("ptdToggle()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.body.classList.contains('ptd-room')"), 'marking turns the room on')
    ok(pg.evaluate("[...document.querySelectorAll('.toolbar .ai-btn')].every(b=>getComputedStyle(b).display==='none')"), 'every AI button is hidden, not greyed')
    ok(pg.evaluate("[...document.querySelectorAll('#aiPane .panel>*')].filter(e=>e.id!=='ptdAiNote').every(e=>getComputedStyle(e).display==='none')"), 'the AI pane shows only the participant data line')
    ok('No AI can read it' in pg.evaluate("document.getElementById('ptdBanner').textContent"), 'the banner says no AI can read it')
    ok(pg.evaluate("docsGetRaw().find(d=>d.id==='dI').pd===1"), 'the mark is saved on the document')
    # guard
    g = lambda s: pg.evaluate("(s)=>{try{ptdGuard(s);return 'ok'}catch(e){return e.message}}", s)
    ok(g("Please summarise this: " + "honestly I felt very alone and I cried in the bathroom").startswith('Stopped'), 'a prompt holding 8 words from the transcript is stopped')
    ok(g("honestly I felt very alone and I").startswith('ok'), 'seven shared words go through')
    ok(g("Explain the difference between a mean and a median for a psychology student.")=='ok', 'a prompt with no overlap goes through')
    ok(g("Translate: " + HI_LINE).startswith('Stopped'), 'a Hindi line from the transcript is stopped')
    ok(g("HONESTLY, i felt VERY alone -- and I cried in the bathroom!").startswith('Stopped'), 'case and punctuation do not hide a match')
    pg.evaluate("setEditorHTML('<p>Fresh unsaved words typed in the interview right now about the village school and the teacher</p>')")
    ok(g("the interview right now about the village school and the teacher").startswith('Stopped'), 'words typed but not yet saved are covered')
    pg.evaluate("setEditorHTML(docsGet()[0].body)")
    # callAI itself
    r = pg.evaluate("""(async()=>{window._n=0;const o=callAIOnce;try{await callAI('Fix the grammar: %s')}catch(e){return e.message}return 'sent'})()""" % TRANSCRIPT[40:130].replace("'", "\\'"))
    ok(r.startswith('Stopped'), 'callAI refuses before any request is made: %s' % r[:60])
    ok(not [u for u in reqs if re.search(r'generativelanguage|api\.openai|api\.anthropic|groq\.com|openrouter|mistral', u)], 'no request left for any AI provider')
    # entry points
    pg.evaluate("window._calls=0;const f=window.callAI;window.callAI=async function(p){if(/^Continue this writing/.test(String(p)))window._calls++;return 'x'}")
    pg.evaluate("continueWriting()"); pg.wait_for_timeout(200)
    c = pg.evaluate("window._calls")
    ok(c==0, 'Continue writing does nothing on participant data (%s calls, current doc %s)' % (c, pg.evaluate("docCurrentId()+':'+ptdIsOn()")))
    # dictionary + dictation
    before = len(reqs)
    pg.evaluate("dictGo('lonely')"); pg.wait_for_timeout(500)
    ok(not [u for u in reqs[before:] if re.search(r'wiktionary|dictionaryapi', u)], 'the dictionary makes no request on participant data')
    pg.evaluate("window._st=0;const s=window.showToast;window.showToast=function(m){window._st=m;return s&&s(m)};dictStart()")
    ok('participant data' in str(pg.evaluate("window._st")).lower(), 'dictation is refused on participant data')
    # writing sample not kept
    pg.evaluate("docSaveBody(getEditorHTML())")
    ok(pg.evaluate("(()=>{try{return !writingSamplesGet()['dI']}catch(e){return true}})()"), 'a marked document is not kept as a writing sample')
    # nothing leaves while the coding tool is open on the transcript
    reqs.clear()
    pg.evaluate("showTool('qual')"); pg.wait_for_timeout(2500)
    ok(pg.evaluate("!!document.querySelector('#qualBody,#qualTool,[id^=qual]')"), 'the coding tool opened')
    ok(len(reqs)==0, 'zero outside requests while the coding tool is open: %s' % reqs[:3])
    # unmark
    pg.evaluate("try{closeTool&&closeTool()}catch(e){}")
    pg.evaluate("ptdToggle()"); pg.wait_for_timeout(200)
    ok(pg.evaluate("!document.body.classList.contains('ptd-room')&&!document.getElementById('ptdBanner')"), 'unmarking brings the AI buttons back')
    ok(g(TRANSCRIPT[30:120])=='ok', 'an unmarked document is no longer guarded')
    # fallback is opt-in
    pg.evaluate("LS.rm('appu_ai_fallback')")
    ok(pg.evaluate("aiFallbackOn()")==False, 'AI fallback to another provider is off by default')
    pg.evaluate("LS.set('appu_ai_fallback','1')")
    ok(pg.evaluate("aiFallbackOn()")==True, 'and on when the student turns it on')
    # kit pass gone
    pg.evaluate("LS.set('appu_kitpass','1')")
    ok(pg.evaluate("kitPassOn()")==False and pg.evaluate("LS.get('appu_kitpass')")in(None,''), 'an old kit pass no longer lets anyone in and is cleared')
    # plain backup leaves out the form key
    pg.evaluate("LS.set('appu_sfkey_scratch','{\"v\":1}')")
    ok(pg.evaluate("'appu_sfkey_scratch' in backupCollect(true)")==False, 'a plain backup holds no form key')
    ok(pg.evaluate("'appu_sfkey_scratch' in backupCollect()")==True, 'a locked backup still holds it')
    # key lock
    r = pg.evaluate("""(async()=>{const a=await lockKey('secret','pw-pw-pw-pw',600000);const o=await lockKey('old','pw-pw-pw-pw');
      let bad='no';try{await unlockKeyBlob(a.split('.').slice(0,3).join('.')+'.5','pw-pw-pw-pw')}catch(e){bad='yes'}
      return [a.split('.').length,await unlockKeyBlob(a,'pw-pw-pw-pw'),o.split('.').length,await unlockKeyBlob(o,'pw-pw-pw-pw'),bad]})()""")
    ok(r==[4,'secret',3,'old','yes'], 'a new key lock uses 600,000 rounds, an old one still opens, a bad count is refused: %s' % r)
    pg.evaluate("""(()=>{for(const id of ['sfPass1','sfPass2']){let e=document.getElementById(id);if(!e){e=document.createElement('input');e.id=id;document.body.appendChild(e)}e.value='short-pass-1'.slice(0,11)}})()""")
    pg.evaluate("window._st=0;sfSetup()"); pg.wait_for_timeout(300)
    ok('12' in str(pg.evaluate("window._st")), 'an 11-character form password is refused')
    ok(not [e for e in errs if e[0] in ('pageerror',)], 'no page errors %s' % [e for e in errs if e[0]=='pageerror'][:2])
    b.close()
sys.exit(1 if fails else 0)
