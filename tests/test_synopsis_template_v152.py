"""Version 152: Appuscholar's own synopsis template, which the student changes to fit the university:
rename, add, remove and reorder sections, set word limits and the page range. Kept per study.
Headings the changed format lists but the document lacks can be added in their place."""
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
  openSaveAsProject();document.getElementById('sapName').value='Template test';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}
  const o=studyGet();o.idea={topic:'Sleep duration and exam anxiety among first-year undergraduates in Jaipur'};
  o.design={type:'correlational',n:'100',pop:'First-year undergraduates',sampling:'convenience',hyp:'H1: Sleep duration is negatively related to exam anxiety.',
    vars:[{name:'Sleep duration',role:'predictor',scale:'own'},{name:'Exam anxiety',role:'outcome',scale:''}]};studySet(o)})()"""
BODY = "document.getElementById('synBody').innerText"

with sync_playwright() as p:
    errors = []; b, pg = new_page(p, errors, {'width': 1366, 'height': 820}); J = lambda js: pg.evaluate(js)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    J(SEED); J("synwOpen()"); pg.wait_for_timeout(400)
    f = J("synwFmt()")
    ok(f['pack']['id'] == 'appu-synopsis' and not f['core'] and not f['edited'], 'with no format chosen the app uses its own template')
    names = [x['name'] for x in f['secs']]
    ok(names[:3] == ['Title', 'Summary', 'Introduction'] and 'Research design' in names and names[-1] == 'References', 'the template has its sections in order')
    ok(J("synSecId('Research design')") == 'design' and J("synSecId('Research methodology and materials')") == 'method', 'research design is its own section; methodology is not taken for it')
    # change the sections
    pg.click('#synwEditBtn'); pg.wait_for_timeout(200)
    ok(J("document.querySelectorAll('#synBody .synw-edr').length") == len(names), 'the editor shows one row per section')
    ok(J("document.activeElement.closest('.synw-edr')!==null"), 'the first section name has the focus')
    # rename Summary, set a limit, remove Tentative chapters, move Hypotheses up, add a section
    pg.fill('#synBody .synw-edr:nth-child(2) input[type=text]', 'Abstract'); pg.press('#synBody .synw-edr:nth-child(2) input[type=text]', 'Tab')
    pg.fill('#synBody .synw-edr:nth-child(3) input[type=number]', '400'); pg.press('#synBody .synw-edr:nth-child(3) input[type=number]', 'Tab')
    i = names.index('Tentative chapters') + 1
    pg.click('#synBody .synw-edr:nth-child(%d) button[aria-label^="Remove"]' % i)
    h = names.index('Hypotheses') + 1
    pg.click('#synBody .synw-edr:nth-child(%d) button[aria-label*="up"]' % h)
    pg.click('#synwAddSec'); pg.wait_for_timeout(100)
    ok(J("document.activeElement.type==='text'&&document.activeElement.value===''"), 'a new section row opens with its name box focused')
    pg.keyboard.type('Pilot study'); pg.keyboard.press('Tab')
    pg.fill('#synwPgA', '15'); pg.fill('#synwPgB', '20'); pg.press('#synwPgB', 'Tab')
    pg.click('#synwEdSave'); pg.wait_for_timeout(300)
    f = J("synwFmt()"); names2 = [x['name'] for x in f['secs']]
    ok(f['edited'] and '(changed by you)' in f['name'], 'the saved format is marked as changed')
    ok(names2[1] == 'Abstract' and 'Tentative chapters' not in names2 and names2[-1] == 'Pilot study', 'rename, remove and add are kept (%s)' % ', '.join(names2))
    ok(names2.index('Hypotheses') < names2.index('Aim and objectives'), 'the moved section keeps its new place')
    intro = [x for x in f['secs'] if x['name'] == 'Introduction'][0]
    ok(intro['max'] == 400 and intro['own'], 'the word limit the student set is used as the limit')
    ok(J("JSON.stringify(synwFmt().pages)") == '[15,20]', 'the page range is kept')
    t = J(BODY)
    ok('Pilot study' in t and 'Length: 15–20 pages.' in t and '(changed by you)' in t, 'the Format tab lists the changed sections')
    ok(J("!!studyGet().synTpl&&studyGet().synTpl.from==='appu-synopsis'"), 'the changes are stored with the study')
    # the document follows the changed format
    pg.click("#synBody button:has-text('Make my synopsis document')"); pg.wait_for_timeout(900)
    tx = J("editor.innerText")
    ok('1. Abstract' in tx and 'Pilot study' in tx and 'Tentative chapters' not in tx, 'the synopsis is made in the changed format')
    # the format changes again after the document exists: add a section, then add the missing heading
    pg.click("#synBody button[role=tab]:has-text('Format')"); pg.click('#synwEditBtn'); pg.wait_for_timeout(150)
    pg.click('#synwAddSec'); pg.keyboard.type('Budget'); pg.keyboard.press('Tab'); pg.click('#synwEdSave'); pg.wait_for_timeout(200)
    J("synwTab('sections')"); pg.wait_for_timeout(200)
    row = J("[...document.querySelectorAll('#synBody .synw-sec')].find(x=>/Budget/.test(x.innerText)).innerText")
    ok('missing' in row, 'a section added after the document was made shows as missing')
    pg.click('#synwAddMiss'); pg.wait_for_timeout(400)
    hs = J("[...editor.querySelectorAll('h2')].map(h=>h.textContent)")
    ok(any(x.endswith('Budget') for x in hs) and hs.index([x for x in hs if x.endswith('Budget')][0]) > hs.index([x for x in hs if x.endswith('Pilot study')][0]), 'the missing heading is added in its place')
    nums = [x.split('.')[0] for x in hs if x[0].isdigit()]
    ok(nums == [str(k) for k in range(1, len(nums) + 1)], 'the headings are numbered again in order')
    ok(J("!!editor.querySelector('.draft-ph')") and J("!document.getElementById('synwAddMiss')"), 'the added section has a yellow gap and nothing is missing now')
    # back to the format's own sections
    J("synwTab('format')"); pg.click('#synwEditBtn'); pg.wait_for_timeout(150)
    pg.click('#synwEdReset'); pg.wait_for_timeout(200)
    ok(not J("synwFmt().edited") and not J("!!studyGet().synTpl"), "going back to the format's own sections removes the changes")
    # changes belong to one format: another format is not affected
    J("synwPackChoose('jvwu-phd-synopsis')"); pg.click('#synwEditBtn'); pg.click('#synBody .synw-edr:nth-child(2) button[aria-label^="Remove"]'); pg.click('#synwEdSave'); pg.wait_for_timeout(200)
    ok(J("synwFmt().edited") and J("JSON.stringify(synwFmt().pages)") == '[10,25]', 'a university format can be changed too and keeps its page range')
    J("synwPackChoose('')"); pg.wait_for_timeout(200)
    ok(not J("synwFmt().edited"), 'the template is not affected by changes to another format')
    J("synwPackChoose('jvwu-phd-synopsis')"); pg.wait_for_timeout(200)
    ok(J("synwFmt().edited"), 'going back to that format brings its changes back')
    # safety: names cannot carry markup
    J("synwEdit();synwDraftSet(0,'name','<img src=x onerror=alert(1)>Title|9');synwEditSave()"); pg.wait_for_timeout(200)
    ok(not J("!!document.querySelector('#synBody img')") and '<' not in J("synwFmt().secs[0].name"), 'section names are cleaned of markup')
    # Hindi
    J("toggleLang()"); J("synwPackChoose('')"); pg.click('#synwEditBtn'); pg.wait_for_timeout(150)
    t = J(BODY)
    ok('Section जोड़ें' in t and 'मेरे sections सहेजें' in t, 'the editor speaks Hindi')
    J("toggleLang()")
    # phone
    pg.set_viewport_size({'width': 390, 'height': 800}); pg.wait_for_timeout(400)
    J("synwEditCancel();synwOpen('format')"); pg.click('#synwEditBtn'); pg.wait_for_timeout(200)
    w = J("Math.max(...[...document.querySelectorAll('#synBody .synw-edr')].map(r=>r.scrollWidth-r.clientWidth))")
    ok(w <= 2, 'on a phone the section rows fit the screen (overflow %d px)' % w)
    errs = [e for e in errors if 'Failed to load resource' not in str(e)]
    ok(not errs, 'no page errors (%s)' % errs[:2])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails))
sys.exit(1 if fails else 0)
