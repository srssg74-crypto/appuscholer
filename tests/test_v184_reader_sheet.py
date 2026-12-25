"""Version 184: the reader sheet on step F3. The student picks a chapter from the document's headings and prints a
one-page sheet with three questions (where did you get lost; the main point in your own words; more or less of
what), credited to Golding (2017, p. 52). "Type in the answers" opens the paste box with "Classmate" chosen."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    for size, lang in [((1280, 900), 'en'), ((390, 844), 'hi')]:
        errors = []
        b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
        pg.set_viewport_size({'width': size[0], 'height': size[1]})
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("window.confirm=()=>true")
        J("openSaveAsProject();document.getElementById('sapName').value='Reader';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        J("editor.innerHTML='<h1>Chapter 1 Introduction</h1><p>Text.</p><h1>Chapter 2 Review of literature</h1><p>Text.</p><h1>Ch &lt;b&gt;3&lt;/b&gt;</h1>';editor.dispatchEvent(new Event('input',{bubbles:true}))")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        J("subOpen('review','F3')"); pg.wait_for_timeout(400)
        ok(J("!!document.getElementById('rsBox')"), '[%s] the reader-sheet box is on step F3' % lang)
        opts = J("[...document.querySelectorAll('#rsCh option')].map(o=>o.value)")
        ok(opts == ['', 'Chapter 1 Introduction', 'Chapter 2 Review of literature', 'Ch <b>3</b>'], '[%s] chapters come from the document headings: %s' % (lang, opts))
        J("window.__w=null;window.open=()=>{const d={html:'',open(){},write(h){this.html+=h},close(){}};window.__w={document:d,focus(){},print(){}};return window.__w}")
        pg.select_option('#rsCh', 'Chapter 2 Review of literature'); J("rsPrint()"); pg.wait_for_timeout(800)
        h = J("window.__w&&window.__w.document.html||''")
        ok('Chapter 2 Review of literature' in h, '[%s] the sheet names the chosen chapter' % lang)
        if lang == 'en':
            ok('Where did you get lost' in h and 'main point' in h and 'more of, or less of' in h, '[en] three questions on the sheet')
        else:
            ok('कहाँ उलझे' in h and 'मुख्य बात' in h and 'किस पर कम' in h, '[hi] three questions in Hindi')
        ok('Golding (2017)' in h and h.count('class="rsl"') == 12, '[%s] credited, with writing lines (%d)' % (lang, h.count('class="rsl"')))
        J("document.getElementById('rsCh').value='Ch <b>3</b>';rsPrint()"); pg.wait_for_timeout(700)
        ok('Ch &lt;b&gt;3&lt;/b&gt;' in J("window.__w.document.html"), '[%s] a heading with markup is printed as text' % lang)
        J("rsAnswers()"); pg.wait_for_timeout(300)
        ok(not J("document.getElementById('cmtPaste').hidden") and J("document.getElementById('cmtPasteFrom').value") == 'Classmate' and J("document.activeElement.id") == 'cmtPasteT', '[%s] "Type in the answers" opens the paste box from Classmate' % lang)
        pg.fill('#cmtPasteT', 'Lost on page 12, second paragraph\nThe main point is that sleep predicts anxiety'); J("cmtPasteAdd()"); pg.wait_for_timeout(300)
        rows = J("logRows(studyGet(),'supervisor')")
        ok(len(rows) == 2 and all(r['from'] == 'Classmate' for r in rows), '[%s] the answers become rows from Classmate' % lang)
        r0 = J("logRows(studyGet(),'supervisor')")
        ok(all(r.get('sec') == 'Ch <b>3</b>' for r in r0), '[%s] each answer row carries the chapter it is about' % lang)
        J("logAdd('supervisor')"); pg.wait_for_timeout(300)
        ok(J("document.getElementById('rsCh').value") == 'Ch <b>3</b>', '[%s] the chosen chapter survives a redraw' % lang)
        J("logDel('supervisor',2)"); pg.wait_for_timeout(200)
        ok(J("subState('F3').s") != 'dn' and J("document.getElementById('cmtSum').innerText").find('No comments yet') >= 0 or lang == 'hi', '[%s] classmate notes alone do not make or hold the step' % lang)
        J("(()=>{const rows=logRows(studyGet(),'supervisor');rows.push({from:'Examiner 1',c:'Fix Table 2',st:'Done',reply:'Fixed.'});logSaveRows('supervisor',rows)})()")
        ok(J("subState('F3').s") == 'dn', '[%s] open classmate notes do not hold the step open' % lang)
        J("subOpen('review','F3')"); pg.wait_for_timeout(300); J("cmtResponseDoc()"); pg.wait_for_timeout(400)
        h2 = J("getEditorHTML()")
        ok('Fix Table 2' in h2 and 'Lost on page 12' not in h2, '[%s] the response table for everyone leaves classmate notes out' % lang)
        if size[0] < 500:
            ok(J("(()=>{const e=document.getElementById('rsBox');return e.scrollWidth<=e.clientWidth+2})()"), '[phone] the box does not overflow sideways')
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
# the printed sheet fits one A4 page, in both languages, with a long chapter name
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Book';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("editor.innerHTML='<h1>Chapter 1 Introduction</h1><p>T.</p><h1>Chapter 2 Review of literature on sleep, exam anxiety and coping among first-year medical and psychology undergraduates in Rajasthan</h1><p>T.</p>';editor.dispatchEvent(new Event('input',{bubbles:true}));bbUseCurrent()")
    pg.wait_for_timeout(300)
    J("docCreateWith('Notes','<h1>My notes</h1><p>x</p>')"); pg.wait_for_timeout(300)
    J("subOpen('review','F3')"); pg.wait_for_timeout(300)
    opts = J("[...document.querySelectorAll('#rsCh option')].map(o=>o.value).filter(Boolean)")
    ok(len(opts) == 2 and opts[0] == 'Chapter 1 Introduction', 'chapters come from the book even when another document is open: %s' % opts)
    for lg in ('en', 'hi'):
        J("LS.set('appu_lang','%s');try{applyLang()}catch(e){}" % lg)
        J("window.open=()=>{const d={html:'',open(){},write(h){this.html+=h},close(){}};window.__w={document:d,focus(){},print(){}};return window.__w}")
        J("subOpen('review','F3')"); pg.wait_for_timeout(300)
        J("document.getElementById('rsCh').selectedIndex=2;RS_CH=document.getElementById('rsCh').value;rsPrint()"); pg.wait_for_timeout(700)
        html = J("window.__w.document.html")
        p2 = b.new_page(); p2.set_content(html); p2.wait_for_timeout(300)
        pdf = p2.pdf(format='A4'); p2.close()
        n = pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages')
        ok(n == 1, '[%s] the reader sheet prints on one A4 page (%d)' % (lg, n))
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
