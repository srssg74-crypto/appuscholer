"""Version 160: tool names say what the student does there (Dr Sharma, 22 Dec 2026)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright

EN = {'research': 'Find papers', 'psych': 'Paper and argument helpers', 'idea': 'Test my idea',
      'close': 'Match with my sources', 'slides': 'Slides and poster'}
HI = {'research': 'शोध-पत्र खोजें', 'close': 'स्रोतों से मिलान', 'idea': 'अपना विचार परखें'}
OLD = ['Closeness check', 'Make PPT', 'Research helpers', 'Regulatory-pathway wizard',
       'Protocol / synopsis builder', 'Synopsis / research proposal writer', 'समानता जांच']
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    tabs = pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('.tool-tab[data-tool]')].map(t=>[t.dataset.tool,t.textContent.trim()]))")
    for k, v in EN.items():
        ok(v in tabs.get(k, ''), f'menu: {k} reads "{v}" (got "{tabs.get(k)}")')
    ok(tabs.get('research', '').strip() not in ('🔬 Research', 'Research'), 'menu: no bare "Research" item')
    stages = pg.evaluate("()=>[...document.querySelectorAll('.stage-header-label')].map(x=>x.textContent.trim())")
    ok('Idea & Feasibility' in stages, 'stage 1 keeps its name')
    body = pg.evaluate("()=>{showTool('design');return document.querySelector('.tool-panel[data-panel=design]').innerText}")
    for v in ['Which approvals do I need?', 'Protocol for the ethics committee', 'Synopsis for my university']:
        ok(v in body, f'design panel shows "{v}"')
    names = pg.evaluate("()=>SUBSTAGES.map(x=>x[2][0])")
    ok('Group findings by theme' in names and 'Who gets which condition' in names, 'step names renamed')
    seen = pg.evaluate("()=>document.body.innerText")
    for o in OLD:
        ok(o not in seen, f'old name gone from the screen: {o}')
    # Search still finds the tool by its old word
    g = pg.evaluate("()=>GUIDE.filter(x=>/closeness|research helpers|make ppt/i.test(x.k+' '+x.t)).map(x=>x.id)")
    ok('psych' in g and 'slides' in g, 'guide keeps old names as search words')
    # Hindi
    pg.evaluate("()=>{LS.set('appu_lang','hi');applyLang()}"); pg.wait_for_timeout(500)
    hi = pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('.tool-tab[data-tool]')].map(t=>[t.dataset.tool,t.textContent.trim()]))")
    for k, v in HI.items():
        ok(v in hi.get(k, ''), f'Hindi menu: {k} reads "{v}" (got "{hi.get(k)}")')
    ok(not errs, 'no page errors ' + str(errs[:2]))
    b.close()
print('FAILURES:', len(fails))
sys.exit(1 if fails else 0)
