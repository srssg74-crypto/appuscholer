"""Version 222: the data side of sharing one project with a supervisor. The checking file behaves as written, in Node and in a
real browser; the switch is off; no screen uses it yet; the server rules and their tests exist and match the client limits."""
import sys, os, re, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
def rd(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()

r = subprocess.run(['node', os.path.join(ROOT, 'tests', 'sharing_core_check.js')], capture_output=True, text=True, cwd=ROOT)
print(r.stdout.strip())
ok(r.returncode == 0 and 'FAIL' not in r.stdout, 'the checking file passes every Node check')

core = rd('sharing-core.js')
ok('fetch(' not in core and 'XMLHttpRequest' not in core and 'localStorage' not in core and 'firebase' not in core.lower(), 'the checking file touches no network, storage or Firebase')
ok('SHARING_ENABLED = false' in core, 'the client switch is off')
ix = rd('index.html')
ok(ix.count('<script src="sharing-core.js"></script>') == 1 and '<script src="sharing-ui.js"' not in ix, 'the app loads only the small checking file; the sharing screen file is fetched only by the Share button (Version 223 and later)')

rules = rd('backend-tests/firestore.rules')
tests = rd('backend-tests/tests/rules.test.js')
ok('match /shares/{sid}' in rules and 'match /comments/{cid}' in rules, 'the rules have shares and comments')
ok(len(re.findall(r"test\('S\d+\.", tests)) >= 27, 'the rules tests cover sharing (27 or more)')
# client and server limits agree
m = dict(title=120, text=100000, comment=4000, email=254, maxDays=85)
for k, v in m.items():
    ok(('%s: %d' % (k, v)) in core, 'client limit %s = %d' % (k, v))
sh = rules[rules.index('Sharing one project with a supervisor'):rules.index('match /admins/{uid}')]
ok('s.size() <= 120' in sh and 's.size() <= 100000' in sh and 'text.size() <= 4000' in sh and 'e.size() <= 254' in sh and "t <= request.time + duration.value(90, 'd')" in sh, 'the server rules hold the matching limits (the client stops one day short of 90 to allow for clock drift)')
ok('activeMember(share.ownerUid)' in sh, 'a supervisor can read only while the owner account is active')
ok(re.search(r"allow list: if signedIn\(\) && isOwner\(resource\.data\.ownerUid\)", rules) is not None, 'only the owner can list shares')
ok('isAdmin' not in sh, 'no sharing rule or helper mentions isAdmin')

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(service_workers='block'); pg = c.new_page()
    pg.goto(harness.BASE.rsplit('/', 1)[0] + '/form.html')
    pg.add_script_tag(content=core)
    res = pg.evaluate("""() => { const s = window.AppuSharing; const a = s.buildShare({title:'T',text:'x',supervisorEmail:' A@B.Co '},'u',0);
      return [s.SHARING_ENABLED, a.ok, a.doc.supervisorEmail, s.isEmail('a@b.co'), s.isEmail('a@b')]; }""")
    ok(res == [False, True, 'a@b.co', True, False], 'in a real browser the checking file gives the same answers')
    b.close()
print('ALL PASSED' if not fails else 'FAILED', fails)
sys.exit(1 if fails else 0)
