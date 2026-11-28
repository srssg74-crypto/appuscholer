"""Version 143: the questionnaire in Hindi, English or both.
- GAD-7 Hindi is the owner's official text, built in; RSES and SWLS Hindi are pasted by the student.
- Own questions and plan questions take Hindi lines; answers keep the same codes in every language.
- The secure form shows the Hindi and still sends the English answer word; a form_language column is added."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
GAD_HI1 = 'बेचैनी, चिंता या तनाव महसूस करना'
with sync_playwright() as p:
    errs = []
    b, pg = harness.new_page(p, errs)
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    pg.evaluate("""(()=>{localStorage.setItem('appu_me',JSON.stringify({name:'Priya Meena'}));const o=studyGet();o.idea={topic:'Sleep and exam anxiety'};
      o.design={type:'correlational',pop:'students',n:'120',vars:[{name:'Sleep quality',role:'predictor',type:'score',scale:'own'},{name:'Exam anxiety',role:'outcome',type:'score',scale:'GAD7'},{name:'Hostel stay',role:'covariate',type:'yesno'}],hyp:'H1'};
      o.qn={built:true,demo:['age','gender'],lang:'both',own:{'Sleep quality':'I sleep well\\nI wake up tired (R)'},ownHi:{'Sleep quality':'मुझे अच्छी नींद आती है\\nमैं थका हुआ उठता हूँ'},ownResp:{'Sleep quality':'freq5'},hiText:{Hostel_stay:'क्या आप हॉस्टल में रहते हैं?'},extraScales:['RSES']};studySet(o);return 1})()""")
    r = pg.evaluate("""(()=>{const it=qnItems();const g=it.find(i=>i.col==='GAD7_1'||i.col==='GAD7_01'),s=it.find(i=>i.own),gd=it.find(i=>i.col==='gender');
      return {g:g&&g.th,gl:g&&g.rh,s:[s.th,s.rh&&s.rh[0]],gd:[gd.th,gd.rh&&gd.rh[1]],gaps:qnHiGaps()}})()""")
    ok(r['g'] == GAD_HI1 and r['gl'][3] == 'लगभग रोज़ाना', 'GAD-7 Hindi items and answers are built in')
    ok(r['s'] == ['मुझे अच्छी नींद आती है', 'कभी नहीं'], 'own question takes its Hindi line and Hindi answer words')
    ok(r['gd'] == ['जेंडर', 'पुरुष'], 'background questions have Hindi')
    ok(any('RSES' in x for x in r['gaps']) and not any('GAD' in x for x in r['gaps']), 'RSES Hindi must be pasted before the form; GAD-7 needs nothing: ' + str(r['gaps']))
    r = pg.evaluate("""(sfLink(false)).then(u=>u)""")
    ok(r is None, 'the form link waits until the Hindi is complete')
    # paste RSES Hindi (ten placeholder Devanagari lines stand in for the student's copy)
    r = pg.evaluate("""(()=>{slOpenScale('RSES');const t=document.getElementById('slPasteHi');t.value=Array.from({length:10},(_,i)=>(i+1)+'. कथन '+(i+1)).join('\\n');slSaveTextHi('RSES');return [slHasHi(slById('RSES')),qnHiGaps()]})()""")
    ok(r[0] and r[1] == [], 'after pasting, the RSES Hindi is saved and nothing is missing')
    h = pg.evaluate("""(()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());const d=document.createElement('div');d.innerHTML=qnHTML();return d.innerText})()""")
    ok('I sleep well' in h and 'मुझे अच्छी नींद आती है' in h and 'Never / कभी नहीं' in h, 'Word file in both languages shows English and Hindi')
    ok('पिछले 2 सप्ताहों के दौरान' in h and 'अनुमति की आवश्यकता नहीं है' in h, 'GAD-7 Hindi instruction and the owner Hindi credit line are printed')
    ok('Priya Meena' in h and '[your name]' not in h, 'Hindi introduction carries the name')
    pg.evaluate("""(async()=>{const kp=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits']);const pub=await crypto.subtle.exportKey('jwk',kp.publicKey),priv=await crypto.subtle.exportKey('jwk',kp.privateKey);
      LS.set('appu_sfkey_'+sfPid(),JSON.stringify({sid:'t143',pub:pub,priv:priv}));return 1})()""")
    r = pg.evaluate("""(()=>{const def=sfDef();const g=def.q.find(x=>x.c.indexOf('GAD7')===0);return {ml:def.ml,qh:g.qh,rh:g.rh,r:g.r}})()""")
    ok(r['ml'] == 'both' and r['qh'] == GAD_HI1 and r['r'][0] == 'Not at all' and r['rh'][0] == 'बिल्कुल नहीं', 'the form definition carries Hindi but keeps English answer values')
    csv = pg.evaluate("""sfCsvText([{pc:'P1',lang:'hi',a:{age:'20',gender:'Woman',Sleep_quality_01:'Often',GAD7_1:'Several days',GAD7_01:'Several days'}}])""")
    head, row = csv.split('\n')[0].split(','), csv.split('\n')[1].split(',')
    ok(head[-1] == 'form_language' and row[-1] == '2', 'form data gets form_language = 2 for Hindi')
    ok(row[head.index('Sleep_quality_01')] == '4', 'codes are the same in every language')
    # Hindi only: the Word file has no English questions
    h = pg.evaluate("""(()=>{const o=studyGet();o.qn.lang='hi';studySet(o);const d=document.createElement('div');d.innerHTML=qnHTML();return d.innerText})()""")
    ok('मुझे अच्छी नींद आती है' in h and 'I sleep well' not in h, 'Hindi-only Word file shows only the Hindi question')
    # the participant form renders Hindi and sends English values
    u = pg.evaluate("sfLink(false)")
    ok(bool(u), 'the form link is made once the Hindi is complete')
    if u:
        pg2 = pg.context.new_page(); pg2.goto(u); pg2.wait_for_timeout(1500)
        t2 = pg2.evaluate("document.body.innerText")
        ok(GAD_HI1 in t2 and 'Feeling nervous' not in t2, 'Hindi form shows the Hindi GAD-7 only')
        v = pg2.evaluate("[...document.querySelectorAll('input[type=radio]')].slice(0,4).map(x=>x.value)")
        ok(v[:2] == ['Woman', 'Man'], 'radio values stay the English answer words: ' + str(v))
        pg2.close()
    # fingerprints: the published RSES Hindi passes; a changed, moved or garbled line is pointed out
    RSES = ['कुल मिलाकर, मैं अपने आप से संतुष्ट हूँ।','कभी-कभी मुझे लगता है कि मैं बिल्कुल भी काम का नहीं हूँ।','मुझे लगता है कि मुझमें एकाधिक अच्छे गुण हैं।','मैं अन्य लोगों के बराबर काम करने में सक्षम हूँ।','मुझे लगता है कि मुझमे गर्व करने लायक बहुत कुछ नहीं है।','मैं निश्चित रूप से कभी-कभी अयोग्य/ बेकार महसूस करता हूँ।','मुझे लगता है कि मैं कम से कम दूसरों के तरह योग्य हूँ।','काश! मुझे मेरे लिए और सम्मान होता।','कुल मिलाकर, मुझे विश्वास होने लगा है कि मैं असफल हूँ।','मैं अपने प्रति सकारात्मक दृष्टिकोण रखता हूँ।']
    def chk(lines):
        return pg.evaluate("(L)=>slHiCheck(slById('RSES'),L)", lines)
    ok(chk(['a'+x if i in (1,4) else x for i,x in enumerate(RSES)]) == [], 'the published Hindi RSES (with the paper\'s "a" marks) matches its fingerprints')
    w = chk(RSES[:5]+['मैं कभी-कभी बेकार महसूस करता हूँ।']+RSES[6:])
    ok(len(w) == 1 and '6' in w[0], 'a changed item 6 is pointed out: ' + str(w))
    w = chk([RSES[1], RSES[0]] + RSES[2:])
    ok(len(w) == 2 and 'item 2' in w[0], 'swapped items are reported as out of order: ' + str(w))
    w = chk(['कुल मिलाकर, मैैं अपने आप से संतष्‍ु ‍ट हू।ँ'] + RSES[1:])
    ok(len(w) == 1 and ('PDF' in w[0] or 'does not match' in w[0]), 'a line garbled by PDF copying is pointed out: ' + str(w))
    # a scale the student brings: items, Hindi, reverse items, subscales, mean, multiplier, bands
    r = pg.evaluate("""(()=>{myScaleOpen();const f=(i,v)=>{document.getElementById(i).value=v};
      f('msName','Test Stress Scale');f('msShort','TSS');f('msCite','Author, A. (2020). A test stress scale. Journal of Tests, 1, 1-10.');
      f('msItems','I feel tense\\nI feel calm\\nI worry\\nI sleep well');f('msLabels','Never\\nSometimes\\nOften\\nAlways');f('msMin','0');f('msRev','2, 4');
      f('msSubs','Tension: 1, 2\\nWorry: 3, 4');f('msBands','0-30: Too high');document.getElementById('msMethod').value='sum';f('msMult','2');
      f('msItemsHi','मैं तनाव महसूस करता हूँ\\nमैं शांत महसूस करता हूँ\\nमैं चिंता करता हूँ\\nमुझे अच्छी नींद आती है');f('msLabelsHi','कभी नहीं\\nकभी-कभी\\nअक्सर\\nहमेशा');
      myScaleSave('');const e1=document.getElementById('msErr').textContent;
      f('msBands','0-12: Low\\n13-24: High');myScaleSave('');return [e1,!!SCALES.find(z=>z.id==='TSS'),document.getElementById('myScaleDlg').open]})()""")
    ok('outside' in r[0] or 'बाहर' in r[0], 'a band beyond the possible total (0 to 24) is refused: ' + r[0])
    ok(r[1] and not r[2], 'the brought scale is saved and joins the scale list')
    r = pg.evaluate("""(()=>{const o=studyGet();o.qn.lang='both';o.qn.extraScales=['RSES','TSS'];studySet(o);const it=qnItems().filter(i=>i.scale&&i.scale.id==='TSS');
      return [it.length,it[0].col,it[1].th,it[0].rh&&it[0].rh[3],qnCodes(it[0]).map(c=>c[0]).join(',')]})()""")
    ok(r[0] == 4 and r[1] == 'TSS_01' and r[2] == 'मैं शांत महसूस करता हूँ' and r[3] == 'हमेशा' and r[4] == '0,1,2,3', 'the brought scale enters the questionnaire with Hindi and codes 0-3: ' + str(r))
    r = pg.evaluate("""(()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());showTool('stats');const ta=document.getElementById('statsPaste');
      ta.value='id,TSS_01,TSS_02,TSS_03,TSS_04\\nA,3,0,3,0\\nB,0,3,Often,3\\nC,1,2,,1';statsParse();slScoreOpen('TSS');slScoreRun();const d=window._statsData,H=d.headers;
      return {H:H,A:d.rows[0].slice(5),B:d.rows[1].slice(5),C:d.rows[2].slice(5)}})()""")
    ok(r['H'][-4:] == ['TSS_total','TSS_band','TSS_Tension','TSS_Worry'], 'total, band and subscale columns are added: ' + str(r['H']))
    ok(r['A'][:2] == ['24','High'] and r['A'][2:] == ['12','12'], 'reverse items, the multiplier and the bands are applied: ' + str(r['A']))
    ok(r['B'][0] == '4' and r['B'][2:] == ['0','4'], 'a word answer is coded from the scale\'s own choices: ' + str(r['B']))
    ok(r['C'][0] == '' and r['C'][2] == '4' and r['C'][3] == '', 'a missing item blanks only the totals that need it: ' + str(r['C']))

    # review: a hostile brought scale cannot inject markup; an old questionnaire stays English; a clashing name is refused
    r = pg.evaluate("""(()=>{window.__x=0;LS.set('appu_myscales',JSON.stringify([{id:'EVIL',short:'A<img src=x onerror=__x=1>',name:'N<svg onload=__x=1>',construct:'<b>c</b>',url:'javascript:__x=1',items:['a','b'],labels:['x','y'],codings:[{min:1}],reverse:'oops'}]));
      slOpen();slPick('EVIL');const h=document.getElementById('scaleDlg').innerHTML;document.getElementById('scaleDlg').close();return [window.__x,/<img|<svg|javascript:/i.test(h),slById('EVIL')&&slById('EVIL').reverse.length]})()""")
    ok(r[0] == 0 and not r[1] and r[2] == 0, 'a hostile saved scale is cleaned: no markup, no javascript link, broken reverse list ignored: ' + str(r))
    r = pg.evaluate("""(()=>{const o=studyGet();delete o.qn.lang;studySet(o);localStorage.setItem('appu_lang','hi');return [qnLang(qnModel().q),qnLangCol()]})()""")
    ok(r == ['en', False], 'an existing questionnaire without a language choice stays English even with the app in Hindi')
    r = pg.evaluate("""(()=>{myScaleOpen();const f=(i,v)=>{document.getElementById(i).value=v};f('msName','Sleep');f('msShort','Sleep quality');f('msCite','Author, A. (2020). Title. Journal, 1, 1-10.');f('msItems','a\\nb');f('msLabels','x\\ny');f('msMin','1');myScaleSave('');const e=document.getElementById('msErr').textContent;
      f('msShort','SQX');f('msMin','');myScaleSave('');const e2=document.getElementById('msErr').textContent;f('msMin','1');f('msBands','2-3: Low\\n5-4: x');myScaleSave('');const e3=document.getElementById('msErr').textContent;
      f('msBands','2-2: Low\\n4-4: High');myScaleSave('');const e4=document.getElementById('msErr').textContent;document.getElementById('myScaleDlg').close();return [e,e2,e3,e4]})()""")
    ok(('clash' in r[0]) or ('टकराएँ' in r[0]), 'a short name that clashes with a plan variable is refused: ' + r[0])
    ok(r[1] != '' and r[3] != '' and ('gap' in r[3] or 'जगह' in r[3]), 'an empty first number and a gap between bands are refused: ' + str(r[1:]))

    # review round 2: citations keep "&"; a scale used by its own variable re-saves; shared columns are caught; even-step bands
    r = pg.evaluate("""(()=>{LS.set('appu_myscales','[]');myScalesSync();const o=studyGet();o.design.vars.push({name:'Res',role:'outcome',type:'score',scale:'Res'});studySet(o);
      myScaleOpen();const f=(i,v)=>{document.getElementById(i).value=v};f('msName',"Beck's Res scale");f('msShort','Res');f('msCite',"Emmons, R. A., & O'Brien, K. (2001). Title. Journal, 1, 1-10.");f('msItems','a\\nb\\nc');f('msLabels','x\\ny');f('msMin','1');f('msMult','2');f('msBands','6-8: Low\\n10-12: High');
      myScaleSave('');const e1=document.getElementById('myScaleDlg').open?document.getElementById('msErr').textContent:'';const x=slById('Res');myScaleOpen('Res');myScaleSave('Res');const e2=document.getElementById('myScaleDlg').open?document.getElementById('msErr').textContent:'';
      return [e1,e2,x&&x.cite,x&&x.name]})()""")
    ok(r[0] == '' and r[1] == '', 'even-step bands and re-saving a scale its own variable uses are both accepted: ' + str(r[:2]))
    ok(r[2] and '& O\'Brien' in r[2] and "Beck's" in r[3], 'the citation keeps "&" and apostrophes: ' + str(r[2:]))
    r = pg.evaluate("""(()=>{const o=studyGet();o.design.vars.push({name:'Res',role:'predictor',type:'score',scale:'own'});o.qn.own=Object.assign({},o.qn.own,{Res:'one\\ntwo'});o.qn.extraScales=['Res'];studySet(o);
      return qnDupCols()})()""")
    ok('Res_01' in r, 'a column shared by a brought scale and own questions is caught: ' + str(r))
    r = pg.evaluate("""(()=>{const o=studyGet();o.design.vars=o.design.vars.filter(v=>v.name!=='Res');o.qn.extraScales=[];o.qn.lang='both';studySet(o);const c=sfCsvText([{pc:'X',lang:'en',ml:'hi',a:{}}]).split('\\n')[1].split(',');return c[c.length-1]})()""")
    ok(r == '2', 'an answer given on a Hindi-only form stays coded Hindi after the form is changed to both languages')

    real = [e for e in errs if e[0] == 'pageerror']
    ok(not real, 'no page errors: ' + str(real[:3]))
    b.close()
sys.exit(1 if fails else 0)
