"""Version 220: the edge script (edge/worker.js) and the page under the strict policy it sends.
What is checked:
 - each page's policy copy in the edge script equals that page's <meta> policy (no drift);
 - the header policy has a fresh nonce, no 'unsafe-inline' for scripts, frame-ancestors, and keeps every other rule;
 - common headers on every answer; the policy and nonces only on web pages; two answers never share a nonce;
 - in a real browser behind the edge script: the app starts with no policy violation, a planted inline script does not
   run, inline click handlers still work, and the print windows print without a script of their own."""
import sys, os, re, json, subprocess, time, urllib.request, socket
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

def node(js):
    r = subprocess.run(['node', '--input-type=module', '-e', js], cwd=ROOT, capture_output=True, text=True, timeout=60)
    if r.returncode: raise RuntimeError(r.stderr[:600])
    return r.stdout

class _Scripts(HTMLParser):
    """Counts the real <script> elements of a page (not text that only looks like one inside a script)."""
    def __init__(self): super().__init__(); self.inline = []; self.external = 0
    def handle_starttag(self, tag, attrs):
        if tag != 'script': return
        a = dict(attrs)
        if 'src' in a: self.external += 1
        else: self.inline.append(a)
def scripts_of(html):
    p = _Scripts(); p.feed(html); return p

PAGES = ['index.html', 'auth.html', 'admin.html', 'form.html', 'kit.html']
def meta_policy(p):
    t = open(os.path.join(ROOT, p), encoding='utf-8').read()
    return re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)"', t).group(1)

# 1. copies match the pages
pol = json.loads(node("import {POLICIES} from './edge/worker.js';console.log(JSON.stringify(POLICIES))"))
for p in PAGES:
    ok(pol.get('/' + p) == meta_policy(p), p + ': the edge copy of the policy equals the page\'s own policy')

# 2. header policy shape
def directives(s): return {x.split(' ')[0]: x for x in [y.strip() for y in s.split(';') if y.strip()]}
hp = json.loads(node("import {POLICIES,headerPolicy} from './edge/worker.js';const o={};for(const k in POLICIES)o[k]=headerPolicy(POLICIES[k],'NONCE123');console.log(JSON.stringify(o))"))
for p in PAGES:
    d = directives(hp['/' + p]); m = directives(meta_policy(p))
    ok("'nonce-NONCE123'" in d['script-src'] and "'unsafe-inline'" not in d['script-src'], p + ': script-src has the nonce and no unsafe-inline')
    ok(d.get('script-src-attr') == "script-src-attr 'unsafe-inline'", p + ': inline click handlers stay allowed until they are converted')
    ok(d.get('frame-ancestors') == "frame-ancestors 'self'", p + ': only this site may frame the page')
    same = all(d[k] == m[k] for k in m if k != 'script-src')
    ok(same and all(k in d for k in m), p + ': every other rule is carried over unchanged')
try:
    node("import {headerPolicy} from './edge/worker.js';headerPolicy(\"default-src 'self'; script-src 'self'\",'x')"); ok(False, 'a policy without unsafe-inline to replace is refused')
except RuntimeError: ok(True, 'a policy without unsafe-inline to replace is refused')

