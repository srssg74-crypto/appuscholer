"""Version 146: find and test a topic. Reach-first sample sizes, "Has this been done?" counts and closest papers,
leftover questions from Indian theses grouped, topic cards with warnings, people and places links,
"Who works on this in India", and the My guide card. OpenAlex is faked so the test is stable; only search
words may go out."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)

def fake_oa(route):
    u = route.request.url
    if 'authorships.countries:IN' in u and 'per-page=50' in u:
        body = {'meta': {'count': 3}, 'results': [
            {'id': 'W1', 'authorships': [{'author': {'id': 'https://openalex.org/A1', 'display_name': 'Asha Verma', 'orcid': 'https://orcid.org/0000-0001'}, 'institutions': [{'display_name': 'AIIMS Delhi', 'country_code': 'IN'}]},
                                         {'author': {'id': 'https://openalex.org/A9', 'display_name': 'John Smith'}, 'institutions': [{'display_name': 'Oxford', 'country_code': 'GB'}]}]},
            {'id': 'W2', 'authorships': [{'author': {'id': 'https://openalex.org/A1', 'display_name': 'Asha Verma'}, 'institutions': [{'display_name': 'AIIMS Delhi', 'country_code': 'IN'}]}]}]}
    elif 'per-page=5' in u:
        body = {'meta': {'count': 2}, 'results': [{'id': 'https://openalex.org/W5', 'display_name': 'Exam stress and sleep in Indian medical students', 'publication_year': 2024, 'doi': 'https://doi.org/10.1/x', 'type': 'article'},
                                                  {'id': 'https://openalex.org/W6', 'display_name': 'A review of student sleep', 'publication_year': 2023, 'doi': '', 'type': 'review'}]}
    else:
        body = {'meta': {'count': 1234 if 'filter' not in u else 17}, 'results': []}
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs, {'width': 1366, 'height': 900})
    sent = []
    pg.context.route('**/api.openalex.org/**', lambda r: (sent.append(r.request.url), fake_oa(r)))
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('research')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("!!document.getElementById('tpBox')"), 'the topic panel sits under Narrow my topic')
    # reach first
    pg.evaluate("document.querySelectorAll('.tp-sec').forEach(d=>d.open=true)")
    pg.fill('#tpGroup', 'nursing students in my college'); pg.fill('#tpN', '150'); pg.fill('#tpMonths', '4')
    pg.evaluate("tpReachSave()"); pg.wait_for_timeout(200)
    tab = pg.inner_text('#tpReachOut')
    ok('135 usable' in tab, 'allows 10% drop-out: 150 becomes 135 usable')
    ok(pg.evaluate("tpNcorr(.3)") == 85 and pg.evaluate("tpNtwo(.5)") == 128 and pg.evaluate("tpNprev(.5,.05)") == 385, 'sample sizes worked from the formulas (85, 128, 385)')
    rows = pg.evaluate("[...document.querySelectorAll('#tpReachOut .tp-tab tr')].slice(1).map(r=>r.innerText.includes('fits'))")
    ok(rows == [True, True, False, True, True], 'with 135 usable: correlation (85), two groups (128), +-10 pct prevalence and interviews fit; +-5 pct (385) does not: ' + str(rows))
    ok('Hindi built in' in tab and 'bring a scale' in tab, 'constructs show which have a scale in the app')
    pg.evaluate("tpConCounts()"); pg.wait_for_timeout(1500)
    ok('17 Indian studies' in pg.inner_text('#tpReachOut'), 'counts Indian studies per construct')
    # has this been done
    pg.fill('#rsTopic', 'exam stress and sleep in medical students')
    pg.evaluate("tpDone()"); pg.wait_for_timeout(1200)
    d = pg.inner_text('#tpDoneOut')
    ok('1,234' in d and 'Exam stress and sleep in Indian medical students' in d and 'does not decide' in d, 'shows counts, closest papers, and leaves the decision to the student')
    # leftover questions grouping
    for t in ['Future studies may examine exam stress and sleep among rural nursing students.',
              'Further research should examine sleep and exam stress among nursing students in rural colleges.',
              'Qualitative interviews with parents could explain career choice.']:
        pg.fill('#tpLeftT', t); pg.fill('#tpLeftU', 'https://shodhganga.inflibnet.ac.in/handle/1'); pg.evaluate("tpLeftAdd()")
    pg.wait_for_timeout(200)
    ok('Suggested by 2 theses' in pg.inner_text('#tpLeftOut'), 'similar suggestions from two theses are grouped')
    pg.fill('#tpLeftT', 'A suggestion with a bad link that is long enough'); pg.fill('#tpLeftU', 'javascript:alert(1)'); pg.evaluate("tpLeftAdd()")
    ok(pg.evaluate("tpGet().left.length") == 3, 'a link that is not http(s) is refused')
    # topic cards
    pg.evaluate("tpCardSave(0,'q','Exam stress and sleep in nursing students');tpCardSave(0,'n','100');tpCardSave(0,'m','2');tpCardSave(0,'d','two');tpCardSave(0,'e','more')"); pg.wait_for_timeout(200)
    f = pg.inner_text('#tpFlag0')
    ok('Needs about 128' in f and 'Under three months' in f and 'No scale' in f and 'ethics review' in f, 'card warnings: too few people, too little time, no scale, ethics')
    pg.evaluate("tpCardSave(1,'q','Sleep and screen time');tpCardSave(1,'n','150');tpCardSave(1,'m','6');tpCardSave(1,'d','corr');tpCardSave(1,'s','PSQI, permission asked');tpCardSave(1,'e','min')"); pg.wait_for_timeout(200)
    ok('No warning' in pg.inner_text('#tpFlag1'), 'a feasible card shows no warning')
    # people and places
    pg.evaluate("tpIndiaPeople()"); pg.wait_for_timeout(1200)
    ip = pg.inner_text('#tpIndOut')
    ok('Asha Verma' in ip and 'AIIMS Delhi' in ip and '2 papers' in ip and 'John Smith' not in ip, 'lists Indian-affiliated authors only, with counts')
    pg.fill('#tpDept', 'javascript:alert(1)'); pg.evaluate("tpDeptSave()")
    ok(not pg.evaluate("tpGet().dept"), 'a department link must be a web address')
    pg.fill('#tpDept', 'https://example.edu/psychology/research'); pg.evaluate("tpDeptSave()"); pg.wait_for_timeout(100)
    ok('department' in pg.inner_text('#tpPeople').lower() and pg.evaluate("tpGet().dept") == 'https://example.edu/psychology/research', 'the department page is saved and linked')
    # guide
    pg.evaluate("document.querySelectorAll('.tp-sec').forEach(d=>d.open=true)")
    pg.fill('#tpGName', 'Dr Meena Joshi'); pg.fill('#tpGMail', 'meena@example.edu'); pg.evaluate("tpGuideSave()")
    pg.fill('#tpMText', 'Narrow to nursing students; use PSQI'); pg.evaluate("tpMeetAdd()"); pg.wait_for_timeout(100)
    pg.fill('#tpHName', 'Dr Meena Joshi'); pg.fill('#tpHWhat', 'guide'); pg.evaluate("tpHelpAdd()")
    pg.fill('#tpHName', 'Mr Ravi (librarian)'); pg.evaluate("tpHelpAdd()"); pg.wait_for_timeout(100)
    ok('Narrow to nursing students' in pg.inner_text('#tpGuide'), 'meetings are listed')
    pg.evaluate("tpHelpOk(0,true)")
    ok([h['ok'] for h in pg.evaluate("tpGet().help")] == [True, False], 'only ticked helpers are kept for thanks')
    # nothing personal went out
    joined = ' '.join(sent)
    ok('meena' not in joined.lower() and 'Joshi' not in joined and 'Ravi' not in joined, 'guide and helper details never go to OpenAlex')
    # Hindi
    pg.evaluate("setLang&&setLang('hi')") if pg.evaluate("typeof setLang==='function'") else None
    pg.wait_for_timeout(400)
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors %s' % [e for e in errs if e[0] == 'pageerror'][:2])
    b.close()

    errs = []
    b, pg = harness.new_page(p, errs, {'width': 390, 'height': 844})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("apGoTool('research')"); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('.tp-sec').forEach(d=>d.open=true);tpCardsRender()"); pg.wait_for_timeout(200)
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), 'no sideways scroll on a phone')
    ok(not [e for e in errs if e[0] == 'pageerror'], 'no page errors on phone')
    b.close()
sys.exit(1 if fails else 0)
