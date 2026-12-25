"""Version 196: Bland-Altman agreement in the Statistics Lab, checked against numpy and scipy."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
import numpy as np
from scipy import stats
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

A = [494,395,516,434,476,557,413,442,650,433,417,656,267,478,178,423,427]
B = [512,430,520,428,500,600,364,380,658,445,432,626,260,477,259,350,451]
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("document.getElementById('statsDlg').showModal()")
    def run(a, bb, same=False):
        csv = 'newm,oldm\n' + '\n'.join('%s,%s' % z for z in zip(a, bb))
        pg.evaluate("s=>{document.getElementById('statsPaste').value=s;statsParse()}", csv)
        pg.wait_for_timeout(300)
        pg.evaluate("same=>{document.getElementById('statsTest').value='blandalt';statsFieldsRender();if(same)document.getElementById('sf_v2').value=document.getElementById('sf_v1').value;window._genOk=true;statsRunNow()}", same)
        pg.wait_for_timeout(500)
        return pg.inner_text('#statsResults')
    t = run(A, B)
    d = np.array(A, float) - np.array(B, float); n = len(d)
    bias, sd = d.mean(), d.std(ddof=1); tc = stats.t.ppf(.975, n-1)
    for name, v in [('bias', bias), ('lower limit', bias-1.96*sd), ('upper limit', bias+1.96*sd),
                    ('bias CI', bias-tc*sd/n**.5), ('limit CI', bias+1.96*sd+tc*sd*(3/n)**.5)]:
        ok('%.2f' % v in t, '%s %.2f shown' % (name, v))
    r = stats.linregress((np.array(A)+np.array(B))/2, d)
    ok('%.2f' % r.slope in t, 'slope %.2f shown' % r.slope)
    ok('Lancet' in t and 'numbers cannot say' in t, 'method credited, no verdict on agreement')
    ok('Test value and p' not in t, 'no p-value checklist for an agreement result')
    ok(pg.evaluate("!!document.querySelector('#statsChartCanvas')||typeof Chart==='undefined'"), 'plot drawn when the chart library is there')
    # a gap that grows with the level is named
    x = [10,20,30,40,50,60,70,80]
    t = run([v*1.3 + e for v, e in zip(x, [0,1,0,-1,0,1,0,-1])], x)
    ok('changes with the size' in t, 'proportional difference named')
    pg.evaluate("document.getElementById('statsResults').innerHTML=''")
    ok('Bland-Altman' not in run([v+2 for v in x], x), 'constant difference: no limits invented')
    ok('Bland-Altman' not in run(A, B, same=True), 'same column twice refused')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('FAILS:', fails); sys.exit(1 if fails else 0)