# 3. the handler itself, with a stand-in origin and a stand-in rewriter that records the selector
out = json.loads(node(r"""
import w from './edge/worker.js';import {SCRIPT_SELECTOR,POLICIES} from './edge/worker.js';
let sel=null;
globalThis.HTMLRewriter=class{on(s,h){sel=s;this.h=h;return this}transform(r){const n=[];this.h.element({setAttribute(k,v){n.push(v)}});r.__n=n[0];return r}};
globalThis.fetch=async(rq)=>{const u=new URL(rq.url).pathname;
 if(u.endsWith('.js'))return new Response('x',{headers:{'content-type':'application/javascript'}});
 return new Response('<html></html>',{headers:{'content-type':'text/html; charset=utf-8'}})};
const a=await w.fetch(new Request('https://app.appuscholar.com/'));const b=await w.fetch(new Request('https://app.appuscholar.com/index.html'));
const c=await w.fetch(new Request('https://app.appuscholar.com/backend.js'));const z=await w.fetch(new Request('https://app.appuscholar.com/nothing'));
const g=(r,k)=>r.headers.get(k);
console.log(JSON.stringify({sel,selOk:sel===SCRIPT_SELECTOR,
 n1:a.__n,n2:b.__n,csp1:g(a,'content-security-policy'),csp2:g(b,'content-security-policy'),cspJs:g(c,'content-security-policy'),cspZ:g(z,'content-security-policy'),
 hsts:g(a,'strict-transport-security'),hstsJs:g(c,'strict-transport-security'),nos:g(c,'x-content-type-options'),ref:g(a,'referrer-policy'),perm:g(a,'permissions-policy')}))
"""))
ok(out['sel'] == 'script:not([src])', 'the rewriter targets only scripts without a src')
ok(out['n1'] and out['n2'] and out['n1'] != out['n2'], 'two answers get two different nonces')
ok(out['n1'] in out['csp1'] and out['n2'] in out['csp2'], 'each answer\'s header carries the nonce that was put on its scripts')
ok(out['cspJs'] is None, 'a script file gets no page policy')
ok(out['csp1'] and 'frame-ancestors' in out['cspZ'] and "'unsafe-inline'" not in directives(out['cspZ'])['script-src'], 'an unknown page gets the strictest copy')
ok(out['hsts'] and out['hstsJs'] and 'includeSubDomains' not in out['hsts'], 'HSTS on every answer, and not on other names of the domain')
ok(out['nos'] == 'nosniff' and out['ref'] and 'camera=()' in out['perm'], 'no-sniff, referrer and permissions headers are sent')

# 3b. cases the review raised: 304, HEAD, redirects, extensionless paths, cache headers, a broken policy
o2 = json.loads(node(r"""
import w from './edge/worker.js';
globalThis.HTMLRewriter=class{on(s,h){this.h=h;return this}transform(r){return r}};
let mode='page';
globalThis.fetch=async(rq)=>{
 if(mode==='304')return new Response(null,{status:304,headers:{'content-type':'text/html','etag':'"a"'}});
 if(mode==='redirect')return new Response(null,{status:301,headers:{'location':'https://app.appuscholar.com/x'}});
 return new Response('<html></html>',{headers:{'content-type':'text/html','etag':'"a"','last-modified':'x','content-length':'13','cache-control':'max-age=600'}})};
const g=(r,k)=>r.headers.get(k);
const page=await w.fetch(new Request('https://app.appuscholar.com/admin'));
mode='304';const nm=await w.fetch(new Request('https://app.appuscholar.com/',{headers:{'if-none-match':'"a"'}}));
mode='page';const hd=await w.fetch(new Request('https://app.appuscholar.com/',{method:'HEAD'}));
mode='redirect';const rd=await w.fetch(new Request('https://app.appuscholar.com/admin'));
console.log(JSON.stringify({adminCsp:g(page,'content-security-policy'),etag:g(page,'etag'),lm:g(page,'last-modified'),cl:g(page,'content-length'),cc:g(page,'cache-control'),
 nmStatus:nm.status,nmCsp:g(nm,'content-security-policy'),nmHsts:g(nm,'strict-transport-security'),hdCsp:g(hd,'content-security-policy'),rdStatus:rd.status,rdCsp:g(rd,'content-security-policy')}))
"""))
ok('identitytoolkit.googleapis.com' in (o2['adminCsp'] or ''), '/admin without .html gets the admin page policy, not the strictest copy')
ok(o2['etag'] is None and o2['lm'] is None and o2['cl'] is None and o2['cc'] == 'no-cache', 'a page with a fresh nonce is never revalidated against the host\'s ETag')
ok(o2['nmStatus'] == 304 and o2['nmCsp'] is None and o2['nmHsts'], 'a 304 carries no new policy, so an old body never meets a new nonce')
ok(o2['hdCsp'] is None, 'a HEAD answer carries no policy')
ok(o2['rdStatus'] == 301 and o2['rdCsp'] is None, 'a redirect passes through with no policy')
o3 = json.loads(node(r"""
import w from './edge/worker.js';
globalThis.HTMLRewriter=class{on(){return this}transform(r){return r}};
globalThis.fetch=async()=>new Response('ok',{headers:{'content-type':'text/html'}});
const orig=globalThis.crypto;Object.defineProperty(globalThis,'crypto',{value:{getRandomValues(){throw new Error('no random')}},configurable:true});
let r;try{r=await w.fetch(new Request('https://app.appuscholar.com/'));console.log(JSON.stringify({status:r.status,body:await r.text()}))}catch(e){console.log(JSON.stringify({threw:String(e)}))}
"""))
ok(o3.get('status') == 200 and o3.get('body') == 'ok', 'if a nonce cannot be made, the page is served as it is and never left blank (%s)' % o3)

