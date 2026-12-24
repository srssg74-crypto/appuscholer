"""Version 172: pausing a recorded lecture slide and pressing Play again carries on from where it stopped
(one second earlier), instead of starting the slide again. Moving to another slide, or another language,
starts that slide from the beginning."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, _ensure_server, BASE
from playwright.sync_api import sync_playwright
_ensure_server()
FAIL = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: FAIL.append(m)
# A fake Audio: playing advances the clock slowly and never ends by itself; it records where each play started.
FAKE = r"""
window.__starts=[];window.__stall=false;
window.Audio=function(src){const a={dataset:{},duration:60,playbackRate:1,paused:true,readyState:0,_t:0,_c:0,
  play(){if(!a.src)return Promise.resolve();a.paused=false;
    setTimeout(()=>{a.readyState=1;a.onloadedmetadata&&a.onloadedmetadata();window.__starts.push([a.dataset.rec,a._c]);
      clearInterval(a._t);if(window.__stall)return;a._t=setInterval(()=>{if(a.paused)return;a._c+=1;a.ontimeupdate&&a.ontimeupdate()},100)},30);return Promise.resolve()},
  pause(){a.paused=true;clearInterval(a._t)}};
  // like a real element, setting the time fires a timeupdate
  Object.defineProperty(a,'currentTime',{get(){return a._c},set(v){a._c=v;setTimeout(()=>a.ontimeupdate&&a.ontimeupdate(),0)}});
  Object.defineProperty(a,'src',{get(){return a._src},set(v){a._src=v;a.readyState=0;a._c=0}});a.src=src;return a};
"""
with sync_playwright() as p:
    errs = []
    b, pg = new_page(p, errs)
    pg.add_init_script(FAKE)
    pg.goto(BASE); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.setItem('appu_voice','1');localStorage.setItem('appu_lectlang','en');localStorage.setItem('appu_field','psychology')")
    pg.evaluate("apLibOpen()"); pg.wait_for_timeout(400)
    pg.evaluate("apLibPick('lib_power-and-sample-size')"); pg.wait_for_timeout(1500)
    pg.evaluate("__starts.length=0;apThGo(2,false);apThPlay()"); pg.wait_for_timeout(1300)
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    t = pg.evaluate("AP.th.resume&&AP.th.resume.t")
    ok(t and t >= 5, 'pause remembers how far the slide had played: %s s' % t)
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(400)
    s = pg.evaluate("__starts")
    ok(len(s) == 2 and s[1][0] == s[0][0] and abs(s[1][1] - (t - 1)) < 0.01, 'Play carries on from there, one second earlier: %s' % s)
    ok(pg.evaluate("AP.les.sc") == 2, 'still on the same slide')
    # pause, then move to another slide: that slide starts from the beginning
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("__starts.length=0;apThGo(3,false);apThPlay()"); pg.wait_for_timeout(400)
    s = pg.evaluate("__starts")
    ok(s and s[0][1] == 0 and '/03.mp3' in s[0][0], 'a different slide starts from its beginning: %s' % s)
    # pause, change language: the other language's file starts from the beginning
    pg.wait_for_timeout(800); pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("__starts.length=0;apThLang('hi')"); pg.wait_for_timeout(200)
    if not pg.evaluate("AP.th.play"): pg.evaluate("apThPlay()")
    pg.wait_for_timeout(400)
    s = pg.evaluate("__starts")
    ok(s and '_hi/' in s[0][0] and s[0][1] == 0, 'the other language starts the slide from its beginning: %s' % s)
    # pausing near the end of the last slide and pressing Play carries on there; the lecture does not start again
    pg.evaluate("apThPlay()") if pg.evaluate("AP.th.play") else None
    pg.wait_for_timeout(200)
    last = pg.evaluate("apLesScenes().length-1")
    pg.evaluate("__starts.length=0;apThGo(%d,false);apThPlay()" % last); pg.wait_for_timeout(1300)
    pg.evaluate("AP.th.si=thSent(apLesScenes()[%d].speak).length-1;apThPlay()" % last); pg.wait_for_timeout(200)
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(400)
    s = pg.evaluate("[AP.les.sc,__starts]")
    ok(s[0] == last and len(s[1]) == 2 and s[1][1][1] > 0, 'on the last slide, Play after a pause carries on there and does not restart the lecture: %s' % s)
    # a second pause before the stored place is reached keeps it
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    r = pg.evaluate("(()=>{const t=AP.th.resume&&AP.th.resume.t;apThPlay();apThPlay();return [t,AP.th.resume&&AP.th.resume.t]})()")
    ok(r[0] and r[1] == r[0], 'pausing again before the slide reaches its stored place keeps that place: %s' % r)
    # a place stored for another slide is not used
    pg.evaluate("__starts.length=0;apThGo(3,false);AP.th.resume={url:thRecUrl(3),t:20,sc:5};apThPlay()"); pg.wait_for_timeout(400)
    s = pg.evaluate("__starts")
    ok(s and s[0][1] == 0, 'a place stored for another slide is not used: %s' % s)
    # a resumed file that never plays still falls back to the device voice after 8 seconds
    pg.evaluate("apThPlay()"); pg.wait_for_timeout(200)
    pg.evaluate("AP.th.recBad={};apThGo(4,false);AP.th.resume={url:thRecUrl(4),t:20,sc:4};window.__stall=true;apThPlay()"); pg.wait_for_timeout(9000)
    st = pg.evaluate("[Object.keys(AP.th.recBad||{}),AP.th.play]")
    ok(any(k.endswith('|4') for k in st[0]) and st[1], 'the seek alone does not count as playing: a stalled file falls back after 8 seconds: %s' % st)
    pg.evaluate("window.__stall=false")
    real = [e for e in errs if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not FAIL else '%d FAIL' % len(FAIL)); sys.exit(1 if FAIL else 0)
