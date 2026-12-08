"""Version 144: beta basics.
- A BETA badge on every screen size explains what beta means; students who joined earlier see it once.
- The backup reminder also counts study work (plan, questionnaire, form key), not only words.
- Sign-up asks the student to tick that they understand the app is in beta.
- Feasibility without an AI key gives a fixed-rule checklist instead of a dead end.
- Reports to the team are built but switched off until the privacy notice mentions them."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH = open(os.path.join(ROOT, 'auth.html'), encoding='utf-8').read()
BACK = open(os.path.join(ROOT, 'backend.js'), encoding='utf-8').read()
ok('appu-beta' in AUTH and "if(!$('appu-beta').checked)" in AUTH, 'sign-up needs the beta tick')
ok("version:'2026-12-v3'" in AUTH and 'problem report' in AUTH, 'the privacy notice mentions problem reports, with a new version')
ok('sendReport(' in BACK and "collection(db,'reports')" in BACK and 'listReports(' in BACK, 'backend can send and list reports')
with sync_playwright() as p:
    for vp in [{'width': 1366, 'height': 768}, {'width': 390, 'height': 844}]:
        errs = []
        b = p.chromium.launch(); ctx = b.new_context(viewport=vp, service_workers='block'); harness.prepare(ctx); ctx.add_init_script(harness.GATE_BYPASS)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        r = pg.evaluate("(()=>{const b=document.getElementById('betaBadge');const r=b.getBoundingClientRect();return [b.offsetParent!==null,r.width>0,r.right<=innerWidth]})()")
        ok(all(r), 'BETA badge is visible at %dpx' % vp['width'])
        if vp['width'] > 400:
            pg.click('#betaBadge'); pg.wait_for_timeout(300)
            t = pg.evaluate("document.getElementById('betaDlg').innerText")
            ok('backup' in t.lower() and 'supervisor' in t, 'the badge explains beta')
            pg.evaluate("document.getElementById('betaDlg').close()")
            # first visit after the update shows it once
            pg.evaluate("localStorage.removeItem('appu_beta_seen');betaFirstSeen()"); pg.wait_for_timeout(300)
            seen = pg.evaluate("[!!(document.getElementById('betaDlg')&&document.getElementById('betaDlg').open),localStorage.getItem('appu_beta_seen')]")
            ok(seen == [True, '1'], 'a student who joined earlier sees the beta note once: ' + str(seen))
            pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
            # backup reminder for study work with few words
            r = pg.evaluate("""(()=>{localStorage.removeItem('appu_last_backup');localStorage.removeItem('appu_backup_snooze');const o=studyGet();o.design={type:'correlational'};o.qn={built:true};studySet(o);backupNudgeCheck();const n=document.getElementById('backupNudge');return [n.style.display,document.getElementById('backupNudgeText').textContent]})()""")
            ok(r[0] == 'block' and 'study' in r[1].lower(), 'backup reminder appears for study work: ' + r[1][:80])
            # feasibility without a key
            r = pg.evaluate("""(()=>{showTool('idea');document.getElementById('ideaTopic').value='What is the impact of social media on anxiety in school students?';document.getElementById('ideaResources').value='about 60 students from two schools';document.getElementById('ideaTimeframe').value='2 months';ideaAssess();return ideaChecklist('What is the impact of social media on anxiety in school students?','about 60 students from two schools','2 months','')})()""")
            ok('relationship' in r and '60' in r and 'three months' in r and 'guardian' in r, 'no-key checklist flags cause wording, sample size, time and minors')
            r = pg.evaluate("""(()=>{const c=(t,res,tf)=>ideaChecklist(t,res,tf,'');return {
              hi:c('स्कूल के बच्चों पर मोबाइल का प्रभाव','100 छात्र','दो महीने'),yr:c('Sleep and stress','Final-year BA students, 2026 batch, about 60 students','4 months'),
              comma:c('Sleep and stress','1,200 students','1 year'),sop:c('Stress in the school of psychology','minority students, 90 participants','6 months'),clin:c('Burnout in clinical psychology trainees','90 trainees','6 months')}})()""")
            ok('guardian' in r['hi'] and 'relationship' in r['hi'] and 'three months' in r['hi'], 'Hindi words are recognised (school children, impact, two months)')
            ok('about 60 ' in r['yr'] and '2026' not in r['yr'], 'a year is not read as the sample size')
            ok('about 1200 ' in r['comma'] and 'three months' not in r['comma'], '"1,200" is read whole and "1 year" is a real timeframe')
            ok('guardian' not in r['sop'] and 'hospital' not in r['clin'], 'no false alarms for "school of psychology", "minority" or "clinical"')
            ok(pg.evaluate("document.querySelectorAll('dialog[open]').length") == 0, 'no key window pops up for the checklist')
            # report to the team: shown when the account backend is configured, hidden when it is not
            pg.evaluate("repOpen()")
            cfg = pg.evaluate("!!window.APPUSCHOLAR_FIREBASE_CONFIG")
            ok(pg.evaluate("document.getElementById('repTeam').style.display") == ('' if cfg else 'none'), 'Send to the team follows the account setup (configured: %s)' % cfg)
        real = [e for e in errs]
        ok(not real, 'no page errors: ' + str(real[:2]))
        b.close()
sys.exit(1 if fails else 0)
