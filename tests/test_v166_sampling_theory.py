"""Version 166: comparison questions for qualitative and mixed studies (Onwuegbuzie & Leech, 2007) and the
theory card with a theory for each hypothesis. Behaviour checks: what shows for which design, the cell count,
nested and multilevel notes, theory checks, save, draft, Hindi, print, and no sideways scroll on a phone."""
import sys, json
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
        J("()=>{localStorage.setItem('appu_lang','en');spOpen()}"); pg.wait_for_timeout(300)
        ok(J("()=>document.getElementById('spCmpBox').hidden"), f'{w}: no comparison question before a design is chosen')
        pg.select_option('#spType', 'survey'); pg.wait_for_timeout(150)
        ok(J("()=>document.getElementById('spCmpBox').hidden"), f'{w}: no comparison question for a survey')
        pg.select_option('#spType', 'qualitative'); pg.wait_for_timeout(150)
        ok(not J("()=>document.getElementById('spCmpBox').hidden"), f'{w}: comparison question shows for a qualitative study')
        pg.select_option('#spCmpKind', 'same'); pg.fill('#spCmpA', 'girls, boys'); pg.fill('#spCmpB', 'BA, BSc, BCom, BBA'); pg.fill('#spN', '15'); pg.wait_for_timeout(200)
        t = pg.inner_text('#spCmpNote')
        ok('2 × 4 = 8 groups' in t and 'at least 24' in t and 'Your plan has 15' in t and 'p. 245' in t, f'{w}: cell count with the page: {t[:120]}')
        ok(J("()=>!!document.querySelector('#spCmpNote .spd-warn')"), f'{w}: 15 against 24 is marked')
        pg.fill('#spN', '30'); pg.wait_for_timeout(200)
        ok(not J("()=>!!document.querySelector('#spCmpNote .spd-warn')"), f'{w}: 30 people is not marked')
        ok('saturation' not in pg.inner_text('#spCmpNote').lower(), f'{w}: no saturation claim')
        pg.select_option('#spCmpKind', 'nested'); pg.wait_for_timeout(100)
        ok(J("()=>document.getElementById('spCmpSame').hidden&&!document.getElementById('spCmpNest').hidden"), f'{w}: nested fields replace the group fields')
        pg.select_option('#spNestHow', 'scores'); pg.fill('#spNestN', '2'); pg.wait_for_timeout(200)
        t = pg.inner_text('#spCmpNote')
        ok('mixed methods' in t and 'fewer than 3' in t, f'{w}: scale scores make it mixed methods; fewer than 3 marked')
        J("()=>document.querySelector('#spCmpNote .spd-link').click()"); pg.wait_for_timeout(200)
        ok(J("()=>document.getElementById('spType').value")=='mixed', f'{w}: one press changes the design to mixed methods')
        ok(not J("()=>document.getElementById('spCmpBox').hidden"), f'{w}: comparison stays for mixed methods')
        pg.select_option('#spCmpKind', 'multi'); pg.wait_for_timeout(100)
        J("()=>{const r=document.querySelectorAll('#spCmpLvs .spCmpLv');r[0].querySelector('.spLvName').value='students';r[0].querySelector('.spLvHow').value='purposive';r[0].querySelector('.spLvN').value='12';r[1].querySelector('.spLvName').value='class teacher';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok('class teacher' in pg.inner_text('#spCmpNote'), f'{w}: a level without method or number is named')
        # theory
        pg.select_option('#spType', 'correlational'); pg.fill('#spHyp', 'H1: Sleep relates to anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        t = pg.inner_text('#spThWarn')
        ok('why should this link exist' in t, f'{w}: a hypothesis with no theory in a correlational design is questioned')
        J("()=>spThAdd()"); pg.wait_for_timeout(100)
        J("()=>{const c=document.querySelector('.spThCard');c.querySelector('.spThName').value='Theory of planned behaviour';c.querySelector('.spThAuth').value='Ajzen';c.querySelector('.spThYear').value='1991';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(250)
        t = pg.inner_text('#spThWarn')
        ok('not yet linked to any hypothesis' in t, f'{w}: an unused theory is pointed out')
        ok('read the original source' in t, f'{w}: reading the original is asked for')
        J("()=>spThAdd()"); pg.wait_for_timeout(100)
        J("()=>{const c=document.querySelectorAll('.spThCard')[1];c.querySelector('.spThName').value='Health belief model';c.querySelector('.spThRole').value='main';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(250)
        ok('More than one theory is marked main' in pg.inner_text('#spThWarn'), f'{w}: two main theories questioned')
        J("()=>{const c=document.querySelectorAll('.spThCard')[1];c.querySelector('.spThRole').value='support';const s=document.querySelectorAll('select.spHypTh');s[0].value=document.querySelector('.spThCard').dataset.id;s[1].value='expl';document.querySelector('.spThCard .spThRead').checked=true;document.querySelectorAll('.spThCard')[1].remove();document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(250)
        t = pg.inner_text('#spThWarn')
        ok(t.strip()=='', f'{w}: all linked, read and one main: no warning ({t[:80]})')
        # choice kept when hypotheses change elsewhere
        pg.fill('#spHyp', 'H0: added first.\nH1: Sleep relates to anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        TID = J("()=>document.querySelector('.spThCard').dataset.id")
        ok(J("()=>[...document.querySelectorAll('select.spHypTh')].map(s=>s.value)")==['', TID, 'expl'], f'{w}: links follow their hypotheses when a line is added')
        # a typo fixed in a hypothesis and a theory renamed keep their links
        pg.fill('#spHyp', 'H0: added first.\nH1: Sleep relates to exam anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        ok(J("()=>document.querySelectorAll('select.spHypTh')[1].value")==TID, f'{w}: editing a hypothesis keeps its link')
        J("()=>{const c=document.querySelector('.spThCard .spThName');c.value='Theory of planned behavior';document.getElementById('spDlg').dispatchEvent(new Event('input'));c.value='Theory of planned behaviour';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(250)
        ok(J("()=>document.querySelectorAll('select.spHypTh')[1].value")==TID, f'{w}: renaming the theory keeps its link')
        pg.select_option('#spType', 'review'); pg.wait_for_timeout(150); pg.select_option('#spType', 'correlational'); pg.wait_for_timeout(250)
        ok(J("()=>document.querySelectorAll('select.spHypTh')[1].value")==TID, f'{w}: switching the design back and forth keeps the link')
        pg.fill('#spHyp', 'H0: added first.\nH1: Sleep relates to anxiety.\nH2: Support lowers anxiety.'); pg.wait_for_timeout(250)
        J("()=>{const c=document.querySelector('.spThCard');c.querySelector('.spThFit[data-q=vars]').value='no';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok('cover all your variables' in pg.inner_text('#spThWarn'), f'{w}: a "no" on fit is reported')
        J("()=>{const c=document.querySelector('.spThCard .spThName');c.value='A &amp; B';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        J("()=>{spClose();spOpen()}"); pg.wait_for_timeout(300)
        ok(J("()=>document.querySelector('.spThCard .spThName').value")=='A &amp; B', f'{w}: an ampersand in a name survives reopening')
        J("()=>{const c=document.querySelector('.spThCard .spThName');c.value='Theory of planned behaviour';document.getElementById('spDlg').dispatchEvent(new Event('input'))}"); pg.wait_for_timeout(200)
        ok(J("()=>{const b=document.querySelector('#spDlg .spd-body');return b.scrollWidth<=b.clientWidth+1}"), f'{w}: no sideways scrolling')
        # draft survives closing
        J("()=>spClose()"); pg.wait_for_timeout(300); J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(J("()=>document.querySelector('.spThCard .spThName').value")=='Theory of planned behaviour' and J("()=>document.querySelectorAll('select.spHypTh')[1].value")==TID, f'{w}: theory and link come back from the draft')
        # save
        J("()=>{const r=document.querySelector('#spVars tbody tr');r.querySelector('.spName').value='anxiety';r.querySelector('.spRole').value='outcome'}")
        J("()=>spSave()"); pg.wait_for_timeout(300)
        d = J("()=>studyGet().design")
        ok(d.get('theories') and d['theories'][0]['name']=='Theory of planned behaviour' and d['theories'][0]['read'] is True, f'{w}: theory saved')
        ok(d.get('hypTh')==['', d['theories'][0]['id'], 'expl'], f'{w}: links saved {d.get("hypTh")}')
        J("()=>{spClose();spOpen()}"); pg.wait_for_timeout(300); J("()=>spClose()"); pg.wait_for_timeout(300)
        ok(not J("()=>!!studyGet().designDraft"), f'{w}: opening and closing a saved plan leaves no draft')
        ok(d.get('cmp',{}).get('kind')=='multi', f'{w}: comparison saved')
        J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(J("()=>document.querySelector('.spThCard .spThFit[data-q=vars]').value")=='no', f'{w}: fit answers come back after saving')
        body = J("()=>spPrintBody()")
        ok('Theory of planned behaviour' in body and 'exploratory' in body, f'{w}: theory and links in the printed plan')
        # Hindi
        J("()=>{localStorage.setItem('appu_lang','hi');try{setLang&&setLang('hi')}catch(e){};spClose();spOpen()}"); pg.wait_for_timeout(300)
        if J("()=>studyHi()"):
            ok('हर hypothesis को कौन-सी theory समझाती है' in pg.inner_text('#spThLinks'), f'{w}: Hindi labels')
        b.close()
real = [e for e in errs if 'favicon' not in str(e)]
ok(not real, 'no page errors: %s' % real[:3])
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
