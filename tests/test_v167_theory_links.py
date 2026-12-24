"""Version 167: nested and multilevel details, and a reason for each hypothesis, on top of 166."""
import sys
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
errs = []
with sync_playwright() as p:
    for w, h in [(1366, 768), (390, 844)]:
        b, pg = harness.new_page(p, errs, {'width': w, 'height': h})
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        J = pg.evaluate
        # an older plan saved by 166 opens and closes without a false draft
        J("()=>{localStorage.setItem('appu_lang','en');studyPatch('design',{type:'correlational',pop:'Nurses',n:'40',hyp:'H1: Sleep relates to anxiety.\\nH2: Support lowers anxiety.',vars:[{name:'anxiety',role:'outcome',type:'score',scale:''}],x:{cmp:'',th:{name:'Theory of planned behaviour'}}});studyPatch('designDraft',null);spOpen()}"); pg.wait_for_timeout(400)
        J("()=>spClose()"); pg.wait_for_timeout(300)
        ok(not J("()=>!!studyGet().designDraft"), f'{w}: a 166 plan opened and closed leaves no draft')
        J("()=>spOpen()"); pg.wait_for_timeout(400)
        ok(J("()=>document.querySelectorAll('#spThLinks select.spHypTh').length")==2, f'{w}: one reason choice per hypothesis')
        t = pg.inner_text('#spWarn')
        ok('not linked to any hypothesis' in t and 'no reason chosen' in t, f'{w}: unlinked theory and unexplained hypotheses pointed out')
        J("()=>{const s=document.querySelectorAll('select.spHypTh');s[0].value='th';s[1].value='expl';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(250)
        t = pg.inner_text('#spWarn')
        ok('not linked to any hypothesis' not in t and 'no reason chosen' not in t, f'{w}: notes clear once each hypothesis has a reason')
        pg.fill('#spHyp', 'H1: Sleep relates to exam anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['th','expl'], f'{w}: a fixed typo keeps the choices')
        pg.fill('#spHyp', 'H0: new first line.\nH1: Sleep relates to exam anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['','th','expl'], f'{w}: choices follow their lines when a line is added')
        pg.fill('#spThName', 'Theory of planned behavior'); pg.wait_for_timeout(250)
        ok(J("()=>document.querySelectorAll('select.spHypTh')[1].value")=='th', f'{w}: renaming the theory keeps the link')
        # clearing and pasting back, and a theory name cleared then retyped, keep the reasons
        pg.fill('#spHyp', ''); pg.wait_for_timeout(200); pg.fill('#spHyp', 'H0: new first line.\nH1: Sleep relates to exam anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['','th','expl'], f'{w}: clearing and pasting back keeps the reasons')
        pg.fill('#spThName', ''); pg.wait_for_timeout(200); pg.fill('#spThName', 'Theory of planned behavior'); pg.wait_for_timeout(250)
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['','th','expl'], f'{w}: a theory name cleared and retyped keeps its links')
        J("()=>spSave()"); pg.wait_for_timeout(300)
        ok(J("()=>studyGet().design.x.links")==['','th','expl'], f'{w}: reasons saved')
        J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['','th','expl'], f'{w}: reasons come back')
        body = J("()=>spPrintBody()")
        ok('Theory of planned behavior' in body and 'exploratory' in body, f'{w}: reasons printed with the plan')
        # nested
        pg.select_option('#spType', 'qualitative'); J("()=>{document.getElementById('spCmp').value='nested';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok(not J("()=>document.getElementById('spNestBox').hidden") and J("()=>document.querySelector('#spCmpBox .sp-pair').hidden"), f'{w}: nested fields shown, group counts hidden')
        pg.select_option('#spNestHow', 'scores'); pg.fill('#spNestN', '2'); pg.fill('#spN', '1'); pg.wait_for_timeout(200)
        t = pg.inner_text('#spWarn')
        ok('now mixed methods' in t and '248' in t and 'fewer than 3' in t and 'larger than the whole sample' in t, f'{w}: nested notes with pages')
        J("()=>document.querySelector('#spNestMixed .spd-link').click()"); pg.wait_for_timeout(200)
        ok(J("()=>document.getElementById('spType').value")=='mixed', f'{w}: one press switches to mixed methods')
        pg.select_option('#spNestHow', 'informant'); pg.wait_for_timeout(150)
        ok('p. 247' in pg.inner_text('#spWarn'), f'{w}: key informant note with its page')
        # multilevel
        J("()=>{document.getElementById('spCmp').value='levels';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok(not J("()=>document.getElementById('spLvBox').hidden"), f'{w}: level rows shown')
        J("()=>{const x=studyGet();}")
        J("()=>{const r=document.querySelectorAll('#spLvRows .spLv');r[0].querySelector('.spLvName').value='students';r[0].querySelector('.spLvHow').value='purposive';r[0].querySelector('.spLvN').value='12';r[1].querySelector('.spLvName').value='class teacher';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok('class teacher' in pg.inner_text('#spWarn'), f'{w}: a level without method or number is named')
        J("()=>spLvAdd()"); pg.wait_for_timeout(100)
        ok(J("()=>document.querySelectorAll('#spLvRows .spLv').length")==3, f'{w}: a level can be added')
        J("()=>spLvRm(document.querySelector('#spLvRows .spLv:last-child button'))"); pg.wait_for_timeout(100)
        ok(J("()=>document.querySelectorAll('#spLvRows .spLv').length")==2, f'{w}: a level can be removed')
        ok(J("()=>{const b=document.querySelector('#spDlg .spd-body');return b.scrollWidth<=b.clientWidth+1}"), f'{w}: no sideways scrolling')
        J("()=>spSave()"); pg.wait_for_timeout(300)
        x = J("()=>studyGet().design.x")
        ok(x['cmp']=='levels' and x['lv'][0]['name']=='students' and x['nestHow']=='informant', f'{w}: levels and nested choice saved')
        ok('students' in J("()=>spPrintBody()"), f'{w}: levels printed')
        # escaping
        J("()=>{spOpen();document.getElementById('spNestWhy').value='A &amp; B <x>';spSave();spOpen()}"); pg.wait_for_timeout(300)
        ok(J("()=>document.getElementById('spNestWhy').value")=='A &amp; B <x>', f'{w}: text with & and < survives')
        b.close()
real = [e for e in errs if 'favicon' not in str(e)]
ok(not real, 'no page errors: %s' % real[:3])
with sync_playwright() as p:
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 768})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{studyPatch('design',{type:'qualitative',hyp:'',vars:[],x:{cmp:'levels',lv:[null,{name:'students'}]}});studyPatch('designDraft',null);spOpen()}"); pg.wait_for_timeout(400)
    ok(pg.evaluate("()=>document.querySelectorAll('#spLvRows .spLv').length")==1, 'a damaged level list in an old backup still opens')
    pg.evaluate("()=>{document.getElementById('spCmp').value='nested';document.getElementById('spType').value='correlational';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
    ok('smaller group' not in pg.inner_text('#spWarn'), 'no nested notes for a correlational design')
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
