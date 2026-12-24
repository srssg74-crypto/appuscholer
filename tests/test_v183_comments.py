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
        ok(J("cmtSplit(%s).length" % json.dumps(NUM)) == 3 and J("cmtSplit(%s)[0].c" % json.dumps(NUM)) == 'The sample size is not justified. Please add a power analysis.', '[%s] numbered comments stay whole across lines' % lang)
        ok(J("cmtSplit(%s).length" % json.dumps(PARA)) == 3, '[%s] unnumbered: one per line or paragraph' % lang)
        SPL = J('''(()=>{const T=%s;return Object.fromEntries(Object.entries(T).map(([k,v])=>[k,cmtSplit(v).map(x=>(x.from?x.from+'|':'')+(x.no?x.no+'|':'')+x.c)]))})()''' % json.dumps({
          'lines': "Title is too long\nObjectives are not clearly stated\nReferences not in APA style",
          'letter': "Dear Dr Sharma,\nThe reviewers' comments are below.\n\nReviewer 1:\n1. The sample size is not justified.\n2. Table 3 repeats Table 2.\n\nReviewer 2:\n1. The discussion overstates the findings.\n\nSincerely,\nEditor",
          'majmin': "Major comments\n1. Report the response rate.\nMinor comments\n2. Typo on p. 4.",
          'wrap': "The finding contradicts Sharma et al.\n(2019) and needs discussion.\nDefine burnout in the introduction.",
          'nested': "1. Method needs work:\n   1. state the inclusion criteria\n   2. describe the scale\n2. Results are fine."}))
        ok(SPL['lines'] == ['Title is too long', 'Objectives are not clearly stated', 'References not in APA style'], '[%s] short lines without full stops stay separate: %s' % (lang, SPL['lines']))
        ok(SPL['letter'] == ['Reviewer 1|1|The sample size is not justified.', 'Reviewer 1|2|Table 3 repeats Table 2.', 'Reviewer 2|1|The discussion overstates the findings.'], '[%s] a reviewer letter: greeting and sign-off left out, "Reviewer 2:" sets who: %s' % (lang, SPL['letter']))
        ok(SPL['majmin'] == ['1|Report the response rate.', '2|Typo on p. 4.'], '[%s] "Major comments" headings are left out: %s' % (lang, SPL['majmin']))
        ok(SPL['wrap'] == ['The finding contradicts Sharma et al. (2019) and needs discussion.', 'Define burnout in the introduction.'], '[%s] a line broken after "et al." is joined: %s' % (lang, SPL['wrap']))
        ok(len(SPL['nested']) == 2, '[%s] a numbered list inside one comment stays in that comment: %s' % (lang, SPL['nested']))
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
        # F3 is done only when every comment is closed with a reply or a place
        J("(()=>{const rows=logRows(studyGet(),'supervisor').map(r=>Object.assign({},r,{st:'Done'}));logSaveRows('supervisor',rows)})()")
        ok(J("subState('F3').s") != 'dn', '[%s] closing comments without a reply or place does not finish the step' % lang)
        J("(()=>{const rows=logRows(studyGet(),'supervisor').map(r=>Object.assign({},r,{reply:r.reply||'Changed.'}));logSaveRows('supervisor',rows)})()")
        ok(J("subState('F3').s") == 'dn', '[%s] with a reply on each, the step is done' % lang)
        # a response table for the journal only
        J("(()=>{const rows=logRows(studyGet(),'supervisor');rows.push({from:'Reviewer 2',c:'Journal only comment',st:'Open',no:4});logSaveRows('supervisor',rows)})()")
        J("subOpen('review','F3')"); pg.wait_for_timeout(300); pg.select_option('#cmtFor', 'journal'); J("cmtResponseDoc()"); pg.wait_for_timeout(400)
        h = J("getEditorHTML()")
        ok('Journal only comment' in h and 'Examiner 1' not in h and '<td>4</td>' in h, '[%s] a response table for the journal leaves out the examiners and keeps the reviewer\'s number' % lang)
        if hi: J("LS.set('appu_lang','en');try{applyLang()}catch(e){}")
        # escaping: a pasted comment with markup stays text
        J("subOpen('review','F3')"); pg.wait_for_timeout(300); J("cmtPasteOpen()")
        pg.fill('#cmtPasteT', '<img src=x onerror="window.__x=1"> please fix'); J("cmtPasteAdd()"); pg.wait_for_timeout(200)
        J("cmtResponseDoc()"); pg.wait_for_timeout(400)
        ok(not J("window.__x") and '&lt;img' in J("getEditorHTML()"), '[%s] pasted markup stays text' % lang)
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
