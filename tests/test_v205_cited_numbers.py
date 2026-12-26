"""Version 205: numbers given with a citation are looked for in the student's own copy of that paper."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright

fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

P1 = ('Method. A total of 1,240 students from 3 colleges took part and completed the scales. ' * 2 +
      'Participants were aged 18 to 24 years and were recruited from hostels and day scholars alike.')
P2 = ('Results. Interviews produced four coping strategies used by students. Poor sleep was reported by 41.7% of the sample. '
      'The effect of stress on sleep was d = .45 and remained after adjustment. Nine tables follow in the appendix section.')
LIB = [{'cid': 'r', 'author': 'Rao, A.', 'year': '2020', 'title': 'Stress', 'type': 'Journal article', 'shelf': 's1'},
       {'cid': 'n', 'author': 'Nair, K.', 'year': '2019', 'title': 'No copy', 'type': 'Journal article'}]
def cit(c, t='(Rao, 2020)'): return '<span class="cit" contenteditable="false" data-cid="%s">%s</span>' % (c, t)
BODY = ''.join('<p>%s</p>' % x for x in [
    'The study had 1240 students ' + cit('r') + '.',                       # 0 ok
    'Students used four coping strategies ' + cit('r') + '.',              # 1 ok
    'Students used three strategies ' + cit('r') + '.',                    # 2 far (3 colleges)
    'Poor sleep affected 42% of students ' + cit('r') + '.',               # 3 rounded
    'The effect was d = 0.45 ' + cit('r') + '.',                           # 4 ok
    'As many as 67% dropped out ' + cit('r') + '.',                        # 5 none
    'Nair found 30 cases ' + cit('n', '(Nair, 2019)') + '.',               # 6 no copy
    'Our rate of 55% was higher than in Rao (2020).',                      # own, left out
    'In 2018, Table 2 of the PHQ-9 study gave p < .05 with a 95% CI ' + cit('r') + '.',  # nothing to check
    'A number with no citation, 88%, is not read.',
    'Rao (2020, p. 45) wrote that “about 99 students left” early.',
])
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1280, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("""async([lib,body,a,c])=>{await shPut({id:'s1',title:'Stress',pages:[a,c]});
      citSaveLib(lib); editor.innerHTML=body; await cnumRun();}""", [LIB, BODY, P1, P2])
    rows = pg.evaluate("[...document.querySelectorAll('#cnumOut > div')].map(d=>d.textContent)")
    ok(len(rows) == 7, 'seven numbers checked or listed: %d %s' % (len(rows), [r[:40] for r in rows]))
    want = [('1240', 'PDF page 1'), ('four coping', 'PDF page 2'), ('three strategies', 'not near'), ('42%', 'gives 41.7'),
            ('0.45', 'PDF page 2'), ('67%', 'not found'), ('30', 'no copy')]
    for i, (x, y) in enumerate(want):
        t = rows[i] if i < len(rows) else ''
        ok(x in t and y in t, 'row %d: %s / %s -> %s' % (i + 1, x, y, t[:220]))
        if x == '0.45': ok('d = .45' in t, 'the paper line keeps the equals sign')
    h = pg.evaluate("document.getElementById('cnumOut').textContent")
    ok('4 of 6' not in h and '3 of 6' in h, 'count: ' + h[:80])
    ok('left out' in h, 'own-study sentence left out and said so')
    pg.evaluate("toggleLang()"); pg.evaluate("cnumRun()"); pg.wait_for_timeout(400)
    h = pg.evaluate("document.getElementById('cnumOut').textContent")
    ok('आपकी copy में है' in h, 'Hindi result lines')
    pg.evaluate("editor.innerHTML='<p>Nothing to check.</p>'; cnumRun()"); pg.wait_for_timeout(300)
    ok('नहीं मिला' in pg.evaluate("document.getElementById('cnumOut').textContent"), 'empty state')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors: %s' % errs)
    b.close()
print('FAILS:', fails) if fails else print('ALL PASSED')
sys.exit(1 if fails else 0)
