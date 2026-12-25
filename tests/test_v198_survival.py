"""Version 198: Kaplan-Meier and log-rank in the Statistics Lab, checked against scipy."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import harness
import numpy as np
from scipy import stats
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

# Made-up follow-up data: weeks, event (1) or censored (0)
A = [(6,1),(6,1),(6,1),(6,0),(7,1),(9,0),(10,1),(10,0),(11,0),(13,1),(16,1),(17,0),(19,0),(20,0),(22,1),(23,1),(25,0),(32,0),(32,0),(34,0),(35,0)]
B = [(1,1),(1,1),(2,1),(2,1),(3,1),(4,1),(4,1),(5,1),(5,1),(8,1),(8,1),(8,1),(8,1),(11,1),(11,1),(12,1),(12,1),(15,1),(17,1),(22,1),(23,1)]
def sample(g):
    return stats.CensoredData.right_censored([t for t, e in g], [e == 0 for t, e in g])
def ref_median(g):
    s = stats.ecdf(sample(g)).sf
    for t, v in zip(s.quantiles, s.probabilities):
        if v <= 0.5 + 1e-9: return t
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("document.getElementById('statsDlg').showModal()")
    def run(rows, group=True):
        csv = 'weeks,relapse,arm\n' + '\n'.join('%s,%s,%s' % r for r in rows)
        pg.evaluate("document.getElementById('statsResults').innerHTML=''")
        pg.evaluate("s=>{document.getElementById('statsPaste').value=s;statsParse()}", csv)
        pg.wait_for_timeout(300)
        pg.evaluate("g=>{document.getElementById('statsTest').value='survival';statsFieldsRender();document.getElementById('sf_time').value='0';document.getElementById('sf_event').value='1';if(g)document.getElementById('sf_grp').value='2';window._genOk=true;statsRunNow()}", group)
        pg.wait_for_timeout(500)
        return pg.inner_text('#statsResults')
    rows = [(t, e, 'drug') for t, e in A] + [(t, e, 'placebo') for t, e in B]
    t = run(rows)
    lr = stats.logrank(sample(A), sample(B))
    ok('χ²(1) = %.2f' % (lr.statistic**2) in t, 'log-rank chi-square %.2f' % lr.statistic**2)
    for g, name in ((A, 'drug'), (B, 'placebo')):
        ok(re.search(r'%s\s+21\s+%d\s+%d\s+%d\b' % (name, sum(e for _, e in g), sum(1-e for _, e in g), ref_median(g)), t), '%s counts and median %s' % (name, ref_median(g)))
    ok('not reached' in t, 'an interval end that is never reached is said so')
    # survival values and log-log interval against scipy
    got = pg.evaluate("a=>{const s=a.map(r=>({t:r[0],e:r[1]}));return stkKM('x',s).steps.map(p=>[p.t,p.S,p.lo,p.hi])}", A)
    sf = stats.ecdf(sample(A)).sf; ci = sf.confidence_interval(method='log-log')
    ref = {q: (v, l, h) for q, v, l, h in zip(sf.quantiles, sf.probabilities, ci.low.probabilities, ci.high.probabilities)}
    ok(all(abs(x[1]-ref[x[0]][0]) < 1e-9 and abs(x[2]-ref[x[0]][1]) < 1e-6 and abs(x[3]-ref[x[0]][2]) < 1e-6 for x in got), 'curve and interval match scipy')
    one = run(rows, group=False)
    ok('N = 42' in one and 'Log-rank' not in one, 'no groups: one curve, no test')
    # three groups: matches the general form worked out here
    C = [(t + 3, e) for t, e in B]
    g3 = [A, B, C]; allt = sorted({t for g in g3 for t, e in g if e})
    O = np.zeros(3); E = np.zeros(3); V = np.zeros((3, 3))
    for tt in allt:
        n = np.array([sum(1 for t_, _ in g if t_ >= tt) for g in g3], float); d_ = np.array([sum(1 for t_, e in g if t_ == tt and e) for g in g3], float)
        N, D = n.sum(), d_.sum(); O += d_; E += D*n/N
        if N > 1: V += D*(N-D)/(N-1)*(np.diag(n/N)-np.outer(n/N, n/N))
    chi = (O-E)[:2] @ np.linalg.solve(V[:2, :2], (O-E)[:2])
    t3 = run(rows + [(t_, e, 'other') for t_, e in C])
    ok('χ²(2) = %.2f' % chi in t3, 'three groups chi-square %.2f' % chi)
    ok('Kaplan' not in run([(1, 2, 'a'), (2, 1, 'b')]), 'event codes other than 1 and 0 refused')
    ok('Kaplan' not in run([(1, 0, 'a'), (2, 0, 'b')]), 'no events refused')
    every = run([(t_, 1, 'a') for t_, _ in B], group=False)
    ok('events = 21, censored = 0' in every, 'all events and none censored still runs')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('FAILS:', fails); sys.exit(1 if fails else 0)
