"""Version 149: a visible "Export my data" button in the project bar.
It sits beside New project, fits on a phone, speaks Hindi, and downloads the same backup file as Backup."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    for vp in [{'width': 1366, 'height': 768}, {'width': 390, 'height': 844}]:
        errs = []
        b = p.chromium.launch(); ctx = b.new_context(viewport=vp, service_workers='block', accept_downloads=True)
        harness.prepare(ctx); ctx.add_init_script(harness.GATE_BYPASS)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        r = pg.evaluate("""(()=>{const b=document.getElementById('exportMyDataBtn');if(!b)return null;const r=b.getBoundingClientRect();
          return {vis:b.offsetParent!==null&&r.width>0, inside:r.left>=0&&r.right<=innerWidth+1, txt:b.textContent.trim(), h:r.height}})()""")
        ok(r is not None, 'button exists at %dpx' % vp['width'])
        if r:
            ok(r['vis'], 'button is visible at %dpx' % vp['width'])
            ok(r['inside'], 'button fits the screen at %dpx' % vp['width'])
            ok('Export my data' in r['txt'], 'English label at %dpx (%s)' % (vp['width'], r['txt']))
            ok(r['h'] >= 24, 'button is tall enough to tap at %dpx' % vp['width'])
        pg.evaluate("localStorage.setItem('appu_docs', JSON.stringify([{id:'d1',name:'Test doc',html:'<p>hello</p>',updated:Date.now()}]))")
        with pg.expect_download(timeout=8000) as d:
            pg.click('#exportMyDataBtn')
        f = d.value
        ok(f.suggested_filename.startswith('appuscholar') and f.suggested_filename.endswith('.json'), 'download is an Appuscholar backup (%s)' % f.suggested_filename)
        data = json.load(open(f.path(), encoding='utf-8'))
        blob = json.dumps(data)
        ok('Test doc' in blob, 'backup holds the document')
        ok('appu_api_key' not in blob and 'apiKey' not in blob, 'backup holds no AI key')
        if vp['width'] > 400:
            ok(pg.evaluate("document.getElementById('exportMyDataBtn').closest('header')!==null"), 'on a wide screen the button sits in the top bar')
            pg.click('#langBtn')
            pg.wait_for_timeout(400)
            t = pg.evaluate("document.getElementById('exportMyDataBtn').textContent.trim()")
            ok('मेरा डेटा' in t, 'Hindi label (%s)' % t)
        ok(not errs, 'no page errors at %dpx %s' % (vp['width'], errs[:2]))
        b.close()
print('ALL PASS' if not fails else 'FAILURES: %d' % len(fails))
sys.exit(1 if fails else 0)
