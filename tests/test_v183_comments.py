"""Version 183: the comments tracker (step F3). Comments from a supervisor, examiners or reviewers are pasted in
one go (numbered comments stay whole across lines; otherwise one per paragraph or line), each row has who it is
from and "Must do" or "Suggestion", the summary counts open must-dos, and a response table is made as a new
document with a yellow [ ] for every missing reply or place. Old rows without the new fields still work."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
NUM = "1. The sample size is not justified.\nPlease add a power analysis.\n2. Table 3 repeats Table 2.\n3) The discussion overstates the findings."
PARA = "Clarify the aim in the abstract.\nDefine exam anxiety where it first appears.\n\nThe Hindi scale needs its translation steps described, including back translation by two people."
with sync_playwright() as p:
    for size, lang in [((1280, 900), 'en'), ((390, 844), 'hi')]:
        errors = []
        b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
        pg.set_viewport_size({'width': size[0], 'height': size[1]})
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("window.confirm=()=>true")
        J("openSaveAsProject();document.getElementById('sapName').value='Comments';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        hi = J("studyHi()")
        # an old row from before 183 still shows
        J("(()=>{const o=studyGet();o.logs=o.logs||{};o.logs.supervisor=[{date:'2026-12-01',sec:'Method',c:'Old comment',st:'Open'}];studySet(o)})()")
        J("subOpen('review','F3')"); pg.wait_for_timeout(400)
        ok('Old comment' in J("[...document.querySelectorAll('#subMain textarea')].map(t=>t.value).join('|')"), '[%s] an older comment row still shows' % lang)
        ok(J("cmtSplit(%s).length" % json.dumps(NUM)) == 3 and J("cmtSplit(%s)[0]" % json.dumps(NUM)) == 'The sample size is not justified. Please add a power analysis.', '[%s] numbered comments stay whole across lines' % lang)
        ok(J("cmtSplit(%s).length" % json.dumps(PARA)) == 3, '[%s] unnumbered: one per line or paragraph' % lang)
        J("cmtPasteOpen()"); pg.wait_for_timeout(100)
        pg.fill('#cmtPasteT', NUM); pg.select_option('#cmtPasteFrom', 'Examiner 1'); J("cmtPasteAdd()"); pg.wait_for_timeout(300)
        rows = J("logRows(studyGet(),'supervisor')")
        ok(len(rows) == 4 and rows[1]['from'] == 'Examiner 1' and rows[1]['st'] == 'Open' and rows[3]['c'] == 'The discussion overstates the findings.', '[%s] pasted comments become rows from Examiner 1' % lang)
        s = J("document.getElementById('cmtSum').innerText")
        ok(('4 comments still open' in s and '4 not yet marked' in s) or (hi and '4 टिप्पणियाँ अभी खुली' in s), '[%s] summary: %s' % (lang, s))
        J("logCell('supervisor',1,'kind','Must do');logCell('supervisor',2,'kind','Suggestion');logCell('supervisor',1,'reply','Added a power analysis.');logCell('supervisor',1,'where','Section 3.2, p. 41');logCell('supervisor',1,'st','Done');logCell('supervisor',3,'kind','Must do');logRefresh()"); pg.wait_for_timeout(300)
        s = J("document.getElementById('cmtSum').innerText")
        ok(('3 comments still open, 1 of them "Must do"' in s) or (hi and 'इनमें 1 "Must do"' in s), '[%s] open must-dos counted: %s' % (lang, s))
        J("logCell('supervisor',2,'st','Done');logRefresh()"); pg.wait_for_timeout(200)
        s = J("document.getElementById('cmtSum').innerText")
        ok('1 closed without a reply' in s or (hi and 'बिना जवाब' in s), '[%s] a comment closed with no reply or place is pointed out: %s' % (lang, s))
        n0 = J("docsStudy().length")
        J("cmtResponseDoc()"); pg.wait_for_timeout(500)
        ok(J("docsStudy().length") == n0 + 1, '[%s] the response table is a new document in the study' % lang)
        h = J("getEditorHTML()")
        ok('Examiner 1' in h and 'Added a power analysis.' in h and 'Section 3.2, p. 41' in h and h.count('draft-ph') == 6, '[%s] grouped by who it is from, with yellow [ ] for each missing reply and place (%d)' % (lang, h.count('draft-ph')))
        ok(not J("document.getElementById('subDlg').open"), '[%s] the step closes so the new document can be seen' % lang)
        J("LS.set('appu_lang','en')") if hi else None
        # escaping: a pasted comment with markup stays text
        J("subOpen('review','F3')"); pg.wait_for_timeout(300); J("cmtPasteOpen()")
        pg.fill('#cmtPasteT', '<img src=x onerror="window.__x=1"> please fix'); J("cmtPasteAdd()"); pg.wait_for_timeout(200)
        J("cmtResponseDoc()"); pg.wait_for_timeout(400)
        ok(not J("window.__x") and '&lt;img' in J("getEditorHTML()"), '[%s] pasted markup stays text' % lang)
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
