"""Version 151: beta feedback form, terms of use links, privacy notice 2026-12-v3.
The form opens from Help and from the beta window, sends one text report through backend.sendReport
(first line BETA FEEDBACK), asks for at least one answer, works in Hindi and fits a phone. The reminder
appears only after three days of use, once per 14 days, and not after feedback was sent."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH = open(os.path.join(ROOT, 'auth.html'), encoding='utf-8').read()
ok("version:'2026-12-v3'" in AUTH and 'beta feedback' in AUTH, 'the privacy notice in the app mentions beta feedback, version 2026-12-v3')
ok(AUTH.count('appuscholar.com/terms.html') >= 3, 'sign-up links the terms of use')
ADMIN = open(os.path.join(ROOT, 'admin.html'), encoding='utf-8').read()
ok('fbSummary' in ADMIN and 'Sync would help' in ADMIN, 'the admin page summarises feedback')

# acctBackend() returns appuBackend itself (index.html), so the mock has the same shape.
MOCK = """window.__sent=[];window.acctBackend=async()=>({sendReport:async(r)=>{window.__sent.push(r);return true}});"""

with sync_playwright() as p:
    for vp in [{'width': 1366, 'height': 800}, {'width': 390, 'height': 844}]:
        errors = []; b, pg = new_page(p, errors, vp); J = lambda js: pg.evaluate(js)
        pg.goto(harness.BASE); pg.wait_for_timeout(1500)
        w = vp['width']
        J(MOCK)
        # from the beta window
        J("betaInfo()"); pg.wait_for_timeout(300)
        t = J("document.getElementById('betaDlg').innerHTML")
        ok('Beta feedback' in t and 'terms.html' in t, 'the beta window offers Beta feedback and the terms (%d px)' % w)
        J("document.getElementById('betaDlg').close()")
        if w > 400:
            J("document.getElementById('helpDlg').showModal()"); pg.wait_for_timeout(200)
            pg.click("#helpDlg button:has-text('Beta feedback')"); pg.wait_for_timeout(300)
        else:
            J("fbOpen()"); pg.wait_for_timeout(300)
        ok(J("document.getElementById('fbDlg').open"), 'the feedback form opens (%d px)' % w)
        r = J("(()=>{const d=document.getElementById('fbDlg').getBoundingClientRect();return [d.left>=0,d.right<=innerWidth+1]})()")
        ok(all(r), 'the form fits the screen (%d px)' % w)
        ok('Do not paste your thesis' in J("document.getElementById('fbDlg').innerText"), 'the form warns not to paste thesis or participant data')
        # empty send is refused
        pg.click('#fbSendBtn'); pg.wait_for_timeout(300)
        ok(J("window.__sent.length") == 0 and J("document.getElementById('fbDlg').open"), 'an empty form is not sent')
        # fill and send
        pg.check("#fbDlg input[name=fb_used][value=synopsis]"); pg.check("#fbDlg input[name=fb_used][value=reading]")
        pg.check("#fbDlg input[name=fb_done][value=partly]"); pg.check("#fbDlg input[name=fb_ease][value='5']")
        pg.fill('#fbHard', 'Finding the synopsis part'); pg.fill('#fbAdd', 'A synopsis writer')
        pg.check("#fbDlg input[name=fb_device][value=phone]"); pg.check("#fbDlg input[name=fb_sync][value=alot]"); pg.check("#fbDlg input[name=fb_guide][value=little]")
        pg.click('#fbSendBtn'); pg.wait_for_timeout(500)
        sent = J("window.__sent")
        ok(len(sent) == 1, 'one feedback report is sent (%d px)' % w)
        if sent:
            tx = sent[0]['text']
            ok(tx.startswith('BETA FEEDBACK\n') and 'Used for: synopsis, reading' in tx and 'Done: partly' in tx and 'Ease (1-7): 5' in tx, 'answers are in the report text')
            ok('Sync would help: alot' in tx and 'Guide link would help: little' in tx and 'Device: phone' in tx, 'the sync and guide answers are in it')
            ok('Hardest: Finding the synopsis part' in tx and 'Add or change: A synopsis writer' in tx, 'the written answers are in it')
            ok(sent[0]['facts'].startswith('screen ') and 'language en' in sent[0]['facts'] and str(sent[0]['appVersion']).startswith(str(J('APP_VERSION'))), 'only screen size, language and version go with it')
        ok(not J("document.getElementById('fbDlg').open"), 'the form closes after sending')
        ok(J("LS.get('appu_fb_sent')") is not None, 'the app remembers feedback was sent')
        ok(not errors, 'no page errors (%d px) %s' % (w, errors[:3]))
        b.close()

    # Hindi, and the reminder rules
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 800}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J("toggleLang()"); pg.wait_for_timeout(300); J("fbOpen()"); pg.wait_for_timeout(200)
    t = J("document.getElementById('fbDlg').innerText")
    ok('Beta के बारे में आपकी राय' in t and 'राय भेजें' in t and 'thesis' in t, 'the form speaks Hindi')
    J("document.getElementById('fbDlg').close()"); J("toggleLang()")
    J("LS.rm('appu_fb_days');LS.rm('appu_fb_nudged');LS.rm('appu_fb_sent');var n=document.getElementById('fbNudge');if(n)n.remove()")
    J("fbNudge()")
    ok(not J("!!document.getElementById('fbNudge')"), 'no reminder on the first day')
    J("LS.set('appu_fb_days',JSON.stringify(['2026-12-01','2026-12-03']));fbNudge()")
    ok(J("!!document.getElementById('fbNudge')"), 'a reminder after the third day of use')
    J("document.getElementById('fbNudge').remove();fbNudge()")
    ok(not J("!!document.getElementById('fbNudge')"), 'not again within 14 days')
    J("LS.set('appu_fb_nudged',String(Date.now()-15*864e5));LS.set('appu_fb_sent',new Date().toISOString().slice(0,10));fbNudge()")
    ok(not J("!!document.getElementById('fbNudge')"), 'never soon after feedback was sent')
    J("LS.rm('appu_fb_sent');fbNudge()")
    ok(J("!!document.getElementById('fbNudge')"), 'again after 14 days if nothing was sent')
    pg.click("#fbNudge .btn-purple"); pg.wait_for_timeout(200)
    ok(J("document.getElementById('fbDlg').open"), '"Tell us" opens the form')
    ok(not errors, 'no page errors %s' % errors[:3])
    b.close()
    # "Report a problem" -> "Send to the Appuscholar team" uses the same channel (was broken before 151)
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 800}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500); J(MOCK); J("window.APPUSCHOLAR_FIREBASE_CONFIG=window.APPUSCHOLAR_FIREBASE_CONFIG||{}")
    J("repOpen()"); pg.wait_for_timeout(200); pg.fill('#repText', 'The chart button does nothing')
    J("repTeam()"); pg.wait_for_timeout(600)
    sent = J("window.__sent")
    ok(len(sent) == 1 and sent[0]['text'] == 'The chart button does nothing', 'a problem report reaches the team channel')
    ok(not errors, 'no page errors (report) %s' % errors[:3])
    b.close()
print('ALL PASS' if not fails else 'FAILURES: %d' % len(fails)); sys.exit(1 if fails else 0)
