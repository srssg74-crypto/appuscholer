"""Version 216: one labelled arrow for each hypothesis in the conceptual framework figure."""
import os, sys
import harness
from playwright.sync_api import sync_playwright
os.makedirs('tests/out', exist_ok=True)
fails, errs = [], []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
PLAN = """()=>{localStorage.setItem('appu_lang','en');studyPatch('design',{type:'survey',pop:'Teachers',n:'120',
 hyp:'H1: Training affects performance.\\nH2: Pay is related to performance.\\nH3: Workload is related to performance.',
 vars:[{name:'Training',role:'predictor',type:'score',scale:''},{name:'Pay',role:'predictor',type:'score',scale:''},{name:'Workload',role:'predictor',type:'score',scale:''},{name:'Teachers performance',role:'outcome',type:'score',scale:''}]});studyPatch('designDraft',null);spOpen()}"""
VALS = "()=>[...document.querySelectorAll('select.spPathSel')].map(s=>s.value?s.options[s.selectedIndex].text:'')"
def pick(pg, i, a, b):
    pg.select_option(f'select.spPathSel[data-i="{i}"][data-k="a"]', label=a)
    pg.select_option(f'select.spPathSel[data-i="{i}"][data-k="b"]', label=b)
    pg.wait_for_timeout(120)
with sync_playwright() as p:
    for w, h in [(1366, 768), (390, 844)]:
        b, pg = harness.new_page(p, errs, {'width': w, 'height': h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        J = pg.evaluate
        J(PLAN); pg.wait_for_timeout(500)
        ok(J("()=>document.querySelectorAll('select.spPathSel').length") == 6, f'{w}: from and to for each of three hypotheses')
        J("()=>spClose()"); pg.wait_for_timeout(300)
        ok(not J("()=>!!studyGet().designDraft"), f'{w}: an older plan opened and closed leaves no draft')
        ok(J("()=>!dgFw(studyGet()).paths"), f'{w}: with nothing chosen the figure is the earlier one')
        J("()=>spOpen()"); pg.wait_for_timeout(400)
        pick(pg, 0, 'Training', 'Teachers performance')
        t = pg.inner_text('#spPaths')
        ok('No arrow yet for H2, H3' in t and 'In no hypothesis: Pay, Workload' in t, f'{w}: missing arrows and unused variables named')
        ok('cause or effect' in t, f'{w}: "affects" in a survey is questioned')
        pick(pg, 1, 'Pay', 'Teachers performance'); pick(pg, 2, 'Workload', 'Teachers performance')
        t = pg.inner_text('#spPaths')
        ok('No arrow yet' not in t and 'In no hypothesis' not in t, f'{w}: notes clear when each has an arrow')
        tags = J("()=>[...document.querySelectorAll('#spPaths svg text')].map(x=>x.textContent).filter(s=>/^H\\d/.test(s))")
        ok(tags == ['H1', 'H2', 'H3'], f'{w}: three arrows labelled H1 H2 H3 {tags}')
        ok(J("()=>document.querySelectorAll('#spPaths svg line[marker-end]').length") == 3, f'{w}: exactly three arrows')
        J("()=>document.querySelector('#spPaths svg').scrollIntoView()"); pg.screenshot(path=f'tests/out/v216_{w}.png')
        pg.fill('#spVars tbody tr:nth-child(2) .spName', 'Salary'); pg.wait_for_timeout(500)
        ok(J(VALS)[2] == 'Salary', f'{w}: renaming a variable keeps its arrow')
        pg.fill('#spHyp', 'H0: A new first line.\nH1: Training affects performance.\nH2: Pay is related to performance.\nH3: Workload is related to performance.'); pg.wait_for_timeout(300)
        v = J(VALS)
        ok(v[0] == '' and v[2] == 'Training' and v[4] == 'Salary', f'{w}: choices follow their lines when a line is added')
        J("()=>spSave()"); pg.wait_for_timeout(300)
        saved = J("()=>studyGet().design.x.paths")
        ok(saved[1] == {'a': 'Training', 'b': 'Teachers performance'} and saved[2]['a'] == 'Salary', f'{w}: choices saved by name')
        J("()=>spOpen()"); pg.wait_for_timeout(400)
        ok(J(VALS)[2] == 'Training', f'{w}: choices come back')
        J("()=>spClose()"); pg.wait_for_timeout(300)
        ok(not J("()=>!!studyGet().designDraft"), f'{w}: reopening a saved plan leaves no draft')
        chk = J("()=>dgCheck(dgFw(studyGet())).filter(r=>!r.ok).map(r=>r.t)")
        ok(chk == [], f'{w}: figure check passes {chk}')
        J("()=>{window._fig='';window.insertHTMLBlockIntoEditor=h=>{window._fig=h};window.bbPut=()=>false;dgFwInsert()}"); pg.wait_for_timeout(700)
        ok(J("()=>window._fig.includes('data:image/png')&&window._fig.includes('links stated in the hypotheses')"), f'{w}: figure goes into the document')
        # mediation, a moderator and a covariate
        J("""()=>{studyPatch('design',{type:'experiment',hyp:'H1: a\\nH2: b\\nH3: c\\nH4: d',vars:[{name:'Stress',role:'predictor'},{name:'Rumination',role:'mediator'},{name:'Sleep quality',role:'outcome'},{name:'Social support',role:'moderator'},{name:'Age',role:'covariate'}],
          x:{paths:[{a:'Stress',b:'Rumination'},{a:'Rumination',b:'Sleep quality'},{a:'Stress',b:'Sleep quality'},{a:'Social support',b:'Sleep quality'}]}})}""")
        d = J("()=>{const d=dgFw(studyGet());return{paths:d.paths,svg:d.svg,bad:dgCheck(d).filter(r=>!r.ok).map(r=>r.t),notes:spPathNotes(studyGet(),false)}}")
        ok(d['paths'] and d['svg'].count('marker-end') == 4 and 'Age' in d['svg'], f'{w}: mediation, moderator and covariate drawn')
        ok(d['bad'] == [] and d['notes'] == [], f'{w}: figure check passes, no notes {d["bad"]} {d["notes"]}')
        J("()=>{const d=dgFw(studyGet());document.body.innerHTML='<div style=\"background:#fff;width:720px\">'+d.svg+'</div>'}"); pg.screenshot(path=f'tests/out/v216_med_{w}.png')
        b.close()
ok(not errs, f'no page errors {errs[:3]}')
print('FAILURES:', len(fails)); sys.exit(1 if fails else 0)
