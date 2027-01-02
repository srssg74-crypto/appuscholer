"""Version 223: the screens for sharing one paper with a supervisor (student dialog, supervisor page) and the server calls behind them.
All of it stays hidden while SHARING_ENABLED in sharing-core.js is false. With the switch forced on in the test, and the server
calls replaced by a recording stand-in, the screens do what they say and show every typed word as plain text, never as markup."""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
def rd(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()

ix, be, sh, ui, sw, core = rd('index.html'), rd('backend.js'), rd('shared.html'), rd('sharing-ui.js'), rd('sw.js'), rd('sharing-core.js')
# ---- static
ok('SHARING_ENABLED = false' in core, 'the switch is still off')
for name in ['createShare', 'listMyShares', 'getShare', 'listShareComments', 'addShareComment', 'deleteShare']:
    m = re.search(r'\b' + name + r'\(([^)]*)\) \{ return \(async\(\)=>\{try\{sharingOn\(\);', be)
    ok(m is not None, 'backend.' + name + ' stops first while the switch is off')
ok("'./sharing-core.js'" in sw, 'the service worker keeps the small checking file')
ok('innerHTML' not in ui and 'insertAdjacentHTML' not in ui and 'document.write' not in ui, 'the student dialog never builds markup from text')
ok('innerHTML' not in sh.split('<script type="module">')[1] and 'document.write' not in sh, 'the supervisor page never builds markup from text')
ok('noindex' in sh and 'no-referrer' in sh, 'the supervisor page is kept out of search and sends no referrer')
ok("frame-src https://appuscholar.firebaseapp.com" in sh and 'connect-src' in sh, 'the supervisor page has a strict policy')
ok('SHARING_ENABLED===true' in ix.replace(' ', ''), 'the Share button shows only when the switch is true')


def real_backend(pg):
    """Runs the real backend.js in the page, with the three Firebase files replaced by small recording stand-ins."""
    names = {}
    src = rd('backend.js')
    for m in re.finditer(r"import \{([^}]*)\} from '(https://www\.gstatic\.com/firebasejs/11\.10\.0/[a-z-]+\.js)'", src):
        names[m.group(2)] = [x.strip() for x in m.group(1).split(',') if x.strip()]
    mod = "const G=globalThis;G.__fb=G.__fb||{writes:[],batches:[],deleted:[],where:null,comments:23,tokenRefreshed:false};\n"
    mod += "export const Timestamp={fromMillis:ms=>({ms}),fromDate:d=>({ms:d.getTime()})};export const serverTimestamp=()=>'SERVER_TS';export const increment=n=>n;\n"
    mod += "export const getApps=()=>[];export const initializeApp=()=>({});\n"
    mod += "export const getAuth=()=>({currentUser:{uid:'u1',email:'s@x.edu',emailVerified:true,reload:async()=>{},getIdToken:async()=>{G.__fb.tokenRefreshed=true}}});\n"
    mod += "export const getFirestore=()=>({});export const collection=(...a)=>({path:a.slice(1).join('/')});export const doc=(...a)=>a[0]&&a[0].path!==undefined?{id:'NEW1234567890',path:a[0].path}:{id:a[a.length-1],path:a.slice(1).join('/')};\n"
    mod += "export const setDoc=async(r,d)=>{G.__fb.writes.push({path:r.path,d})};export const deleteDoc=async r=>{G.__fb.deleted.push(r.path)};\n"
    mod += "export const where=(...a)=>({w:a});export const query=(c,...q)=>({c,q});export const limit=n=>({lim:n});export const orderBy=(...a)=>({o:a});\n"
    mod += "export const getDocs=async q=>{const w=(q.q||[]).find(x=>x.w);if(w)G.__fb.where=w.w;if(q.c&&/comments$/.test(q.c.path)){const n=Math.min(10,G.__fb.comments);G.__fb.comments-=n;const docs=Array.from({length:n},(_,i)=>({id:'c'+i,ref:{path:q.c.path+'/c'+i},data:()=>({})}));return {empty:n===0,docs}}return {empty:true,docs:[]}};\n"
    mod += "export const getDoc=async()=>{throw Object.assign(new Error('x'),{code:'permission-denied'})};\n"
    mod += "export const writeBatch=()=>{const ops=[];return {delete:r=>ops.push(r),set(){},update(){},commit:async()=>{G.__fb.batches.push(ops.length)}}};\n"
    mod += "export const runTransaction=async f=>f({});export const onAuthStateChanged=()=>()=>{};\n"
    for n in ['createUserWithEmailAndPassword','sendEmailVerification','signInWithEmailAndPassword','signOut','reload','getIdToken','EmailAuthProvider','reauthenticateWithCredential','deleteUser','sendPasswordResetEmail','setPersistence','browserSessionPersistence']:
        mod += "export const %s=()=>{};\n" % n
    pg.context.route(re.compile(r'https://www\.gstatic\.com/firebasejs/11\.10\.0/.*'), lambda r: r.fulfill(status=200, content_type='application/javascript', body=mod))
    return pg.evaluate("""async () => {
      const out = {off: []}; const m = await import('./backend.js'); const b = m.appuBackend;
      await b.init({apiKey:'k',projectId:'p',appId:'a'});
      const on = window.AppuSharing.SHARING_ENABLED === true;
      const calls = [() => b.createShare({title:'T',text:'x',supervisorEmail:'a@b.co'}), () => b.listMyShares(), () => b.getShare('abcdefghij12'), () => b.listShareComments('abcdefghij12'), () => b.addShareComment('abcdefghij12','hi'), () => b.deleteShare('abcdefghij12')];
      if (!on) { for (const f of calls) { try { await f(); out.off.push('no error'); } catch (e) { out.off.push(e.code); } } return out; }
      const F = globalThis.__fb;
      await b.createShare({title:'T',text:'x',supervisorEmail:' A@B.Co ',days:85});
      const w = F.writes.pop(); out.create = {keys:Object.keys(w.d), createdAt:w.d.createdAt, schemaVersion:w.d.schemaVersion, ownerUid:w.d.ownerUid, supervisorEmail:w.d.supervisorEmail, tokenRefreshed:F.tokenRefreshed, expiresDays:(w.d.expiresAt.ms-Date.now())/86400000};
      await b.addShareComment('abcdefghij12','hello'); const c = F.writes.pop(); out.comment = {keys:Object.keys(c.d), createdAt:c.d.createdAt};
      await b.listMyShares(); out.list = {where:F.where};
      F.batches.length = 0; await b.deleteShare('abcdefghij12'); out.delete = {batches:F.batches.slice(), last:F.deleted[F.deleted.length-1].startsWith('shares/abcdefghij12') && !/comments/.test(F.deleted[F.deleted.length-1]) ? 'share' : 'other'};
      try { await b.getShare('bad id!'); out.get = {bad:'no error'}; } catch (e) { out.get = {bad:e.code}; }
      return out; }""")

BASE = harness.BASE.rsplit('/', 1)[0] + '/'
STUB = r"""
window.__calls=[];window.__shares=[{id:'abcdefghij12',title:'<b>Chapter 1</b>',supervisorEmail:'sup@x.edu',createdAtMs:Date.now(),expiresAtMs:Date.now()+5*86400000}];
window.__coms=[{id:'c1',text:'<img src=x onerror="window.__xss=1"> fix this',mine:false,atMs:Date.now()}];
const fake={
 createShare:async i=>{window.__calls.push(['create',i]);return 'NEWID123456789'},
 listMyShares:async()=>window.__shares.slice(),
 listShareComments:async id=>window.__coms.slice(),
 addShareComment:async(id,t)=>{window.__calls.push(['comment',id,t]);window.__coms.push({id:'c2',text:t,mine:true,atMs:Date.now()});return true},
 deleteShare:async id=>{window.__calls.push(['delete',id]);window.__shares=[];return true}
};
window.acctBackend=async()=>fake;window.acctSession=async()=>({state:window.__state||'ready'});
window.confirm=()=>true;
"""
with sync_playwright() as p:
    errors = []
    b, pg = harness.new_page(p, errors)
    pg.goto(harness.BASE); pg.wait_for_function("typeof shareOpen==='function' && typeof editor!=='undefined' && editor")
    pg.wait_for_timeout(800)
    ok(pg.evaluate("!!window.AppuSharing && window.AppuSharing.SHARING_ENABLED===false"), 'the app has the checking file and the switch is off')
    pg.evaluate("shareOpen()")
    ok(pg.evaluate("!document.getElementById('shareSupBtn')"), 'switch off: the Share dialog has no supervisor button')
    pg.evaluate("shareClose()")
    pg.evaluate("supOpen()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("!document.getElementById('shareSupDlg') && !window.AppuSharingUI && !document.querySelector('script[src=\"sharing-ui.js\"]')"), 'switch off: the supervisor screen cannot be opened or even fetched')
    # backend call stops when off: import the real module with a stub Firebase is not possible offline, so the guard text was checked above.

    ok(pg.evaluate("Object.isFrozen(window.AppuSharing) && Object.isFrozen(window.AppuSharing.LIMITS)"), 'the checking file and its limits are frozen')
    real_off = real_backend(pg)
    ok(all(v == 'SHARING_OFF' for v in real_off['off']), 'switch off: all six real server calls refuse at once ' + str(real_off['off']))
    b.close()

    # ---- switch on (the test serves the checking file with the switch turned on)
    errors = []
    b, pg = harness.new_page(p, errors)
    pg.context.route(BASE + 'sharing-core.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=core.replace('SHARING_ENABLED = false', 'SHARING_ENABLED = true')))
    pg.goto(harness.BASE); pg.wait_for_function("typeof shareOpen==='function' && typeof editor!=='undefined' && editor")
    pg.wait_for_timeout(800)
    pg.evaluate(STUB)
    real_on = real_backend(pg)
    w = real_on['create']
    ok(sorted(w['keys']) == sorted(['ownerUid','supervisorEmail','title','text','createdAt','expiresAt','schemaVersion']) and w['createdAt'] == 'SERVER_TS' and w['schemaVersion'] == 1 and w['ownerUid'] == 'u1', 'the real createShare writes exactly the keys the server rules require')
    ok(w['supervisorEmail'] == 'a@b.co' and w['tokenRefreshed'], 'the email is lower-cased and the sign-in token is refreshed first')
    ok(0 < w['expiresDays'] <= 85.01, 'the expiry is at most 85 days ahead')
    c = real_on['comment']
    ok(sorted(c['keys']) == sorted(['uid','text','createdAt','schemaVersion']) and c['createdAt'] == 'SERVER_TS', 'the real addShareComment writes exactly the keys the server rules require')
    ok(real_on['list']['where'] == ['ownerUid', '==', 'u1'], 'the real listMyShares asks only for the signed-in student\'s own shares')
    ok(real_on['delete']['batches'] == [10, 10, 3] and real_on['delete']['last'] == 'share', 'the real deleteShare removes comments ten at a time, then the share')
    ok(real_on['get']['bad'] == 'SHARE_GONE', 'the real getShare answers a bad id with one plain code')
    pg.evaluate("editor.innerHTML='<p>First paragraph of the paper.</p><p>Second paragraph.</p>'")
    pg.evaluate("shareOpen()")
    ok(pg.evaluate("!!document.getElementById('shareSupBtn')"), 'switch on: the Share dialog shows the supervisor button')
    pg.click('#shareSupBtn'); pg.wait_for_selector('#shareSupDlg[open]', timeout=5000)
    pg.wait_for_function("document.querySelector('#shareSupList [data-share]')")
    ok(pg.inner_text('#shareSupList [data-share] div') == '<b>Chapter 1</b>' and pg.evaluate("document.querySelectorAll('#shareSupList b').length===0"), 'a title with markup shows as plain text')
    ok('30' in pg.evaluate("document.getElementById('shareSupDays').selectedOptions[0].textContent"), 'the default keep time is 30 days')
    ok(pg.evaluate("[...document.querySelectorAll('#shareSupDays option')].map(o=>+o.value).every(n=>n>=1&&n<=89)"), 'no keep time above 89 days is offered')
    # invalid email
    pg.fill('#shareSupEmail', 'not-an-email'); pg.check('#shareSupOk'); pg.click('#shareSupSend')
    ok('valid email address' in pg.inner_text('#shareSupMsg') and pg.evaluate("window.__calls.length===0"), 'a bad email is refused before anything is sent, in plain words')
    # unticked box
    pg.fill('#shareSupEmail', ' Sup@X.edu '); pg.uncheck('#shareSupOk'); pg.click('#shareSupSend')
    ok(pg.evaluate("window.__calls.length===0") and 'Tick the box' in pg.inner_text('#shareSupMsg'), 'without the participant-data tick nothing is sent')
    # good send
    pg.check('#shareSupOk'); pg.select_option('#shareSupDays', '14'); pg.click('#shareSupSend')
    pg.wait_for_function("window.__calls.length===1")
    call = pg.evaluate("window.__calls[0]")
    ok(call[0] == 'create' and call[1]['supervisorEmail'].strip() == 'Sup@X.edu' and call[1]['days'] == 14 and 'First paragraph' in call[1]['text'] and 'Second paragraph' in call[1]['text'], 'the paper text, email and days go to the server call')
    ok('<p>' not in call[1]['text'], 'the text sent is plain text, without markup')
    pg.wait_for_function("document.getElementById('shareSupMsg').textContent.includes('shared.html#NEWID123456789')")
    ok('shared.html#NEWID123456789' in pg.inner_text('#shareSupMsg') and pg.evaluate("document.querySelector('#shareSupMsg code').textContent.startsWith(location.origin)"), 'the link to give the supervisor is shown, on this site')
    # comments
    pg.click('#shareSupList [data-share] >> text=Comments')
    pg.wait_for_function("document.querySelector('#shareSupList [data-share] textarea')")
    ok(pg.evaluate("window.__xss===undefined && !document.querySelector('#shareSupList img')"), 'a comment with markup does not run and shows as text')
    ok('fix this' in pg.inner_text('#shareSupList [data-share]'), 'the comment text is shown')
    pg.fill('#shareSupList [data-share] textarea', 'Thanks, will fix.'); pg.click('#shareSupList [data-share] >> text=Post')
    pg.wait_for_function("window.__calls.some(c=>c[0]==='comment')")
    ok(pg.evaluate("window.__calls.find(c=>c[0]==='comment')[2]")=='Thanks, will fix.', 'a reply goes to the server call')
    # delete
    pg.click('#shareSupList [data-share] >> text=Take back')
    pg.wait_for_function("window.__calls.some(c=>c[0]==='delete')")
    ok(pg.evaluate("window.__calls.find(c=>c[0]==='delete')[1]")=='abcdefghij12', 'taking a copy back calls the delete')
    pg.wait_for_function("document.querySelector('#shareSupList').textContent.includes('Nothing sent yet')")
    ok(pg.evaluate("!document.querySelector('#shareSupList [data-share]')"), 'the list then shows nothing sent')
    # signed out
    pg.evaluate("document.getElementById('shareSupDlg').close(); window.__state='signedOut'; window.__calls=[]")
    pg.evaluate("shareOpen()"); pg.click('#shareSupBtn'); pg.wait_for_selector('#shareSupDlg[open]')
    pg.wait_for_function("document.getElementById('shareSupSend').disabled")
    ok('sign in' in pg.inner_text('#shareSupMsg').lower(), 'signed out: the screen says to sign in first and Send is disabled')
    # Hindi mode
    pg.evaluate("document.getElementById('shareSupDlg').close(); window.__state='ready'; window.__calls=[]; window.__shares=[{id:'abcdefghij12',title:'T',supervisorEmail:'sup@x.edu',createdAtMs:1,expiresAtMs:Date.now()+86400000}]")
    pg.evaluate("window.AppuSharingUI.open({hi:true,backend:acctBackend,session:acctSession,getText:()=>'text',getTitle:()=>'T'})")
    pg.wait_for_function("document.querySelector('#shareSupList [data-share]')")
    row = pg.inner_text('#shareSupList [data-share]')
    ok('supervisor' in pg.inner_text('#shareSupDlg h2') and 'भेजें' in pg.inner_text('#shareSupDlg h2'), 'Hindi mode: the dialog title is in Hindi')
    ok(re.search(r'sup@x\.edu को · .* तक', row) is not None, 'Hindi mode: the row reads "email को · date तक"')
    pg.fill('#shareSupEmail', ''); pg.check('#shareSupOk'); pg.click('#shareSupSend')
    ok(re.search(r'[\u0900-\u097F]', pg.inner_text('#shareSupMsg')) is not None and 'missing' not in pg.inner_text('#shareSupMsg'), 'Hindi mode: a refused form is explained in Hindi, with no raw English code')
    ok(pg.evaluate("[...document.querySelectorAll('#shareSupList [data-share] button')].every(b=>/T/.test(b.getAttribute('aria-label')||''))"), 'each row button names its paper for a screen reader')
    bad = [e for e in errors if e[0] in ('pageerror',) or (e[0]=='console.error' and 'sharing' in e[1].lower())]
    ok(not bad, 'no page error from the sharing screens ' + str(bad[:2]))
    b.close()

    # ---- supervisor page, with a stand-in backend module and the switch turned on by rewriting the checking file
    FAKE_BE = """
    const st = JSON.parse(sessionStorage.getItem('fake')||'{}');
    export const appuBackend = {
      init: async()=>{}, 
      onSessionChange: async cb => { setTimeout(()=>cb({state: st.state||'ready'}),10); return ()=>{} },
      getShare: async id => { if(st.gone) { const e=new Error('SHARE_GONE'); e.code='SHARE_GONE'; throw e } return {id,title:'<i>Thesis</i> draft',text:'Line one <img src=x onerror="window.__xss=1">\\nLine two',ownerUid:'o',supervisorEmail:'sup@x.edu',mine:false,createdAtMs:Date.now(),expiresAtMs:Date.now()+86400000} },
      listShareComments: async()=> JSON.parse(sessionStorage.getItem('coms')||'[]'),
      addShareComment: async (id,t)=>{ const a=JSON.parse(sessionStorage.getItem('coms')||'[]'); a.push({id:'n',text:t,mine:true,atMs:Date.now()}); sessionStorage.setItem('coms',JSON.stringify(a)); sessionStorage.setItem('posted',t); return true }
    };"""
    def sup_page(state=None, switch_on=True, gone=False, hash_='#abcdefghij12'):
        b2 = p.chromium.launch(); c2 = b2.new_context(service_workers='block'); harness.prepare(c2)
        def be_route(r): r.fulfill(status=200, content_type='application/javascript', body=FAKE_BE)
        def core_route(r):
            body = core.replace('SHARING_ENABLED = false', 'SHARING_ENABLED = ' + ('true' if switch_on else 'false'))
            r.fulfill(status=200, content_type='application/javascript', body=body)
        c2.route(BASE + 'backend.js', be_route); c2.route(BASE + 'sharing-core.js', core_route)
        c2.add_init_script("sessionStorage.setItem('fake', %s)" % json.dumps(json.dumps({'state': state or 'ready', 'gone': gone})))
        pg2 = c2.new_page(); errs = []
        pg2.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg2.goto(BASE + 'shared.html' + hash_); pg2.wait_for_timeout(900)
        return b2, pg2, errs
    b2, pg2, errs = sup_page(switch_on=False)
    ok('not open yet' in pg2.inner_text('#state'), 'supervisor page, switch off: says sharing is not open')
    ok(pg2.is_hidden('#view'), 'supervisor page, switch off: shows no paper'); b2.close()
    b2, pg2, errs = sup_page(state='signedOut')
    ok('Sign in' in pg2.inner_text('#state') and pg2.evaluate("!!document.querySelector('#state a[href=\"./auth.html\"]')"), 'supervisor page, signed out: links to sign in'); b2.close()
    for stt, frag in [('unverified', 'Verify your email'), ('needsInvite', 'invite code'), ('blocked', 'suspended or has ended')]:
        b2, pg2, errs = sup_page(state=stt)
        ok(frag in pg2.inner_text('#state') and pg2.is_hidden('#view'), 'supervisor page, state ' + stt + ': its own plain message'); b2.close()
    b2, pg2, errs = sup_page(hash_='#bad')
    ok('not available' in pg2.inner_text('#state'), 'supervisor page, bad link: says it is not available'); b2.close()
    b2, pg2, errs = sup_page(gone=True)
    ok('not available' in pg2.inner_text('#state') and 'email' in pg2.inner_text('#state'), 'supervisor page, gone or not allowed: one plain message, no detail'); b2.close()
    b2, pg2, errs = sup_page()
    ok(pg2.is_visible('#view') and pg2.inner_text('#title') == '<i>Thesis</i> draft', 'supervisor page: title shows as plain text')
    ok('Line two' in pg2.inner_text('#paper') and pg2.evaluate("!document.querySelector('#paper img') && window.__xss===undefined"), 'supervisor page: paper text shows as plain text and nothing runs')
    pg2.fill('#reply', ''); pg2.click('#post')
    ok('1 to 4000' in pg2.inner_text('#msg'), 'supervisor page: an empty comment is refused')
    pg2.fill('#reply', 'Please add the aims.'); pg2.click('#post'); pg2.wait_for_function("document.querySelector('#comments .com')")
    ok(pg2.evaluate("sessionStorage.getItem('posted')") == 'Please add the aims.' and 'Please add the aims.' in pg2.inner_text('#comments'), 'supervisor page: a comment is posted and shown')
    pg2.evaluate("location.hash='#zzzzzzzzzz99'"); pg2.wait_for_function("document.getElementById('title') && document.readyState==='complete'"); pg2.wait_for_timeout(900)
    ok(pg2.evaluate("document.getElementById('reply').value===''") and pg2.is_visible('#view'), 'supervisor page: a second link in the same tab reloads the page, so no stale comment box')
    ok(pg2.evaluate("document.getElementById('paper').getAttribute('role')")=='region', 'supervisor page: the paper is a labelled region')
    ok(not errs, 'supervisor page: no page error ' + str(errs[:2])); b2.close()

print('ALL PASSED' if not fails else 'FAILED', fails)
sys.exit(1 if fails else 0)
