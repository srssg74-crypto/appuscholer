"""Version 159: the study plan, redesigned (Dr Sharma's laptop screenshots, 20 Dec 2026).
A close button in the header; fields of one size; each variable a card with its own labels; nothing wider
than the dialog at laptop or phone size; a draft kept so a half-filled plan survives closing; reminders for
a sample of one and for a sample-size reason that belongs to another kind of study; card labels no longer
leak onto laptop tables."""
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
        J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(pg.is_visible('#spDlg .spd-x'), f'{w}: close button in the header')
        x = J("()=>{const r=document.querySelector('#spDlg .spd-x').getBoundingClientRect();return r.top>=0&&r.right<=innerWidth}")
        ok(x, f'{w}: close button on screen')
        ok(J("()=>{const b=document.querySelector('#spDlg .spd-body');return b.scrollWidth<=b.clientWidth+1}"), f'{w}: no sideways scrolling')
        hs = J("()=>['spPop','spN','spType','spSampKey'].map(i=>Math.round(document.getElementById(i).getBoundingClientRect().height))")
        ok(max(hs) - min(hs) <= 2, f'{w}: fields are one height {hs}')
        pw = J("()=>document.getElementById('spPop').getBoundingClientRect().width/document.querySelector('#spSecWho').getBoundingClientRect().width")
        ok(pw > 0.85, f'{w}: participants field uses the full width ({pw:.2f})')
        ok(J("()=>getComputedStyle(document.querySelector('#spVars thead')).display")=='none', f'{w}: variables as cards')
        ok('Measured with' in J("()=>getComputedStyle(document.querySelector('#spVars td:nth-child(4)'),'::before').content"), f'{w}: each card field has its label')
        ok(J("()=>getComputedStyle(document.querySelector('#spVars tbody tr td:nth-child(5)')).display")=='none', f'{w}: categories hidden for a score variable')
        pg.select_option('#spVars tbody tr:first-child .spTypeV', 'category'); pg.wait_for_timeout(100)
        ok(J("()=>getComputedStyle(document.querySelector('#spVars tbody tr td:nth-child(5)')).display")!='none', f'{w}: categories shown for a category variable')
        cat = J("()=>{const i=document.querySelector('#spVars tbody tr:first-child .spLevels').getBoundingClientRect(),d=document.querySelector('#spDlg .spd-body').getBoundingClientRect();return i.right<=d.right+1}")
        ok(cat, f'{w}: categories field inside the dialog')
        # reminders
        pg.select_option('#spType', 'survey'); pg.fill('#spN', '1'); pg.select_option('#spSsBasis', 'qual'); pg.wait_for_timeout(200)
        t = pg.inner_text('#spWarn')
        ok('One participant' in t, f'{w}: a sample of one is pointed out')
        ok('This reason is for qualitative studies' in t, f'{w}: a qualitative reason with a survey is pointed out')
        pg.select_option('#spType', 'qualitative'); pg.select_option('#spSsBasis', 'power'); pg.fill('#spN', '12'); pg.wait_for_timeout(200)
        ok('do not use power analysis' in pg.inner_text('#spWarn'), f'{w}: power analysis with a qualitative design is pointed out')
        # draft: close half-filled, reopen, everything is back
        pg.select_option('#spType', 'correlational'); pg.fill('#spPop', 'nursing students in Jaipur'); pg.fill('#spVars tbody tr:first-child .spName', 'Sleep hours'); pg.wait_for_timeout(600)
        pg.click('#spDlg .spd-x'); pg.wait_for_timeout(200)
        ok(not J("()=>document.getElementById('spDlg').open"), f'{w}: close button closes')
        J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(pg.input_value('#spPop') == 'nursing students in Jaipur' and pg.input_value('#spType') == 'correlational' and pg.input_value('#spVars tbody tr:first-child .spName') == 'Sleep hours', f'{w}: half-filled plan comes back after closing')
        ok(pg.is_visible('#spDraftBack'), f'{w}: student is told the draft is back')
        J("()=>spDraftDiscard()"); pg.wait_for_timeout(300)
        ok(pg.input_value('#spPop') == '' and not J("()=>!!studyGet().designDraft"), f'{w}: draft can be discarded')
        # save clears the draft
        pg.select_option('#spType', 'correlational'); pg.fill('#spVars tbody tr:first-child .spName', 'Exam anxiety'); pg.wait_for_timeout(600)
        J("()=>spSave()"); pg.wait_for_timeout(300)
        ok(J("()=>studyGet().design.type")=='correlational' and not J("()=>!!studyGet().designDraft"), f'{w}: save keeps the plan and clears the draft')
        J("()=>spOpen()"); pg.wait_for_timeout(300)
        ok(not pg.is_visible('#spDraftBack'), f'{w}: no draft note after saving')
        pg.select_option('#spType', 'review'); pg.wait_for_timeout(100)
        ok(not pg.is_visible('#spSecWho') and not pg.is_visible('#spSecVars') and pg.is_visible('#spRevNote'), f'{w}: a review hides who/variables sections')
        J("()=>spClose()")
        b.close()
    # card labels belong to phones only
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("()=>subOpen('lit','B2')"); pg.wait_for_timeout(400)
    pg.evaluate("()=>document.querySelectorAll('#subDlg button').forEach(b=>{if(/Add a row/.test(b.textContent))b.click()})"); pg.wait_for_timeout(300)
    c = pg.evaluate("()=>{const td=document.querySelector('#subDlg table.ph-card-t tbody td');return td?getComputedStyle(td,'::before').content:'none'}")
    ok(c in ('none', 'normal', ''), f'laptop: no card labels inside ordinary tables ({c})')
    b.close()
ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors ' + str(errs[:2]))
print('failures:', len(fails))
sys.exit(1 if fails else 0)
