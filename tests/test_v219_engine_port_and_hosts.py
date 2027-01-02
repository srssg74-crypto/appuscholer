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
seeds = [bytes(rng.getrandbits(8) for _ in range(32)).hex() for _ in range(25)]
SHAPES = [(30, ['A', 'B'], None), (41, ['A', 'B', 'C'], None), (40, ['A', 'B'], [4, 6, 8]), (57, ['X', 'Y', 'Z'], [3, 6, 9]), (7, ['A', 'B'], [2, 4])]
JS = r'''const A=require("./alloc.js");const inp=JSON.parse(require("fs").readFileSync(0,"utf8"));
console.log(JSON.stringify(inp.seeds.map(h=>{const s=Uint8Array.from(Buffer.from(h,"hex"));
 return inp.shapes.map(([n,arms,bs])=>({simple:A.simple(s,n,arms),blocks:A.permutedBlocks(s,n,arms,bs||undefined)}))})))'''
r = subprocess.run(['node', '-e', JS], cwd=os.path.join(ROOT, 'tools', 'randomise'), input=json.dumps({'seeds': seeds, 'shapes': SHAPES}),
                   capture_output=True, text=True, timeout=120)
engine = json.loads(r.stdout)

with sync_playwright() as p:
    errs = []; b, pg = new_page(p, errs); pg.set_default_timeout(30000)
    pg.goto('http://localhost:8765/index.html', wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    page = pg.evaluate("""async([seeds,shapes])=>{const out=[];for(const h of seeds){const s=ALG.fromHex(h);const row=[];
      for(const [n,arms,bs] of shapes){row.push({simple:await alSimple(s,n,arms),blocks:await alPermBlocks(s,n,arms,bs||undefined)})}out.push(row)}return out}""", [seeds, SHAPES])
    b.close()
bad = [(i, j, k) for i, (a, c) in enumerate(zip(engine, page)) for j, (x, y) in enumerate(zip(a, c)) for k in ('simple', 'blocks') if x[k] != y[k]]
ok(not bad, 'page engine equals alloc.js for 25 seeds x %d shapes x 2 methods %s' % (len(SHAPES), bad[:3]))

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
HOSTS = {'api.openalex.org', 'api.crossref.org', 'doi.org', 'eutils.ncbi.nlm.nih.gov', 'openlibrary.org', 'www.googleapis.com',
         'en.wiktionary.org', 'api.dictionaryapi.dev', 'generativelanguage.googleapis.com', 'api.anthropic.com', 'api.openai.com'}
seen = set()
for line in html.split('\n'):
    if 'fetch(' in line or 'oaUrl(' in line:
        seen |= set(re.findall(r"https://([a-z0-9.-]+)", line))
ok(seen <= HOSTS, 'every outside host the page fetches is on the list: new ones %s' % sorted(seen - HOSTS))
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
