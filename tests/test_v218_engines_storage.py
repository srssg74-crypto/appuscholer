"""Version 218: the allocation engines agree on fresh seeds (see test_randomise_engines.py), a plan never stores a
lone surrogate, the page policy no longer allows eval, and direct localStorage use stays on a fixed list."""
import re, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

csp = re.search(r'Content-Security-Policy"\s+content="([^"]+)"', html).group(1)
script_src = re.search(r'script-src([^;]+)', csp).group(1)
ok("'unsafe-eval'" not in csp, "the policy no longer allows eval")
ok("'unsafe-inline'" in script_src, "inline handlers still need 'unsafe-inline' (1,000+ onclick attributes); listed as open")

# Direct localStorage use with a literal key must stay on this list (everything else goes through LS).
ALLOWED = set(['appu_comfort', 'appu_home', 'appu_home_force', 'appu_nosw', 'appu_rdrate', 'appu_saved_at', 'appu_voicerate'])  # the page as it stands at Version 218; each is a deliberate direct call
used = set(re.findall(r"""localStorage\.(?:get|set|remove)Item\(\s*['"]([^'"]+)['"]""", html))
ok(used <= ALLOWED, 'no new direct localStorage key: ' + str(sorted(used - ALLOWED)))

with sync_playwright() as p:
    errs = []; b, pg = new_page(p, errs); pg.set_default_timeout(20000)
    pg.goto('http://localhost:8765/index.html', wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    # Checked inside the page: a lone surrogate cannot travel back to Python (the transport turns it into U+FFFD itself).
    r = pg.evaluate("""()=>{const e=document.createElement('input');e.id='alMaker';e.value='Dr \\ud800 Meena मीना 😀';document.body.appendChild(e);
      const had=e.value.indexOf('\\ud800')>=0;const v=alVal('alMaker');e.remove();
      const codes=[...v].map(c=>c.codePointAt(0));
      return {had,lone:codes.some(c=>c>=0xD800&&c<=0xDFFF),fffd:codes.includes(0xFFFD),hindi:v.includes('मीना'),emoji:codes.includes(0x1F600)}}""")
    ok(r['had'] and not r['lone'] and r['fffd'] and r['hindi'] and r['emoji'], 'the input held a lone surrogate; alVal turns it into U+FFFD and keeps Hindi and emoji: ' + str(r))
    b.close()
print('NEW FAILURES:' if fails else 'ALL PASSED', fails)
sys.exit(1 if fails else 0)
