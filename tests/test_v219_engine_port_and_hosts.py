"""Version 219. (1) The allocation code inside index.html (ALG, alSimple, alPermBlocks) gives the same lists as
tools/randomise/alloc.js for 25 fresh seeds and several shapes, not only for the fixed vectors. (2) The outside
hosts the page fetches from stay on a fixed list: a new one must be added here on purpose."""
import sys, os, re, json, random, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

rng = random.Random(219)
seeds = [bytes(rng.getrandbits(8) for _ in range(32)).hex() for _ in range(25)] + [bytes(rng.getrandbits(8) for _ in range(100)).hex(), bytes(rng.getrandbits(8) for _ in range(5)).hex()]  # and a long and a short seed
SHAPES = [(30, ['A', 'B'], None, None), (41, ['A', 'B', 'C'], None, None), (40, ['A', 'B'], [4, 6, 8], None), (57, ['X', 'Y', 'Z'], [3, 6, 9], None), (7, ['A', 'B'], [2, 4], None),
          (300, ['A', 'B', 'C'], None, [0.5, 0.3, 0.2]), (2500, ['A', 'B'], [4, 6, 8], [0.7, 0.3])]  # the last two reach counters past 255 and unequal probabilities
JS = r'''const A=require("./alloc.js");const inp=JSON.parse(require("fs").readFileSync(0,"utf8"));
console.log(JSON.stringify(inp.seeds.map(h=>{const s=Uint8Array.from(Buffer.from(h,"hex"));
 return inp.shapes.map(([n,arms,bs,pr])=>({simple:A.simple(s,n,arms,pr||undefined),blocks:A.permutedBlocks(s,n,arms,bs||undefined)}))})))'''
r = subprocess.run(['node', '-e', JS], cwd=os.path.join(ROOT, 'tools', 'randomise'), input=json.dumps({'seeds': seeds, 'shapes': SHAPES}),
                   capture_output=True, text=True, timeout=120)
assert r.returncode == 0, r.stderr[-500:]
engine = json.loads(r.stdout)

with sync_playwright() as p:
    errs = []; b, pg = new_page(p, errs); pg.set_default_timeout(30000)
    pg.goto('http://localhost:8765/index.html', wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    page = pg.evaluate("""async([seeds,shapes])=>{const out=[];for(const h of seeds){const s=ALG.fromHex(h);const row=[];
      for(const [n,arms,bs,pr] of shapes){row.push({simple:await alSimple(s,n,arms,pr||undefined),blocks:await alPermBlocks(s,n,arms,bs||undefined)})}out.push(row)}return out}""", [seeds, SHAPES])
    b.close()
assert len(engine) == len(seeds) and len(page) == len(seeds) and all(len(a) == len(SHAPES) for a in engine + page), 'lists differ in length'
bad = [(i, j, k) for i, (a, c) in enumerate(zip(engine, page)) for j, (x, y) in enumerate(zip(a, c)) for k in ('simple', 'blocks') if x[k] != y[k]]
ok(not bad, 'page engine equals alloc.js for %d seeds x %d shapes x 2 methods %s' % (len(seeds), len(SHAPES), bad[:3]))

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
csp = re.search(r'Content-Security-Policy"\s+content="([^"]+)"', html).group(1)
connect = set(re.findall(r"https://([a-z0-9.-]+)", re.search(r'connect-src([^;]+)', csp).group(1)))
# The policy's own list is pinned: adding an outside service has to change this line on purpose.
CONNECT = {'api.openalex.org', 'api.crossref.org', 'eutils.ncbi.nlm.nih.gov', 'doi.org', 'openlibrary.org', 'www.googleapis.com',
           'api.dictionaryapi.dev', 'en.wiktionary.org', 'generativelanguage.googleapis.com', 'api.openai.com', 'api.groq.com',
           'api.anthropic.com', 'openrouter.ai', 'api.deepseek.com', 'identitytoolkit.googleapis.com', 'securetoken.googleapis.com',
           'firestore.googleapis.com', 'www.gstatic.com', 'cdnjs.cloudflare.com', 'cdn.jsdelivr.net', 'unpkg.com'}
ok(connect == CONNECT, 'the policy connect-src list is the pinned one: added %s removed %s' % (sorted(connect - CONNECT), sorted(CONNECT - connect)))
# Every address literal on a line that fetches, builds a request address, or loads a script must be allowed by that policy.
seen = set()
for f in ['index.html', 'backend.js', 'auth.html', 'admin.html', 'form.html', 'kit.html', 'firebase-config.js']:
    src = html if f == 'index.html' else open(os.path.join(ROOT, f), encoding='utf-8').read()
    for line in src.split('\n'):
        if re.search(r"fetch\(|oaUrl\(|\burl\s*[=:]|\.src\s*=|import\(|from 'https", line):
            seen |= set(re.findall(r"https://([a-z0-9.-]+)", line))
# Hosts that appear on such lines but are not called by the page (links, docs, the CDN script tags, the key-page text).
LINK_ONLY = set(h for h in seen if h not in CONNECT)
print('not in connect-src (links and text, reviewed by hand at Version 219):', sorted(LINK_ONLY))
fetched = seen & CONNECT
ok({'api.groq.com', 'api.deepseek.com', 'openrouter.ai'} <= fetched and {'api.openalex.org', 'api.anthropic.com'} <= fetched, 'the scan sees the AI-provider hosts built in variables as well as the direct calls')
KNOWN_LINKS = {'eddiener.com', 'ipip.ori.org', 'labs.psychology.illinois.edu', 'openalex.org', 'pmc.ncbi.nlm.nih.gov', 'pubmed.ncbi.nlm.nih.gov', 'www.cmu.edu', 'www.colby.edu',
               'www.gl-assessment.co.uk', 'www.google.com', 'www.hcp.med.harvard.edu', 'www.pearsonassessments.com', 'www.phqscreeners.com', 'www.sleep.pitt.edu', 'www.who.int'}
ok(LINK_ONLY <= KNOWN_LINKS, 'hosts on request-like lines but outside the policy are known links only; new: %s' % sorted(LINK_ONLY - KNOWN_LINKS))
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
