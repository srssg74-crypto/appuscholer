"""Version 152: two reviewer checks in the synopsis committee check (ideas from Wiley's reviewer guide and
Elsevier's structured peer review): literature out of date, with seminal works the student marks; and the
aim stated at the end of the introduction."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

SEED = r"""(()=>{window.confirm=()=>true;
  openSaveAsProject();document.getElementById('sapName').value='Reviewer checks';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}
  const o=studyGet();o.idea={topic:'Sleep duration and exam anxiety among first-year undergraduates in Jaipur'};
  o.design={type:'correlational',n:'100',pop:'First-year undergraduates',sampling:'convenience',hyp:'H1: Sleep duration is negatively related to exam anxiety.',
    vars:[{name:'Sleep duration',role:'predictor',scale:'own'},{name:'Exam anxiety',role:'outcome',scale:''}]};studySet(o)})()"""
SETSEC = r"""((name,html)=>{const h=[...editor.querySelectorAll('h2')].find(x=>x.textContent.replace(/^\d+\.\s*/,'').startsWith(name));let n=h.nextElementSibling;
  while(n&&!/^H[12]$/.test(n.tagName)){const x=n.nextElementSibling;n.remove();n=x}h.insertAdjacentHTML('afterend',html);editor.dispatchEvent(new Event('input',{bubbles:true}))})"""
def card(J, title):
    return J("(()=>{const c=[...document.querySelectorAll('#synBody .synw-ck')].find(x=>x.innerText.indexOf(%r)>=0);return c?{cls:c.className,t:c.innerText}:null})()" % title)

with sync_playwright() as p:
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 820}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED); J("synwOpen('format')"); pg.wait_for_timeout(300)
    J("synBuildFmt()"); pg.wait_for_timeout(800)
    yr = J("new Date().getFullYear()")
    old1, old2, old3, new1 = yr - 14, yr - 12, yr - 11, yr - 2
    J(SETSEC + "('Introduction','<p>Exam anxiety is common among students (Sharma, %d). Sleep shapes mood (Walker, %d).</p><p>Sleep and anxiety are linked in adults (Kumar, %d).</p>')" % (old1, old2, old3))
    J(SETSEC + "('Review of literature','<p>Few studies have examined sleep and exam anxiety in Indian students (Rao, %d).</p>')" % old2)
    J("synwTab('check')"); pg.wait_for_timeout(300)
    c = card(J, 'Literature out of date')
    ok(c and 'bad' in c['cls'], 'old sources only: literature out of date is flagged')
    ok(c and ('None of the 4 works cited is from %d or later' % (yr - 5)) in c['t'], 'it says how many works and from which year')
    ok(c and 'A gap is claimed from papers ten or more years old' in c['t'] and 'Few studies' in c['t'], 'a gap claimed from old papers is quoted')
    a = card(J, 'Aim comes as a surprise')
    ok(a and 'bad' in a['cls'] and 'Sleep and anxiety are linked' in a['t'], 'an introduction that does not end with the aim is flagged, with its last sentence')
    # seminal: mark Walker; still old overall
    J("[...document.querySelectorAll('#synBody .synw-sem')].forEach(d=>d.open=true)")
    pg.check("#synBody .synw-semr:has-text('Walker %d') input" % old2); pg.wait_for_timeout(300)
    ok(J("studyGet().write.C8.seminal.indexOf('Walker %d')>=0" % old2), 'a work marked as seminal is kept with the study')
    ok(J("document.activeElement.type==='checkbox'"), 'the focus stays on the box after the list is redrawn')
    # add recent sources and an aim sentence; mark Rao as seminal -> both pass
    J(SETSEC + "('Introduction','<p>Exam anxiety is common among students (Sharma, %d; Gupta, %d). Sleep shapes mood (Walker, %d).</p><p>The present study therefore examines whether shorter sleep goes with higher exam anxiety in first-year students in Jaipur.</p>')" % (old1, new1, old2))
    J(SETSEC + "('Review of literature','<p>Few studies have examined sleep and exam anxiety in Indian students (Rao, %d; Mehta, %d).</p>')" % (old2, new1))
    J("synwRender()"); pg.wait_for_timeout(200)
    c = card(J, 'Literature out of date'); a = card(J, 'Aim comes as a surprise')
    ok(c and 'ok' in c['cls'] and 'bad' not in c['cls'], 'with recent sources the literature check passes')
    ok(a and 'ok' in a['cls'] and 'bad' not in a['cls'], 'an introduction ending with the aim passes')
    # seminal makes the old-only gap sentence pass
    J(SETSEC + "('Review of literature','<p>No study has tested this in India (Rao, %d).</p><p>Recent work agrees (Mehta, %d).</p>')" % (old2, new1))
    J("synwRender()"); c = card(J, 'Literature out of date')
    ok(c and 'bad' in c['cls'], 'a gap sentence citing only an old paper is flagged even with recent work elsewhere')
    J("synwSeminal('Rao %d',true)" % old2); c = card(J, 'Literature out of date')
    ok(c and 'bad' not in c['cls'], 'once that paper is marked seminal the gap sentence is accepted')
    # numbered (Vancouver) citations take years from the reference list
    J(SETSEC + "('Introduction','<p>Exam anxiety is common [1, 2]. The present study examines sleep and anxiety.</p>')")
    J(SETSEC + "('Review of literature','<p>Little is known about this in India [3].</p>')")
    J(SETSEC + "('References','<ol><li>Sharma A. Anxiety. J Psy. %d;1:1.</li><li>Gupta B. Sleep. J Psy. %d;2:2.</li><li>Iyer C. Students. J Psy. %d;3:3.</li></ol>')" % (old1, old2, old3))
    J("synwRender()"); c = card(J, 'Literature out of date')
    ok(c and 'bad' in c['cls'] and 'None of the 3 works' in c['t'] and '[3]' in c['t'], 'numbered citations are dated from the reference list')
    # Hindi
    J("toggleLang()"); J("synwRender()"); pg.wait_for_timeout(200)
    ok('Literature पुराना है' in J("document.getElementById('synBody').innerText"), 'the check speaks Hindi')
    J("toggleLang()")
    errs = [e for e in errors if 'Failed to load resource' not in str(e)]
    ok(not errs, 'no page errors (%s)' % errs[:2])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails))
sys.exit(1 if fails else 0)
