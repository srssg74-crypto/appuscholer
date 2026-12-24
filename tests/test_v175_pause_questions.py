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
    Q = pg.evaluate("apLesScenes().map((x,i)=>x.pz?i:-1).filter(i=>i>=0)")
    ok(len(Q) == 2, 'the lecture has two question slides: %s' % Q)
    q1, q2 = Q
    # first question: choices
    pg.evaluate("apThGo(%d,false);apThPlay()" % (q1 - 1)); pg.wait_for_timeout(2500)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz'),(document.querySelector('#thPz .q')||{}).textContent]")
    ok(st[0] == q1 and st[1] is False and st[2] and 'null hypothesis' in (st[3] or ''), 'the lecture stops after the question slide and shows the question: %s' % st)
    ok(pg.evaluate("document.querySelectorAll('#thPz .o button').length") == 2, 'two choices are shown')
    pg.keyboard.press(' '); pg.wait_for_timeout(300)
    st = pg.evaluate("[AP.les.sc,!!document.getElementById('thPz'),document.activeElement&&document.activeElement.dataset.i,(document.querySelector('#thPz .o button[data-i=\"0\"]')||{}).getAttribute&&document.querySelector('#thPz .o button[data-i=\"0\"]').getAttribute('aria-pressed')]")
    ok(st[0] == q1 and st[1] and st[3] == 'true', 'Space on a focused choice picks it; it does not skip the question: %s' % st)
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(200)
    ok(pg.evaluate("AP.les.sc") == q1, 'an arrow key pressed on the card does not move the slide')
    pg.click('#thPz .o button[data-i="0"]')
    fb = pg.evaluate("[document.getElementById('thPzF').className,document.getElementById('thPzF').textContent]")
    ok('no' in fb[0] and 'alternative' in fb[1], 'a wrong choice gets the wrong line: %s' % fb)
    pg.click('#thPz .o button[data-i="1"]')
    fb = pg.evaluate("[document.getElementById('thPzF').className,document.getElementById('thPzF').textContent]")
    ok('ok' in fb[0] and fb[1].startswith('Right'), 'the right choice gets the right line: %s' % fb)
    # a language switch keeps the answer
    pg.evaluate("apThLang('hi')"); pg.wait_for_timeout(300)
    st = pg.evaluate("[document.getElementById('thPzF').textContent,(document.querySelector('#thPz .o button.on')||{}).dataset]")
    ok(st[0].startswith('सही') and st[1] and st[1].get('i') == '1', 'switching to Hindi keeps the answer and shows its Hindi line: %s' % st)
    pg.evaluate("apThLang('en')"); pg.wait_for_timeout(300)
    shot = os.path.join(os.path.dirname(__file__), 'out'); os.makedirs(shot, exist_ok=True)
    pg.screenshot(path=os.path.join(shot, 'v175_question_en.png'))
    pg.click('#thPz .go'); pg.wait_for_timeout(300)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz')]")
    ok(st[0] == q1 + 1 and st[1] is True and not st[2], 'Continue hides the question and plays the next slide: %s' % st)
    ok(pg.evaluate("document.activeElement&&document.activeElement.id") == 'thPlay', 'focus goes back to the Play button')
    # slide 42 (index 41): a number, in Hindi; Play also continues
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("apThLang('hi');apThGo(%d,false);apThPlay()" % (q2 - 1) + ""); pg.wait_for_timeout(2500)
    st = pg.evaluate("[AP.les.sc,!!document.getElementById('thPzN'),(document.querySelector('#thPz .q')||{}).textContent]")
    ok(st[0] == q2 and st[1] and 'कप' in (st[2] or ''), 'the number question appears in Hindi: %s' % st)
    pg.fill('#thPzN', '16'); pg.press('#thPzN', 'Enter')
    ok('no' in pg.evaluate("document.getElementById('thPzF').className"), 'a wrong number gets the wrong line')
    pg.fill('#thPzN', '70'); pg.press('#thPzN', 'Enter')
    fb = pg.evaluate("document.getElementById('thPzF').textContent")
    ok(fb.startswith('सही'), 'the right number gets the Hindi right line: %s' % fb)
    pg.screenshot(path=os.path.join(shot, 'v175_question_hi.png'))
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(300)
    st = pg.evaluate("[AP.les.sc,AP.th.play,!!document.getElementById('thPz')]")
    ok(st[0] == q2 + 1 and st[1] is True and not st[2], 'Play also continues to the next slide: %s' % st)
    # the question is asked once per opening; moving away hides it
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("apThGo(%d,false);apThPlay()" % (q2 - 1)); pg.wait_for_timeout(2500)
    ok(pg.evaluate("AP.les.sc") > q2, 'after it is answered, playing that slide again does not stop for the question')
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("AP.th.pzDone={};apThGo(%d,false);apThPlay()" % (q1 - 1)); pg.wait_for_timeout(2500)
    pg.evaluate("apThStep(-1)"); pg.wait_for_timeout(200)
    ok(not pg.evaluate("!!document.getElementById('thPz')"), 'moving to another slide hides the question')
    pg.evaluate("apThGo(%d,false);apThPlay()" % (q1 - 1)); pg.wait_for_timeout(2500)
    ok(pg.evaluate("!!document.getElementById('thPz')&&AP.les.sc") == q1, 'going back before answering asks the question again')
    pg.evaluate("apThTab('quiz')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("!document.getElementById('thPz')&&AP.th.pzK==null"), 'opening the quiz hides the question')
    pg.evaluate("apThTab('slides')"); pg.wait_for_timeout(200)
    # a short landscape phone: the whole card fits inside the stage
    pg.set_viewport_size({'width': 740, 'height': 360}); pg.wait_for_timeout(500)
    pg.evaluate("AP.th.pzDone={};apThGo(%d,false);apThPlay()" % (q1 - 1)); pg.wait_for_timeout(2500)
    r = pg.evaluate("(()=>{const c=document.getElementById('thPz'),b=document.getElementById('thBox');if(!c)return null;const x=c.getBoundingClientRect(),y=b.getBoundingClientRect();return [x.top>=y.top-1,x.bottom<=y.bottom+1]})()")
    ok(r == [True, True], 'on a short landscape phone the card stays inside the stage: %s' % r)
    # lectures without questions play straight through
    ok(pg.evaluate("apLesScenes().filter(x=>x.pz).length") == 2, 'only the two question slides carry a question')
    real = [e for e in errs if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not FAIL else '%d FAIL' % len(FAIL)); sys.exit(1 if FAIL else 0)
