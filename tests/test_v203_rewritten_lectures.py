"""Version 203 onward: library lectures rewritten to the 30 Nov 2026 lecture rules. For each rewritten lecture:
50 to 70 slides, board lines short enough (two lines, at most 40 characters, both languages), a 4 or 5 question
quiz with a reason for every option, two or three questions for the class, and in the theatre every question
stops the lecture after its slide in English and Hindi and answers a right and a wrong choice."""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, _ensure_server, BASE
from playwright.sync_api import sync_playwright
_ensure_server()
FAIL = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: FAIL.append(m)
REWRITTEN = ['effect-size-and-confidence-intervals', 'power-and-sample-size', 'choosing-the-right-test', 'parametric-versus-rank-tests', 'multiple-comparisons-in-practice', 'correlation-and-causation', 'regression-in-plain-words', 'missing-data-outliers-cleaning', 'factor-analysis-in-one-hour', 'reliability-of-a-scale']
FAKE = r"""
window.Audio=function(src){const a={src,dataset:{},currentTime:0,duration:4,playbackRate:1,paused:true,readyState:1,
  play(){if(!a.src)return Promise.resolve();a.paused=false;setTimeout(()=>{a.currentTime=4;a.ontimeupdate&&a.ontimeupdate();a.onended&&a.onended()},150);return Promise.resolve()},
  pause(){a.paused=true}};return a};
"""
src = open(os.path.join(os.path.dirname(__file__), '..', 'index.html'), encoding='utf-8').read()
lect = {}
for l in src.split('\n'):
    if l.startswith('apLibAdd({'):
        o = json.loads(l[9:l.rstrip().rfind(')')]); lect[o['id']] = o
for lid in REWRITTEN:
    d = lect[lid]; S = d['slides']
    ok(50 <= len(S) <= 70, '%s: 50 to 70 slides (%d)' % (lid, len(S)))
    long_ = [(i, x) for i, s in enumerate(S) for k in ('board', 'boardH') for x in s[k] if len(x) > 40] + \
            [(i, k) for i, s in enumerate(S) for k in ('board', 'boardH') if len(s[k]) > 2]
    ok(not long_, '%s: board lines at most 40 characters, two lines: %s' % (lid, long_[:3]))
    ok(not any(s.get('f') for s in S), '%s: no field-specific slides' % lid)
    ok(all(s['say'].strip() and s['sayH'].strip() for s in S), '%s: every slide is spoken in both languages' % lid)
    Qz = d['quiz']
    ok(4 <= len(Qz) <= 5 and all(len(q['r']) == len(q['o']) == len(q['oH']) == len(q['rH']) for q in Qz), '%s: 4 or 5 quiz questions, a reason for every option' % lid)
    P = [i for i, s in enumerate(S) if s.get('pause')]
    ok(2 <= len(P) <= 3, '%s: two or three questions for the class (%s)' % (lid, P))
    sach = [i for i, s in enumerate(S) if re.search(r'(हाइपोथीसिस|hypothesis)[^।]{0,30}सच', s['sayH'])]
    ok(not sach, '%s: a hypothesis is never सच: %s' % (lid, sach))
with sync_playwright() as p:
    errs = []
    b, pg = new_page(p, errs)
    pg.add_init_script(FAKE)
    pg.goto(BASE); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.setItem('appu_voice','1');localStorage.setItem('appu_lectlang','en');localStorage.setItem('appu_field','psychology')")
    for lid in REWRITTEN:
        for lg in ('en', 'hi'):
            pg.evaluate("apLibOpen()"); pg.wait_for_timeout(300)
            pg.evaluate("k=>apLibPick(k)", 'lib_' + lid); pg.wait_for_timeout(1200)
            pg.evaluate("l=>apThLang(l)", lg); pg.wait_for_timeout(300)
            n = pg.evaluate("apLesScenes().length")
            ok(n == len(lect[lid]['slides']), '%s %s: the theatre shows every slide (%d)' % (lid, lg, n))
            Q = pg.evaluate("apLesScenes().map((x,i)=>x.pz?i:-1).filter(i=>i>=0)")
            for q in Q:
                pz = lect[lid]['slides'][q]['pause']
                pg.evaluate("i=>{apThGo(i,false);apThPlay()}", q - 1); pg.wait_for_timeout(2500)
                st = pg.evaluate("[AP.les.sc,AP.th.play,(document.querySelector('#thPz .q')||{}).textContent||'']")
                want = pz['qH'] if lg == 'hi' else pz['q']
                ok(st[0] == q and st[1] is False and want[:20] in st[2], '%s %s: question at slide %d stops the lecture: %s' % (lid, lg, q, st[:2]))
                a = pz['a']; wrong = 1 if a == 0 else 0
                pg.click('#thPz .o button[data-i="%d"]' % wrong)
                cls = pg.evaluate("document.getElementById('thPzF').className")
                pg.click('#thPz .o button[data-i="%d"]' % a)
                cls2 = pg.evaluate("[document.getElementById('thPzF').className,document.getElementById('thPzF').textContent]")
                right = pz['rightH'] if lg == 'hi' else pz['right']
                ok('no' in cls and 'ok' in cls2[0] and right[:15] in cls2[1], '%s %s: wrong and right choices answered at slide %d' % (lid, lg, q))
            pg.evaluate("apThClose&&apThClose()") if pg.evaluate("typeof apThClose==='function'") else None
            pg.wait_for_timeout(300)
    # Quizzes: each lecture rotates its own answers, so one quiz changing length never reorders another;
    # saved picks belong to the quiz they were made on.
    q = pg.evaluate("""()=>{apQuizBalance();const k='lib_reliability-of-a-scale',before=AP_QUIZ[k].map(x=>x.a);
      const t0=apQuizHash(k),exp=AP_QUIZ[k].map((x,i)=>(t0+i)%x.o.length);return [before,exp]}""")
    ok(q[0] == q[1], 'a quiz is rotated from its own starting point: %s' % q)
    st = pg.evaluate("""()=>{const k='lib_power-and-sample-size';LS.set('appu_quiz4','{}');apQuizPut(k,[1,0]);const a=apQuizSel(k);
      const all=JSON.parse(LS.get('appu_quiz4'));all[k].s='old';LS.set('appu_quiz4',JSON.stringify(all));return [a,apQuizSel(k)]}""")
    ok(st[0] == [1, 0] and st[1] == [], 'saved picks come back, and are dropped once the quiz is rewritten: %s' % st)
    vs = pg.evaluate("""()=>Object.keys(AP_REC).filter(k=>/effect-size|power-and|choosing-the|parametric-v|multiple-comp|correlation-and|regression-in|missing-data|factor-analysis|reliability-of/.test(k)).map(k=>AP_REC[k])""")
    ok(all(v.endswith('-r2') for v in vs), 'rewritten lectures play from new folders, never old cached files: %s' % vs)
    real = [e for e in errs if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not FAIL else '%d FAIL' % len(FAIL)); sys.exit(1 if FAIL else 0)
