"""Version 202: quotations in the draft are looked for in the student's own copy of the cited paper."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright

fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

PAGE1 = ('Introduction. Loneliness was common among first year students in this sample, and it was linked with '
         'late night phone use. ' * 3)
PAGE2 = ('Discussion. The association between perceived stress and poor sleep quality remained signifi-\ncant after '
         'adjusting for age and sex. Peer support did not buffer the effect in any of the three colleges studied. '
         'हमारे अध्ययन में परीक्षा का तनाव नींद की कमी से जुड़ा पाया गया था।')
LIB = [
    {'cid': 'r', 'author': 'Rao, A.', 'year': '2020', 'title': 'Stress and sleep in students', 'type': 'Journal article', 'shelf': 's1'},
    {'cid': 'n', 'author': 'Nair, K.', 'year': '2019', 'title': 'A paper with no copy', 'type': 'Journal article'},
    {'cid': 'z', 'author': 'Zutshi, P.', 'year': '2018', 'title': 'A scanned paper', 'type': 'Journal article', 'shelf': 's2'},
]
def cit(c): return '<span class="cit" contenteditable="false" data-cid="%s">(x)</span>' % c
BODY = ''.join('<p>%s</p>' % x for x in [
    'Rao found that “the association between perceived stress and poor sleep quality remained significant after adjusting for age and sex” ' + cit('r') + '.',
    'They add that “peer support did not reduce the effect in any of the three colleges studied” ' + cit('r') + '.',
    'They say "students should be screened for depression at admission every year" ' + cit('r') + '.',
    cit('r') + ' wrote that “the association between perceived stress … remained significant after adjusting”.',
    'Another claim is that “screen time predicts examination failure in most students” ' + cit('n') + '.',
    'One author writes “nothing on this page can be read by the app at all” ' + cit('z') + '.',
    'A floating line says “sleep is the best predictor of marks in college” and no more.',
    'लेखक के अनुसार “परीक्षा का तनाव नींद की कमी से जुड़ा पाया गया था” ' + cit('r') + '.',
    'As Rao (2020) wrote, “peer support did not buffer the effect in any of the three colleges”.',
    'The word “resilience” alone is not checked.',
])

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1280, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("""async([lib,body,p1,p2])=>{
      await shPut({id:'s1',title:'Stress and sleep in students',pages:[p1,p2]});
      await shPut({id:'s2',title:'A scanned paper',pages:['','']});
      citSaveLib(lib); editor.innerHTML=body; await qvRun();}""", [LIB, BODY, PAGE1, PAGE2])
    rows = pg.evaluate("[...document.querySelectorAll('#qvOut > div')].map(d=>d.textContent)")
    ok(len(rows) == 9, 'nine quotations read, the single word left out: %d' % len(rows))
    want = [('Found word for word', 'PDF page 2'), ('differs by 1 word', 'did not buffer'), ('Not found in your copy', 'Rao (2020)'),
            ('Found word for word', 'PDF page 2'), ('no copy of this paper', 'Nair (2019)'), ('no readable text', 'Zutshi (2018)'),
            ('No source next to this quotation', 'sleep is the best'), ('Found word for word', 'PDF page 2'), ('Found word for word', 'Rao (2020)')]
    for i, (a, c) in enumerate(want):
        t = rows[i] if i < len(rows) else ''
        ok(a in t and c in t, 'row %d: %s / %s -> %s' % (i + 1, a, c, t[:200]))
    ok('4 of 9' in pg.inner_text('#qvOut') or '4 of 9' in pg.evaluate("document.getElementById('qvOut').textContent"), 'count of exact matches')
    ok(pg.evaluate("editor.innerText").count('did not reduce') == 1, 'draft is not changed')
    pg.evaluate("toggleLang()"); pg.evaluate("qvRun()"); pg.wait_for_timeout(400)
    h = pg.evaluate("document.getElementById('qvOut').textContent")
    ok('हूबहू' in h and 'Found word' not in h, 'Hindi result lines')
    pg.evaluate("editor.innerHTML='<p>No quotes here.</p>'; qvRun()"); pg.wait_for_timeout(300)
    ok('कोई quotation नहीं' in pg.evaluate("document.getElementById('qvOut').textContent"), 'empty state')
    bad = [e for e in errs if e[0] == 'pageerror']
    ok(not bad, 'no page errors: %s' % bad)
    b.close()
print('FAILS:', fails) if fails else print('ALL PASSED')
sys.exit(1 if fails else 0)