# 4. real browser behind the edge script
PORT = 8766
proc = subprocess.Popen(['node', 'tests/edge_emulator.mjs', str(PORT)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
try:
    for _ in range(50):
        try: socket.create_connection(('127.0.0.1', PORT), 0.2).close(); break
        except OSError: time.sleep(0.1)
    base = 'http://localhost:%d/' % PORT
    r1 = urllib.request.urlopen(base + 'index.html'); h1 = r1.read().decode('utf-8'); c1 = r1.headers['Content-Security-Policy']
    h2 = urllib.request.urlopen(base + 'index.html').headers['Content-Security-Policy']
    n1 = re.search(r"'nonce-([^']+)'", c1).group(1); n2 = re.search(r"'nonce-([^']+)'", h2).group(1)
    ok(n1 != n2, 'served twice, the page gets a new nonce each time')
    sc = scripts_of(h1)
    ok(len(sc.inline) >= 5 and all(x.get('nonce') == n1 for x in sc.inline), 'every inline script in the served page carries its nonce (%d of them), and script files are left alone' % len(sc.inline))
    ok(h1.count('<script nonce=') == len(sc.inline), 'no script written inside a string was given a nonce')
    for p in ['auth.html', 'admin.html', 'form.html', 'kit.html']:
        pr = urllib.request.urlopen(base + p); t = pr.read().decode('utf-8'); n = re.search(r"'nonce-([^']+)'", pr.headers['Content-Security-Policy']).group(1)
        sp = scripts_of(t)
        ok(len(sp.inline) >= 1 and all(x.get('nonce') == n for x in sp.inline), p + ': its inline scripts carry the nonce of its own header (%d)' % len(sp.inline))

    with sync_playwright() as p:
        errs = []
        b, pg = harness.new_page(p, errs); pg.set_default_timeout(20000)
        pg.context.add_init_script("window.print=function(){window.__printed=(window.__printed||0)+1}")
        pg.goto(base + 'index.html'); pg.wait_for_timeout(2500)
        csp = [e for e in errs if 'Content Security Policy' in e[1] or 'Content-Security-Policy' in e[1]]
        ok(pg.evaluate("typeof APP_VERSION") == 'number', 'the app starts behind the strict policy')
        ok(not csp, 'no policy violation while the app starts (%s)' % [c[1][:120] for c in csp][:3])
        pg.evaluate("window.__h=0;const bt=document.createElement('button');bt.id='edgeBtn';bt.setAttribute('onclick','window.__h=1');document.body.appendChild(bt);")
        pg.click('#edgeBtn', force=True); pg.wait_for_timeout(150)
        ok(pg.evaluate("window.__h") == 1, 'an inline click handler still runs')
        before = len(errs)
        pg.evaluate("const s=document.createElement('script');s.textContent='window.__pwn=1';document.body.appendChild(s)"); pg.wait_for_timeout(300)
        ok(pg.evaluate("window.__pwn") is None, 'a script planted into the page does not run')
        ok(any('inline script' in e[1] or 'script-src' in e[1] for e in errs[before:]), 'the browser reports the planted script as blocked')
        ok(pg.evaluate("document.querySelectorAll('script:not([src])[nonce]').length") >= 4, 'the page\'s own inline scripts kept running with their nonce')
        # print windows
        pg.evaluate("window.confirm=()=>true")
        popup_msgs = []
        pg.context.on('page', lambda q: q.on('console', lambda m: popup_msgs.append(m.text)))
        with pg.context.expect_page() as pop:
            pg.evaluate("prOpen().then(()=>prPrint())")
        w = pop.value; w.wait_for_timeout(1500)
        ok('PROCESS RECEIPT' in (w.evaluate("document.getElementById('t')&&document.getElementById('t').textContent") or ''), 'the printed receipt shows its text')
        ok((w.evaluate("window.__printed") or 0) == 1, 'the receipt print is started by the page, not by a script inside the window')
        ok(not [m for m in popup_msgs if 'Content Security Policy' in m or 'Content-Security-Policy' in m], 'no policy error came from the print window (%s)' % popup_msgs[:2])
        ok(pg.evaluate("[pzPrint,sharePdf,ssPrint,prPrint].every(f=>f.toString().indexOf('window.print()')<0)"), 'none of the four print functions writes a script into its window')
        b.close()
finally:
    proc.terminate()
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
