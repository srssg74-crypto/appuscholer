"""Version 147: co-cited classics in My papers. Reference lists of included papers are counted; works cited by
several of them and not yet in the library are listed with "+ To read". OpenAlex is faked; only DOIs go out."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
LIB = [{'cid': 'c%d' % i, 'author': 'Author%d, A.' % i, 'year': '2020', 'title': 'Paper %d' % i, 'doi': '10.1000/p%d' % i, 'scr': {'st': 'included'}} for i in range(4)]
LIB.append({'cid': 'cH', 'author': 'Have, H.', 'year': '1990', 'title': 'Already held classic', 'doi': '10.1000/held', 'scr': {'st': 'included'}})
REFS = {0: ['W100', 'W200', 'W300'], 1: ['W100', 'W200'], 2: ['W100', 'W999'], 3: ['W100', 'W200', 'W777']}
def fake(route):
    u = route.request.url
    if 'referenced_works' in u:
        res = [{'id': 'https://openalex.org/S%d' % i, 'doi': 'https://doi.org/10.1000/p%d' % i, 'referenced_works': ['https://openalex.org/' + w for w in REFS[i]]} for i in range(4)]
        res.append({'id': 'https://openalex.org/SH', 'doi': 'https://doi.org/10.1000/held', 'referenced_works': ['https://openalex.org/W555']})
        body = {'results': res}
    else:
        body = {'results': [
            {'id': 'https://openalex.org/W100', 'display_name': 'The classic theory paper', 'publication_year': 1984, 'doi': 'https://doi.org/10.1000/classic', 'authorships': [{'author': {'display_name': 'Richard Lazarus'}}]},
            {'id': 'https://openalex.org/W200', 'display_name': 'Already held classic', 'publication_year': 1990, 'doi': 'https://doi.org/10.1000/held', 'authorships': []},
            {'id': 'https://openalex.org/W300', 'display_name': 'Second classic', 'publication_year': 1995, 'doi': 'https://doi.org/10.1000/second', 'authorships': [{'author': {'display_name': 'Sheldon Cohen'}}]}]}
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    sent = []
    pg.context.route('**/api.openalex.org/**', lambda r: (sent.append(r.request.url), fake(r)))
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(400)
    pg.evaluate("LS.set(pkey('appu_citations'),%r);editor.innerHTML='<h1>Intro</h1><p>Text.</p>';LS.set('appu_bb_out','1');LS.set('appu_ol_tab','papers')" % json.dumps(LIB))
    pg.evaluate("const d=document.getElementById('bbOutline');if(d.style.display==='none')bbOutlineToggle();else bbOutlineRender()"); pg.wait_for_timeout(400)
    ok(pg.evaluate("!!document.querySelector('.mp-cc')"), 'My papers has "Papers your papers all cite"')
    pg.evaluate("mpCoCited()"); pg.wait_for_timeout(1500)
    t = pg.inner_text('.mp-cc')
    ok('The classic theory paper' in t and '4/5' in t, 'a work cited by 4 of 5 papers is listed with its count')
    ok('Second classic' not in t, 'a work cited by only one paper is left out')
    ok('Already held classic' not in t, 'a work already in the library is left out')
    pg.evaluate("mpCcAdd(0)"); pg.wait_for_timeout(300)
    e = pg.evaluate("citGetLib().find(x=>x.title==='The classic theory paper')")
    ok(e and e['scr']['st'] == 'toread' and e['doi'] == '10.1000/classic', 'Add puts it in To read with its DOI')
    ok(all('Author' not in u for u in sent), 'only DOIs and OpenAlex IDs go out')
    pg.evaluate("LS.set(pkey('appu_citations'),JSON.stringify(citGetLib().slice(0,2)));MP_CC=null;mpCoCited()"); pg.wait_for_timeout(500)
    ok('at least three' in pg.inner_text('.mp-cc'), 'with fewer than three DOI papers it asks for more')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors')
    b.close()
sys.exit(1 if fails else 0)
