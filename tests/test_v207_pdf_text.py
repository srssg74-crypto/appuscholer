"""Version 207: the two checks read a paper's stored text straight through a page break and show tables as plain words.
The page texts below have the shape shExtractPdf stores for a two-page PDF with a running head and a table."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright

fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

HEAD = 'Rao and Iyer: Stress and sleep in students'
P1 = (HEAD + '\nIntroduction\nLoneliness was common among first year students in this sample and it was\n'
      'linked with late night phone use. A total of 1,240 students from three colleges took part\n'
      'in the survey, and peer support did not buffer the effect in\n1\n'
      '\ue012Variable\ue014Mean\ue014SD\ue013Stress\ue01421.4\ue0145.2\ue013Sleep\ue0147.9\ue0143.1')
P2 = (HEAD + '\nany of the colleges that were studied. The effect size was d = .45 in the adjusted\nmodel.\n2')
LIB = [{'cid': 'r', 'author': 'Rao, A.', 'year': '2020', 'title': 'Stress', 'type': 'Journal article', 'shelf': 's1'}]
C = '<span class="cit" contenteditable="false" data-cid="r">(Rao, 2020)</span>'
BODY = ('<p>“peer support did not buffer the effect in any of the colleges that were studied” ' + C + '.</p>'
        '<p>Mean stress was 21.4 ' + C + '.</p>')
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1280, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    q, n = pg.evaluate("""async([lib,body,a,c])=>{await shPut({id:'s1',title:'Stress',pages:[a,c]});citSaveLib(lib);editor.innerHTML=body;
      await qvRun(); await cnumRun(); return [document.getElementById('qvOut').textContent, document.getElementById('cnumOut').textContent]}""", [LIB, BODY, P1, P2])
    ok('Found word for word in your copy, PDF page 1' in q, 'quotation across a page break is found: ' + q[-200:])
    ok('In your copy, PDF page 1' in n, 'number in a table is found: ' + n[-220:])
    ok('Stress 21.4 5.2' in n and not any('\ue000' <= ch <= '\uf8ff' for ch in n), 'table line reads as plain words')
    one = pg.evaluate("(t)=>qvPageParts([t])[0].body", P1)
    ok(HEAD in one, 'a one-page paper keeps its first line')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors: %s' % errs)
    b.close()
print('FAILS:', fails) if fails else print('ALL PASSED')
sys.exit(1 if fails else 0)
