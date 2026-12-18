"""Version 158: the phone pass. At iPhone size (390 x 844) nothing in the research steps sheet or the study plan
runs past the right edge, Close stays in view, the current stage is in view in the strip, step codes (A1, B2) are
not shown as text, and the bottom bar steps aside while a dialog is open."""
import re, sys
import harness
from playwright.sync_api import sync_playwright

fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

errs = []
with sync_playwright() as p:
    b, pg = harness.new_page(p, errs, {'width': 390, 'height': 844})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J = pg.evaluate
    ok(J("getComputedStyle(document.getElementById('stageBar')).display") == 'none', 'phone: the 1-6 circles give way to the Steps tab')
    ok(J("getComputedStyle(document.getElementById('phNav')).display") != 'none', 'phone: bottom bar shown with no dialog open')

    WIDE = """(()=>{const d=document.getElementById('subDlg');return [...d.querySelectorAll('*')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>392&&!e.closest('#subTabs')}).length})()"""
    for st, sid in [('idea', 'A1'), ('lit', 'B2'), ('lit', 'B6'), ('design', 'C4'), ('collect', 'D6')]:
        J(f"subOpen('{st}','{sid}')"); pg.wait_for_timeout(400)
        if sid in ('B2', 'D6'):
            J("document.querySelectorAll('#subMain .btn-purple').forEach(b=>{if(/Add a row/.test(b.textContent))b.click()})"); pg.wait_for_timeout(300)
        ok(J(WIDE) == 0, f'{sid}: nothing runs past the right edge')
        c = J("(()=>{const r=document.querySelector('#subDlg .sub-close').getBoundingClientRect();return [r.left,r.right,r.top]})()")
        ok(c[0] >= 0 and c[1] <= 390 and c[2] >= 0, f'{sid}: Close is on screen without scrolling')
        t = J("(()=>{const s=document.getElementById('subTabs').getBoundingClientRect(),b=document.querySelector('#subTabs .sub-tab.on').getBoundingClientRect();return [b.left>=s.left-1,b.right<=s.right+1]})()")
        ok(all(t), f'{sid}: the current stage is fully in view in the strip')
        h = pg.inner_text('#subMain h2')
        ok(not re.search(r'\b[A-F]\d{1,2}\b', h), f'{sid}: heading shows the step name only ({h!r})')
        ok(J("getComputedStyle(document.getElementById('phNav')).display") == 'none', f'{sid}: bottom bar hidden while the sheet is open')
    main = pg.inner_text('#subDlg')
    J("subOpen('lit','B6')"); pg.wait_for_timeout(400)
    t6 = pg.inner_text('#subMain')
    ok('“Choose the review type”' in t6 and not re.search(r'\bB1\b', t6), 'B6: "B1" in running text reads as the step name')
    ok(not re.search(r'\b[A-F]\d{1,2}\b', pg.inner_text('#s1Sub')), 'step buttons carry names, no codes')
    ok('⬜' not in pg.inner_text('#subDlg'), 'no grey squares for "not started"')
    J("subOpen('idea','A1')"); pg.wait_for_timeout(300)
    ok('·' not in J("(document.querySelector('.s1-dec .s1-a')||{}).textContent||''"), 'decision choices have no dots to wrap onto a new line')
    J("document.getElementById('subDlg').close()"); pg.wait_for_timeout(200)
    ok(J("getComputedStyle(document.getElementById('phNav')).display") != 'none', 'bottom bar back after the sheet closes')

    J("spOpen()"); pg.wait_for_timeout(400)
    ok(J("(()=>{const d=document.getElementById('spDlg');return d.scrollWidth<=d.clientWidth+1})()"), 'study plan: no sideways scrolling')
    ok(J("[...document.querySelectorAll('#spType option')].every(o=>!/:/.test(o.textContent))"), 'study plan: design list shows names only')
    pg.select_option('#spType', 'case-control'); pg.wait_for_timeout(200)
    ok('looking back' in pg.inner_text('#spTypeNote'), 'study plan: the chosen design is explained under the field')
    ok(J("document.querySelector('#spType option').textContent") == 'Choose…', 'study plan: empty choice reads "Choose…"')
    w = J("(()=>{const i=document.querySelector('#spVars .spName'),d=document.getElementById('spDlg');return i.getBoundingClientRect().width/d.clientWidth})()")
    ok(w > 0.6, f'study plan: variable name box uses the card width ({w:.2f})')
    ok(J("getComputedStyle(document.querySelector('#spVars thead')).display") == 'none' and 'Measured with' in J("getComputedStyle(document.querySelector('#spVars td:nth-child(4)'),'::before').content"), 'study plan: each variable is a card with its own labels')
    ok(J("getComputedStyle(document.getElementById('phNav')).display") == 'none', 'study plan: bottom bar hidden')
    J("document.getElementById('spDlg').close()")
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors ' + str(errs[:2]))
    b.close()

    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("subOpen('lit','B2')"); pg.wait_for_timeout(400)
    ok(pg.is_visible('#subDlg .sub-ttl') and pg.is_visible('#subDlg .sub-close'), 'laptop: title and Close shown')
    ok(pg.evaluate("getComputedStyle(document.querySelector('#subDlg .log-tbl thead')||document.body).display") != 'none', 'laptop: tables keep their header row')
    b.close()

print('failures:', len(fails))
sys.exit(1 if fails else 0)
