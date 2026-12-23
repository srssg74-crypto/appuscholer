"""Version 163: messy data files and damaged backups give a calm message and lose nothing."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright

URL = 'http://localhost:8765/index.html'

def parse(pg, text):
    return pg.evaluate("""v=>{window._statsData=null;const t=document.getElementById('statsPaste');t.value=v;statsParse();
      const d=window._statsData;return{cols:d?d.cols.map(c=>[c.name,c.type,c.n]):null,rows:d?d.rows:null,
      msg:document.getElementById('statsCols').innerText}}""", text)

with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors)
    pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("statsOpen()")

    r = parse(pg, 'group;score\nA;4,5\nB;3,2\nA;4,0')
    assert r['cols'] == [['group', 'categorical', 3], ['score', 'numeric', 3]], r
    assert r['rows'][0] == ['A', '4.5'] and 'decimal point' in r['msg'], r
    r = parse(pg, 'score,score\n1,2\n3,4')
    assert [c[0] for c in r['cols']] == ['score', 'score (2)'] and 'same heading' in r['msg'], r
    r = parse(pg, 'a,b\n"x\ny",2\nz,3')
    assert r['rows'] == [['x y', '2'], ['z', '3']], r
    r = parse(pg, 'name,height\nA,5\'6"\nB,5\'2"')
    assert len(r['rows']) == 2 and r['rows'][0][1] == '5\'6"', r
    r = parse(pg, 'समूह,अंक\nक,४\nख,५')
    assert r['cols'][1] == ['अंक', 'numeric', 2], r
    r = parse(pg, 'a,b,,\n1,2,,\n,,,\n3,4,,')
    assert [c[0] for c in r['cols']] == ['a', 'b'] and r['rows'] == [['1', '2'], ['3', '4']], r
    for text, word in [('a,b', 'heading row'), ('a,b\n,\n,', 'heading row'),
                       ('PK\x03\x04\x14\x00\x06\x00[Content_Types].xml', 'Excel'),
                       ('a,b\n????,1', 'CSV UTF-8')]:
        r = parse(pg, text)
        assert r['cols'] is None and word in r['msg'], (text, r)

    # Excel "Unicode text" (UTF-16) upload
    f = os.path.join(tempfile.mkdtemp(), 'u.txt')
    open(f, 'w', encoding='utf-16').write('समूह\tअंक\nक\t4\nख\t5\n')
    pg.set_input_files('#statsFile', f); pg.wait_for_timeout(800)
    names = pg.evaluate("window._statsData&&window._statsData.cols.map(c=>c.name)")
    assert names == ['समूह', 'अंक'], names

    # Damaged backups must not touch the documents already here
    keep = '[{"id":"k1","name":"Keep","body":"mine"}]'
    for body in ['not json{', '{"app":"appuscholar","data":{"appu_docs":null}}',
                 '{"app":"appuscholar","data":{"appu_docs":"{"}}', '{"app":"appuscholar","data":{"appu_docs":"5"}}']:
        pg.goto(URL); pg.wait_for_timeout(900)
        pg.evaluate("k=>{window.confirm=()=>true;localStorage.setItem('appu_docs',k)}", keep)
        pg.evaluate("""v=>{const dt=new DataTransfer();dt.items.add(new File([v],'x.json'));
          const i=document.createElement('input');i.type='file';i.files=dt.files;return backupRestoreFile(i)}""", body)
        pg.wait_for_timeout(500)
        left = pg.evaluate("localStorage.getItem('appu_docs')")
        assert 'mine' in left and 'Keep' in left, (body, left)

    bad = [str(e) for e in errors if 'ERR_' not in str(e)]
    assert not bad, bad
    b.close()
print('PASS v163 messy input')
