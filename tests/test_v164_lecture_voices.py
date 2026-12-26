"""Version 164: the two Tara lectures carry recorded voices, one file per slide and language.
Checks behaviour: the theatre fetches and plays the slide's file, moves to the next slide when it ends,
switches file with the language, and falls back to the device path when a file is missing."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, _ensure_server, BASE
from playwright.sync_api import sync_playwright
_ensure_server()
FAIL = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: FAIL.append(m)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ['pvalue_hi', 'pvalue_en', 'nullhyp_hi', 'nullhyp_en']:
    fs = sorted(os.listdir(os.path.join(HERE, 'assets', 'voice', d)))
    ok(fs == ['%02d.mp3' % i for i in range(68)], d + ': 68 slide files, 00 to 67')

# A fake Audio that 'plays' instantly, so the test does not depend on a sound card.
FAKE = r"""
window.__played=[];
window.Audio=function(src){const a={src,dataset:{},currentTime:0,duration:4,playbackRate:1,paused:true,
  play(){if(!a.src)return Promise.resolve();a.paused=false;window.__played.push(a.dataset.rec||src);setTimeout(()=>{a.currentTime=2;a.ontimeupdate&&a.ontimeupdate();a.currentTime=4;a.ontimeupdate&&a.ontimeupdate();a.onended&&a.onended()},300);return Promise.resolve()},
  pause(){a.paused=true}};return a};
"""
with sync_playwright() as p:
    errs = []
    b, pg = new_page(p, errs)
    pg.add_init_script(FAKE)
    pg.goto(BASE); pg.wait_for_timeout(2500)
    n = pg.evaluate("[AP_LECT['lib_reading-a-p-value'].length,AP_LECT['lib_why-start-with-the-null'].length,(AP_QUIZ['lib_reading-a-p-value']||[]).length,(AP_QUIZ['lib_why-start-with-the-null']||[]).length]")
    ok(n == [68, 68, 5, 5], 'both lectures have 68 slides and 5 quiz questions: %s' % n)
    pg.evaluate("localStorage.setItem('appu_voice','1');localStorage.setItem('appu_lectlang','en')")
    pg.evaluate("apLibOpen()"); pg.wait_for_timeout(500)
    pg.evaluate("apLibPick('lib_reading-a-p-value')"); pg.wait_for_timeout(500)
    pg.wait_for_timeout(1200)
    ok(pg.evaluate("AP.th.open&&!AP.les.play"), 'the classic stage behind the theatre does not play on its own')
    pg.evaluate("window.__played=[];apThGo(0,false);apThPlay()"); pg.wait_for_timeout(2500)
    played = pg.evaluate("window.__played")
    ok(len(played) >= 2 and played[0].endswith('assets/voice/pvalue_en/00.mp3') and played[1].endswith('pvalue_en/01.mp3'),
       'English: slide 1 file plays, then slide 2 follows by itself: %s' % played[:3])
    ok(pg.evaluate("AP.les.sc") >= 1, 'the theatre moved on to the next slide when the file ended')
    pg.evaluate("apThLang('hi')"); pg.wait_for_timeout(900)
    played = pg.evaluate("window.__played")
    ok(any('pvalue_hi/' in x for x in played), 'Hindi chosen: the Hindi file of the same slide plays')
    # pause stops the voice
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("!AP.th.play&&!AP.aud"), 'pause stops the recorded voice')
    # fallback: a missing file is skipped and the old voice path runs, no page error
    pg.route('**/assets/voice/nullhyp_en/00.mp3', lambda r: r.fulfill(status=404, body=''))
    pg.evaluate("apThClose&&apThClose()"); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem('appu_lectlang','en');apLibOpen()"); pg.wait_for_timeout(400)
    pg.evaluate("apLibPick('lib_why-start-with-the-null')"); pg.wait_for_timeout(400)
    pg.wait_for_timeout(1000)
    pg.evaluate("window.__played=[];apThGo(0,false);apThPlay()"); pg.wait_for_timeout(1500)
    st = pg.evaluate("[AP.th.recBad&&Object.keys(AP.th.recBad),AP.th.play]")
    ok(st[0] and any(k.endswith('|en|0') for k in st[0]), 'a missing file is marked and not tried again: %s' % st)
    ok(st[1] is True, 'the lecture keeps playing with the fallback voice')
    # a skip while a file is starting does not mark that file as broken
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("AP.th.recBad={};apThGo(3,false);apThPlay();setTimeout(()=>apThStep(1),20)"); pg.wait_for_timeout(1500)
    ok(pg.evaluate("!Object.keys(AP.th.recBad||{}).some(k=>k.endsWith('|en|3'))"), 'a quick skip does not mark the slide file as broken')
    # a stalled download gives up and falls back
    pg.route('**/assets/voice/nullhyp_en/10.mp3', lambda r: None)
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("AP.th.recBad={};apThGo(10,false);apThPlay()"); pg.wait_for_timeout(9500)
    ok(pg.evaluate("Object.keys(AP.th.recBad||{}).some(k=>k.endsWith('|en|10'))"), 'a file that never arrives is given up after 8 seconds')
    # lectures other than these two never ask for a file
    ok(pg.evaluate("(()=>{AP.les.lib='lib_effect-size-and-confidence-intervals';return /effect-size-and-confidence-intervals(-r2)?_en\\/00\\.mp3$/.test(thRecUrl(0)||'')})()"), 'since 171 the other library lectures have recorded files too')
    real = [e for e in errs if 'favicon' not in str(e) and '404' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    try: pg.unroute_all(behavior='ignoreErrors')
    except Exception: pass
    b.close()

# the सही rule and board length in the two lectures
src = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
for lid in ['reading-a-p-value', 'why-start-with-the-null']:
    line = [l for l in src.split('\n') if l.startswith('apLibAdd({"id":"%s"' % lid)][0]
    o = json.loads(line[len('apLibAdd('):-2])
    long_ = [x for s in o['slides'] for x in s['board'] + s['boardH'] if len(x) > 40]
    ok(not long_, lid + ': every board line 40 characters or less')
    t = json.dumps(o, ensure_ascii=False)
    bad = re.findall(r'hypothesis\s+(?:के\s+)?सच|सच\s+(?:होने|हो,|होती|है।)|H0 सच|H₀ सच', t)
    ok(not bad, lid + ': a hypothesis is सही, never सच: %s' % bad[:3])
    ok(not re.search(r'(hypothesis|H0|H₀|null) (is|were) true', t), lid + ': English says "right" for a hypothesis')

print('ALL PASS' if not FAIL else '%d FAIL' % len(FAIL))
sys.exit(1 if FAIL else 0)
