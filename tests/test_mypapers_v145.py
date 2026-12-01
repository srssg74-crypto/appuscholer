"""Version 145: My papers beside the outline. Lists included papers with chapter dots, asks the student to
mark a paper read before Cite works, counts the student's own agreement marks, warns about uncited, unread and
retracted papers, exports the evidence table, and keeps everything out of the saved text."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

LIB = [
  {'cid': 'cA', 'author': 'Sharma, R.; Gupta, P.', 'year': '2021', 'title': 'Sleep and exam stress in Indian students', 'source': 'Indian J Psychol', 'doi': '10.1000/aaa', 'type': 'Journal article', 'scr': {'st': 'included'}},
  {'cid': 'cB', 'author': 'Rao, K.', 'year': '2019', 'title': 'Coping in medical students', 'doi': '10.1000/bbb', 'type': 'Journal article', 'scr': {'st': 'included'}},
  {'cid': 'cC', 'author': 'Iyer, M.', 'year': '2023', 'title': 'A paper still to read', 'type': 'Journal article', 'scr': {'st': 'toread'}},
  {'cid': 'cD', 'author': 'Khan, S.', 'year': '2018', 'title': 'Excluded paper', 'type': 'Journal article', 'scr': {'st': 'excluded'}},
  {'cid': 'cE', 'author': 'Old, A.', 'year': '2015', 'title': 'Retracted study', 'doi': '10.1000/ret', 'type': 'Journal article', 'mp_read': '2026-11-01', 'scr': {'st': 'included'}},
]
DOC = ('<h1>Introduction</h1><p>Stress is common <span class="cit" contenteditable="false" data-cid="cA">…</span>.</p>'
       '<h1>Review</h1><p>Coping varies <span class="cit" contenteditable="false" data-cid="cA,cE">…</span>.</p><p>More text here.</p>')

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
    pg.evaluate("LS.set(pkey('appu_citations'),%r);retrCacheSet('10.1000/ret',true);editor.innerHTML=%r;LS.set('appu_bb_out','1');LS.set('appu_ol_tab','papers')" % (json.dumps(LIB), DOC))
    pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(500)
    ok(pg.evaluate("!!document.querySelector('#bbOutline .mp-tabs')"), 'the panel has Outline and My papers tabs')
    names = pg.evaluate("[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)")
    ok(sorted(names) == ['cA', 'cB', 'cE'], 'included papers listed; to-read and excluded left out: %s' % names)
    ok(pg.evaluate("document.querySelectorAll('#mpList .mp-row[data-cid=cA] .mp-dot').length") == 2, 'a paper cited in two chapters shows two chapter dots')
    ok('not cited yet' in pg.inner_text('#mpList .mp-row[data-cid=cB]'), 'an uncited paper says not cited yet')
    ok(pg.evaluate("!!document.querySelector('#mpList .mp-row[data-cid=cE] .mp-ret')"), 'a retracted paper carries a red mark')
    w = pg.inner_text('.mp-warn')
    ok('retracted' in w and 'not marked' in w and 'not cited anywhere' in w, 'warnings: retracted, cited but unread, included but uncited')
    # To read switch
    pg.evaluate("mpToRead(true)"); pg.wait_for_timeout(200)
    ok(pg.evaluate("[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)") == ['cC'], 'To read shows the to-read paper')
    pg.evaluate("mpToRead(false)"); pg.wait_for_timeout(200)
    # Cite blocked until read
    pg.evaluate("const p=editor.querySelectorAll('p')[2];const r=document.createRange();r.selectNodeContents(p);r.collapse(false);getSelection().removeAllRanges();getSelection().addRange(r);savedRange=r.cloneRange()")
    before = pg.evaluate("editor.querySelectorAll('span.cit').length")
    pg.evaluate("mpCite('cB')"); pg.wait_for_timeout(200)
    ok(pg.evaluate("editor.querySelectorAll('span.cit').length") == before, 'Cite does nothing for a paper not marked read')
    pg.evaluate("mpMarkRead('cB',true)"); pg.wait_for_timeout(200)
    ok(pg.evaluate("!!citGetLib().find(x=>x.cid==='cB').mp_read"), 'I have read it is saved on the paper')
    pg.evaluate("const p=editor.querySelectorAll('p')[2];const r=document.createRange();r.selectNodeContents(p);r.collapse(false);getSelection().removeAllRanges();getSelection().addRange(r);savedRange=r.cloneRange()")
    pg.evaluate("mpCite('cB')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("editor.querySelectorAll('span.cit[data-cid=cB]').length") == 1, 'after marking it read, Cite puts the citation at the cursor')
    # agreement tally
    pg.evaluate("mpAgree('cA','s');mpAgree('cB','m');mpAgree('cE','m')"); pg.wait_for_timeout(200)
    t = pg.inner_text('.mp-tally')
    ok('Supports 1' in t and 'Mixed 2' in t and 'own marks' in t, 'the tally counts the student\'s own marks and says so')
    ok('contradictory' in t, 'many mixed marks point to a contradictory-findings gap')
    # note
    pg.evaluate("mpToggle('cA')"); pg.wait_for_timeout(200)
    pg.fill('#mpList .mp-row[data-cid=cA] textarea', 'Good sample, single college'); pg.wait_for_timeout(700)
    ok(pg.evaluate("citGetLib().find(x=>x.cid==='cA').mp_note") == 'Good sample, single college', 'the note is saved on the paper')
    # search filter
    pg.evaluate("mpSearch('coping')"); pg.wait_for_timeout(100)
    ok(pg.evaluate("[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)") == ['cB'], 'search filters the list')
    pg.evaluate("mpSearch('')")
    # chapter sort
    pg.evaluate("mpSort('chapter')"); pg.wait_for_timeout(200)
    ok(pg.evaluate("[...document.querySelectorAll('#mpList .mp-row')].map(r=>r.dataset.cid)")[0] == 'cA', 'sort by chapter puts the first chapter\'s paper first')
    # export
    with pg.expect_download() as dl:
        pg.evaluate("mpExport()")
    path = dl.value.path(); csv = open(path, encoding='utf-8-sig').read()
    ok('My mark' in csv and 'Supports' in csv and 'Good sample, single college' in csv and 'Introduction; Review' in csv, 'the evidence table carries marks, notes and chapters')
    # saved text stays clean
    ok('mp_' not in pg.evaluate("getEditorHTML()"), 'nothing from My papers enters the saved text')
    # outline tab still works
    pg.evaluate("mpSetTab('outline')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.querySelectorAll('#bbOutline .bb-rw').length") >= 2 and pg.evaluate("!!document.querySelector('#bbOutline .mp-tabs')"), 'Outline tab shows the outline rows with the tabs above')
    # watch search saves and only the words go out
    pg.evaluate("mpSetTab('papers')"); pg.wait_for_timeout(300)
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url) if 'openalex' in r.url else None)
    pg.evaluate("document.querySelector('.mp-wsearch').open=true"); pg.fill('#mpWatchQ', 'exam stress sleep'); pg.evaluate("mpWatchSave()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("JSON.parse(LS.get(pkey('appu_mp_watch'))).q") == 'exam stress sleep', 'the watched search is saved for this project')
    pg.evaluate("mpWatchCheck(true)"); pg.wait_for_timeout(1500)
    ok(all('Sharma' not in u and 'Good sample' not in u for u in reqs), 'only the search words go to OpenAlex')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors %s' % [e for e in errs if e[0] == 'pageerror'][:2])
    b.close()

    # phone
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 390, 'height': 844})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
    pg.evaluate("LS.set(pkey('appu_citations'),%r);editor.innerHTML=%r;LS.set('appu_ol_tab','papers');calmPhGo('write')" % (json.dumps(LIB), DOC)); pg.wait_for_timeout(400)
    pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(500)
    hgt = pg.evaluate("document.querySelector('#bbOutline .mp-tabs button').getBoundingClientRect().height")
    ok(hgt >= 44, 'tabs are large enough to tap on a phone (%s px)' % hgt)
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), 'no sideways scroll on a phone')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors on phone')
    b.close()
sys.exit(1 if fails else 0)
