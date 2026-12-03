"""Version 148: evidence attached to headings. A piece of evidence keeps the paper, the exact words, the page and
the student's own point, and belongs to a section of the document. The words are checked against the paper open
in the Reader. The outline counts evidence per heading; My papers shows the evidence of the section the cursor is
in and puts it into the text as the student's point with a citation, or as a quote with its page."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

LIB = [
  {'cid': 'cA', 'author': 'Sharma, R.; Gupta, P.', 'year': '2021', 'title': 'Sleep and exam stress in Indian students', 'doi': '10.1000/aaa', 'type': 'Journal article', 'mp_read': '2026-12-01', 'scr': {'st': 'included'}},
  {'cid': 'cB', 'author': 'Rao, K.', 'year': '2019', 'title': 'Coping in medical students', 'doi': '10.1000/bbb', 'type': 'Journal article', 'scr': {'st': 'included'}},
]
DOC = ('<h1>Introduction</h1><p>Opening text.</p><h2>Background</h2><p>Background text here.</p>'
       '<h1>Review</h1><p>Review text.</p>')
PAGE2 = 'Students who slept less than six hours on the night before the examination reported much higher exam stress than the others.'
CARET = ("const p=[...editor.querySelectorAll('p')].find(x=>x.textContent.indexOf('%s')>=0);const r=document.createRange();"
         "r.selectNodeContents(p);r.collapse(false);getSelection().removeAllRanges();getSelection().addRange(r);savedRange=r.cloneRange()")

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
    pg.evaluate("LS.set(pkey('appu_citations'),%r);LS.set(pkey('appu_evid'),'[]');editor.innerHTML=%r;LS.set('appu_bb_out','1');LS.set('appu_ol_tab','papers')" % (json.dumps(LIB), DOC))
    pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(400)
    ok('Put the cursor' in pg.inner_text('#evdHere'), 'with no cursor in a section, the box says where to put it')
    pg.evaluate(CARET % 'Background text'); pg.wait_for_timeout(500)
    ok(pg.evaluate("EVD_HERE") == 'h:background', 'the cursor in a paragraph gives its section: %s' % pg.evaluate("EVD_HERE"))
    ok('Background' in pg.inner_text('#evdHere') and 'No evidence attached here yet' in pg.inner_text('#evdHere'), 'the box names the section and says it is empty')
    # add evidence without a paper open in the Reader
    pg.evaluate("mpToggle('cA')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.getElementById('evdS').value") == 'h:background', 'a new piece of evidence goes to the cursor\'s section by default')
    pg.evaluate("document.querySelector('.evd-add').open=true")
    pg.fill('#evdW', PAGE2); pg.fill('#evdP', '2'); pg.fill('#evdN', 'Short sleep goes with more exam stress in Indian students')
    pg.evaluate("document.querySelector('.evd-add button').click()"); pg.wait_for_timeout(300)
    a = pg.evaluate("evdAll()")
    ok(len(a) == 1 and a[0]['cid'] == 'cA' and a[0]['sec'] == 'h:background' and a[0]['page'] == '2' and a[0]['chk'] is None, 'evidence saved with paper, section, page and "not checked": %s' % a)
    ok('Not checked' in pg.inner_text('#mpList .mp-row[data-cid=cA]'), 'the paper shows the evidence as not checked')
    # with the paper open in the Reader, the words are checked
    pg.evaluate("AP.doc=apBuild('sharma2021.pdf',['Introduction text on page one about students and sleep habits in college.',%r],'pdf')" % PAGE2)
    pg.evaluate("mpToggle('cA')"); pg.evaluate("mpToggle('cA')"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('.evd-add').open=true")
    pg.fill('#evdW', 'slept less than six hours on the night before the examination'); pg.fill('#evdP', '2'); pg.fill('#evdN', '')
    pg.evaluate("document.querySelector('.evd-add button').click()"); pg.wait_for_timeout(300)
    a = pg.evaluate("evdAll()")
    ok(a[-1]['chk'] and a[-1]['chk']['ok'] and 'page 2' in a[-1]['chk']['label'], 'words found in the Reader\'s paper are marked with their page: %s' % a[-1]['chk'])
    pg.evaluate("document.querySelector('.evd-add').open=true")
    pg.fill('#evdW', 'sleep had no link at all with exam stress in any group studied'); pg.fill('#evdP', '3')
    pg.evaluate("document.querySelector('.evd-add button').click()"); pg.wait_for_timeout(300)
    a = pg.evaluate("evdAll()")
    ok(a[-1]['chk'] and not a[-1]['chk']['ok'], 'words not in the paper are marked as not found')
    ok('not found in the paper' in pg.inner_text('#mpList .mp-row[data-cid=cA]'), 'the not-found warning is shown')
    ok(pg.evaluate("document.querySelectorAll('#mpList .mp-row[data-cid=cA] .evd-it').length") == 3, 'the paper lists its three pieces of evidence')
    # move one to another section, delete one
    third = a[-1]['id']
    pg.evaluate("evdSetSec(%r,'h:review')" % third); pg.wait_for_timeout(200)
    ok(pg.evaluate("evdAll().find(x=>x.id===%r).sec" % third) == 'h:review', 'a piece of evidence can be moved to another section')
    # outline counts
    pg.evaluate("mpSetTab('outline')"); pg.wait_for_timeout(300)
    bg = pg.evaluate("[...document.querySelectorAll('#bbOutline a.bb-row')].map(a=>a.textContent)")
    ok(any('Background' in t and '📎 2' in t for t in bg) and any('Review' in t and '📎 1' in t for t in bg), 'the outline counts evidence per heading: %s' % bg)
    # rename the heading in the outline: the evidence follows it
    idx = pg.evaluate("olHs().findIndex(h=>h.textContent==='Background')")
    pg.evaluate("olRename(%d)" % idx); pg.wait_for_timeout(200)
    pg.fill('input.ol-ren', 'Context'); pg.press('input.ol-ren', 'Enter'); pg.wait_for_timeout(300)
    ok(pg.evaluate("evdAll().filter(x=>x.sec==='h:context').length") == 2, 'renaming a heading keeps its evidence with it')
    # use in the text
    pg.evaluate("mpSetTab('papers')"); pg.wait_for_timeout(300)
    pg.evaluate(CARET % 'Background text'); pg.wait_for_timeout(500)
    ok('Context' in pg.inner_text('#evdHere') and pg.evaluate("document.querySelectorAll('#evdHere .evd-it').length") == 2, 'the box shows the two pieces of evidence for the section the cursor is in')
    first = pg.evaluate("evdAll()[0].id")
    pg.evaluate("evdUse(%r,'n')" % first); pg.wait_for_timeout(300)
    para = pg.evaluate("[...editor.querySelectorAll('p')].find(x=>x.textContent.indexOf('Background text')>=0).innerHTML")
    ok('Short sleep goes with more exam stress' in para and 'data-cid="cA"' in para, 'my point goes in with its citation')
    pg.evaluate(CARET % 'Background text'); pg.wait_for_timeout(200)
    pg.evaluate("evdUse(%r,'q')" % first); pg.wait_for_timeout(300)
    para = pg.evaluate("[...editor.querySelectorAll('p')].find(x=>x.textContent.indexOf('Background text')>=0).textContent")
    ok('“' + PAGE2 + '”' in para, 'a quote goes in inside quotation marks')
    cits = pg.evaluate("[...editor.querySelectorAll('span.cit[data-cid=cA]')].map(s=>s.outerHTML)")
    ok(len(cits) == 2, 'each use adds a citation: %d' % len(cits))
    # a quote without a page is refused; an unread paper is refused
    pg.evaluate("const a=evdAll();a.push({id:'eX',cid:'cA',words:'some words without a page number given',page:'',note:'',sec:'h:context'});a.push({id:'eY',cid:'cB',words:'',page:'',note:'Coping differs by year',sec:'h:context'});evdSave(a)")
    n0 = pg.evaluate("editor.querySelectorAll('span.cit').length")
    pg.evaluate(CARET % 'Review text'); pg.evaluate("evdUse('eX','q');evdUse('eY','n')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("editor.querySelectorAll('span.cit').length") == n0, 'a quote without a page, and a paper not marked read, are not put in')
    # export
    with pg.expect_download() as dl:
        pg.evaluate("evdExport()")
    csv = open(dl.value.path(), encoding='utf-8-sig').read()
    ok('Section' in csv and 'Context' in csv and 'Review' in csv and 'not found' in csv and 'Short sleep' in csv, 'the export lists evidence by section with checks and points')
    ok('evd' not in pg.evaluate("getEditorHTML()"), 'nothing of the evidence store enters the saved text')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors %s' % [e for e in errs if e[0] == 'pageerror'][:2])
    b.close()

    # phone
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 390, 'height': 844})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
    pg.evaluate("LS.set(pkey('appu_citations'),%r);LS.set(pkey('appu_evid'),JSON.stringify([{id:'e1',cid:'cA',words:'x y z words here for test',page:'2',note:'My point',sec:'h:background'}]));editor.innerHTML=%r;LS.set('appu_ol_tab','papers');calmPhGo('write')" % (json.dumps(LIB), DOC)); pg.wait_for_timeout(400)
    pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(300)
    pg.evaluate(CARET % 'Background text'); pg.wait_for_timeout(500)
    pg.evaluate("bbOutlineRender()"); pg.wait_for_timeout(300)
    hs = pg.evaluate("[...document.querySelectorAll('#evdHere .evd-row .btn')].map(b=>b.getBoundingClientRect().height)")
    ok(hs and min(hs) >= 44, 'evidence buttons are large enough to tap on a phone: %s' % hs)
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), 'no sideways scroll on a phone')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors on phone')
    b.close()
sys.exit(1 if fails else 0)
