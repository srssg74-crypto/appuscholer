"""Version 175: a lecture slide with a question for the class stops the lecture once it has been spoken,
shows the question with its choices (or a number box), gives the right or wrong line, and Continue or Play
moves on to the next slide. Works in Hindi and English; moving away hides the question."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, _ensure_server, BASE
from playwright.sync_api import sync_playwright
_ensure_server()
FAIL = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: FAIL.append(m)
FAKE = r"""
window.__played=[];
window.Audio=function(src){const a={src,dataset:{},currentTime:0,duration:4,playbackRate:1,paused:true,readyState:1,
  play(){if(!a.src)return Promise.resolve();a.paused=false;window.__played.push(a.dataset.rec||src);setTimeout(()=>{a.currentTime=2;a.ontimeupdate&&a.ontimeupdate();a.currentTime=4;a.ontimeupdate&&a.ontimeupdate();a.onended&&a.onended()},200);return Promise.resolve()},
  pause(){a.paused=true}};return a};
"""
with sync_playwright() as p:
    errs = []
    b, pg = new_page(p, errs)
    pg.add_init_script(FAKE)
    pg.goto(BASE); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.setItem('appu_voice','1');localStorage.setItem('appu_lectlang','en')")
    pg.evaluate("apLibOpen()"); pg.wait_for_timeout(400)
    pg.evaluate("apLibPick('lib_why-start-with-the-null')"); pg.wait_for_timeout(1500)
    # slide 31 (index 30): choices
    pg.evaluate("apThGo(29,false);apThPlay()"); pg.wait_for_timeout(2500)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz'),(document.querySelector('#thPz .q')||{}).textContent]")
    ok(st[0] == 30 and st[1] is False and st[2] and 'null hypothesis' in (st[3] or ''), 'the lecture stops after the question slide and shows the question: %s' % st)
    ok(pg.evaluate("document.querySelectorAll('#thPz .o button').length") == 2, 'two choices are shown')
    pg.click('#thPz .o button[data-i="0"]')
    fb = pg.evaluate("[document.getElementById('thPzF').className,document.getElementById('thPzF').textContent]")
    ok('no' in fb[0] and 'alternative' in fb[1], 'a wrong choice gets the wrong line: %s' % fb)
    pg.click('#thPz .o button[data-i="1"]')
    fb = pg.evaluate("[document.getElementById('thPzF').className,document.getElementById('thPzF').textContent]")
    ok('ok' in fb[0] and fb[1].startswith('Right'), 'the right choice gets the right line: %s' % fb)
    shot = os.path.join(os.path.dirname(__file__), 'out'); os.makedirs(shot, exist_ok=True)
    pg.screenshot(path=os.path.join(shot, 'v175_question_en.png'))
    pg.click('#thPz .go'); pg.wait_for_timeout(300)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz')]")
    ok(st[0] == 31 and st[1] is True and not st[2], 'Continue hides the question and plays the next slide: %s' % st)
    # slide 42 (index 41): a number, in Hindi; Play also continues
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("apThLang('hi');apThGo(41,false);apThPlay()"); pg.wait_for_timeout(2500)
    st = pg.evaluate("[AP.les.sc,!!document.getElementById('thPzN'),(document.querySelector('#thPz .q')||{}).textContent]")
    ok(st[0] == 41 and st[1] and 'कप' in (st[2] or ''), 'the number question appears in Hindi: %s' % st)
    pg.fill('#thPzN', '16'); pg.press('#thPzN', 'Enter')
    ok('no' in pg.evaluate("document.getElementById('thPzF').className"), 'a wrong number gets the wrong line')
    pg.fill('#thPzN', '70'); pg.press('#thPzN', 'Enter')
    fb = pg.evaluate("document.getElementById('thPzF').textContent")
    ok(fb.startswith('सही'), 'the right number gets the Hindi right line: %s' % fb)
    pg.screenshot(path=os.path.join(shot, 'v175_question_hi.png'))
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(300)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz')]")
    ok(st[0] == 42 and st[1] is True and not st[2], 'Play also continues to the next slide: %s' % st)
    # the question is asked once per opening; moving away hides it
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("apThGo(41,false);apThPlay()"); pg.wait_for_timeout(2500)
    ok(pg.evaluate("AP.les.sc") >= 42, 'after it is answered, playing that slide again does not stop for the question')
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("AP.th.pzDone={};apThGo(29,false);apThPlay()"); pg.wait_for_timeout(2500)
    pg.evaluate("apThStep(1)"); pg.wait_for_timeout(200)
    ok(not pg.evaluate("!!document.getElementById('thPz')"), 'moving to another slide hides the question')
    # lectures without questions play straight through
    ok(pg.evaluate("apLesScenes().filter(x=>x.pz).length") == 2, 'only the two question slides carry a question')
    real = [e for e in errs if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not FAIL else '%d FAIL' % len(FAIL)); sys.exit(1 if FAIL else 0)
