"""Version 156: the path map. "Which test fits my data?" shows goal, then the test, then reporting, and marks
where the student is and why; after every Statistics Lab result a band says what to report and what is in it."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(__file__)
CSV = open(os.path.join(HERE, 'stats_data.csv')).read()
OUT = '/tmp/pmap_shots'; os.makedirs(OUT, exist_ok=True)
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

def states(J):
    return J("[...document.querySelectorAll('#tgPanel .pmap-band')].map(b=>b.className.match(/pm-(\\w+)/)[1])")

with sync_playwright() as p:
    for size, tag in [({'width': 1366, 'height': 820}, 'laptop'), ({'width': 390, 'height': 844}, 'phone')]:
        errors = []; b, pg = new_page(p, errors, size); J = lambda js, *a: pg.evaluate(js, *a)
        pg.goto(harness.BASE); pg.wait_for_timeout(2000)
        J("statsOpen()"); pg.wait_for_timeout(300)
        J("tgToggle()"); pg.wait_for_timeout(100)
        ok(states(J) == ['now', 'next', 'next'], tag + ': at the start the goal band is current, the others wait')
        why = J("document.querySelector('#tgPanel .pmap-why').innerText")
        ok('Everything else follows' in why, tag + ': the map says why this step comes now')
        J("tgAnswer('goal','compare')"); J("tgAnswer('cmpOut','scale')")
        ok(states(J) == ['done', 'now', 'next'], tag + ': after the goal, the test band is current')
        t = J("document.querySelector('#tgPanel .pmap').innerText")
        ok('Compare groups or times' in t and 'Score is a number' in t and 'Number of groups' in t, tag + ': answers so far and the next question appear in the map')
        J("tgAnswer('cmpDes','two')"); J("tgAnswer('smp','ind')")
        ok(states(J) == ['done', 'done', 'now'], tag + ': with a test chosen, the report band is current')
        t = J("document.querySelector('#tgPanel .pmap').innerText")
        ok("Hedges' g" in t and '95% confidence interval' in t and 'in your words' in t, tag + ': report band names this test\'s effect size and the plain sentence')
        ok(J("document.querySelector('#tgPanel .pmap-band[aria-current=step]')!==null"), tag + ': current band marked for screen readers')
        if tag == 'phone':
            ok(J("document.documentElement.scrollWidth<=window.innerWidth+1"), 'phone: no sideways scrolling')
            ok(J("(()=>{const b=[...document.querySelectorAll('#tgPanel .pmap-band')].map(x=>x.getBoundingClientRect());return b[1].top>b[0].bottom-1&&b[2].top>b[1].bottom-1})()"), 'phone: bands stack top to bottom')
        else:
            ok(J("(()=>{const b=[...document.querySelectorAll('#tgPanel .pmap-band')].map(x=>x.getBoundingClientRect());return Math.abs(b[0].top-b[2].top)<2&&b[2].left>b[0].left})()"), 'laptop: bands sit side by side')
        try:
            pg.locator('#tgPanel').scroll_into_view_if_needed(); pg.locator('#tgPanel').screenshot(path=OUT + '/guide_' + tag + '.png')
        except Exception as e:
            print('shot skipped', e)
        # A real result: t-test on the sample data
        J("""t=>{document.getElementById('statsPaste').value=t;statsParse();window.genFirstOn=()=>false;
          const s=document.getElementById('statsTest');s.value='ttestInd';statsFieldsRender();const idx=n=>window._statsData.cols.findIndex(c=>c.name===n);
          document.getElementById('sf_dv').value=String(idx('score'));document.getElementById('sf_iv').value=String(idx('g2'));statsRunNow()}""", CSV)
        pg.wait_for_timeout(300)
        rt = J("(()=>{const m=document.querySelector('#statsResults .pmap');return m?m.innerText:''})()")
        ok('What to report' in J("(()=>{const m=document.querySelector('#statsResults .pmap');return m?m.getAttribute('aria-label'):''})()"), tag + ': a report band follows the t-test result')
        ok(rt.count('(in this result)') >= 3, tag + ': test value and p, interval and effect size found in the result: ' + rt.replace('\n', ' | ')[:300])
        ok('yours to write' in rt, tag + ': the plain sentence is left to the student')
        if tag == 'laptop':
            J("LS.set('appu_lang','hi')"); J("window._tg={};tgRender()")
            ht = J("document.querySelector('#tgPanel .pmap').innerText")
            ok('लक्ष्य तय करें' in ht and 'यह कदम क्यों' in ht, 'Hindi map')
            J("LS.set('appu_lang','en')")
        try:
            pg.locator('#statsResults').screenshot(path=OUT + '/result_' + tag + '.png')
        except Exception as e:
            print('shot skipped', e)
        b.close()
        real = [e for e in errors if 'Failed to load resource' not in str(e)]
        ok(not real, tag + ': no page errors: %s' % real[:3])
print('\n%d failures' % len(fails)); sys.exit(1 if fails else 0)
