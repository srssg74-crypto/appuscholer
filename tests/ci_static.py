"""Fast checks that need no browser. Run on every pull request (and locally: python3 tests/ci_static.py [base-ref]).
1. No new duplicate function names in index.html (one big script: a second 'function x' silently replaces the first).
2. APP_VERSION, APP_BUILD and the service-worker VER move together.
3. If index.html changed against the base, APP_VERSION is exactly one more than the base's.
4. No secrets: private keys, AI keys, GitHub tokens. The public Firebase web key is allowed.
"""
import re, sys, subprocess, collections, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def read(p): return open(os.path.join(ROOT,p),encoding='utf-8').read()
idx=read('index.html'); sw=read('sw.js')

# 1. duplicate function names; inner helpers that already repeat on purpose are listed here
KNOWN={'pt','walk','eff','inv','clean','flush','norm'}
c=collections.Counter(re.findall(r'(?m)(?:^|[;}\s])function\s+([A-Za-z_$][\w$]*)\s*\(',idx))
dups=sorted(k for k,v in c.items() if v>1 and k not in KNOWN)
ok(not dups,'no new duplicate function names %s'%dups[:10])

# 2. version numbers together
v=re.search(r'const APP_VERSION=(\d+);',idx); b=re.search(r"const APP_BUILD='([^']+)';",idx); s=re.search(r"VER\s*=\s*'appu-v(\d+)-([^']+)'",sw)
ok(bool(v and b and s),'APP_VERSION, APP_BUILD and sw.js VER found')
if v and b and s:
    ok(int(s.group(1))==int(v.group(1))+120,'sw.js VER number is APP_VERSION + 120 (%s vs %s)'%(s.group(1),v.group(1)))
    ok(s.group(2)==b.group(1),'sw.js VER build equals APP_BUILD (%s vs %s)'%(s.group(2),b.group(1)))

# 3. one step up against the base branch
base=sys.argv[1] if len(sys.argv)>1 else os.environ.get('BASE_REF','')
if base and v:
    try:
        changed=subprocess.run(['git','diff','--name-only',base,'--','index.html'],cwd=ROOT,capture_output=True,text=True).stdout.strip()
        old=subprocess.run(['git','show',base+':index.html'],cwd=ROOT,capture_output=True,text=True).stdout
        ov=re.search(r'const APP_VERSION=(\d+);',old)
        if changed and ov:
            ok(int(v.group(1))==int(ov.group(1))+1,'APP_VERSION is one step up from %s (%s -> %s)'%(base,ov.group(1),v.group(1)))
    except Exception as e:
        print('SKIP version step: %s'%e)

# 4. secrets
ALLOWED_KEYS={'AIzaSyCNHZo7tDWnHE6dVvkBvytheVITQa-1NHQ'}  # public Firebase web key, restricted by referrer
PAT=[(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----','private key'),(r'sk-ant-[A-Za-z0-9_-]{20,}','Anthropic key'),
     (r'\bsk-(?:proj-)?[A-Za-z0-9]{32,}','OpenAI-style key'),(r'\bgh[pousr]_[A-Za-z0-9]{30,}','GitHub token'),(r'AIza[0-9A-Za-z_-]{35}','Google key'),
     (r'\bgsk_[A-Za-z0-9]{40,}','Groq key'),(r'\bsk-or-v1-[A-Fa-f0-9]{40,}','OpenRouter key'),(r'\bgithub_pat_[A-Za-z0-9_]{40,}','GitHub fine-grained token')]
files=subprocess.run(['git','ls-files'],cwd=ROOT,capture_output=True,text=True).stdout.split()
hits=[]
for f in files:
    if not re.search(r'\.(html|js|json|py|md|yml|yaml|txt|css)$',f) or f.startswith('tests/ci_static'): continue
    try: t=read(f)
    except Exception: continue
    for p,name in PAT:
        for m in re.finditer(p,t):
            if m.group(0) in ALLOWED_KEYS: continue
            hits.append('%s: %s'%(f,name))
ok(not hits,'no secrets in the repository %s'%sorted(set(hits))[:5])
print('FAILURES:',len(fails)); sys.exit(1 if fails else 0)
