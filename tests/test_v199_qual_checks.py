"""Version 199: qualitative method checks in Check my argument (A18-A22): coder agreement or saturation with reflexive
thematic analysis, saturation without how it was judged, "thematic analysis" with no kind named, and "objective" or
"unbiased" in an interpretive study. Sentences citing other studies are left alone; quantitative papers are not touched."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
IDS = ['A18', 'A19', 'A20', 'A21', 'A22']
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Q';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    def run(h):
        J("(h=>{editor.innerHTML=h;editor.dispatchEvent(new Event('input',{bubbles:true}))})(%s)" % json.dumps(h))
        return J("argCheck().filter(r=>%s.includes(r.id)).map(r=>r.id)" % json.dumps(IDS))
    M = '<h1>Methods</h1><p>This qualitative study used semi-structured interviews with twelve nursing students in Jaipur. %s</p>'
    r = run(M % 'Data were analysed with reflexive thematic analysis. Two coders reached 86% agreement, and Cohen\'s kappa was 0.81.')
    ok(r.count('A18') == 1 and 'A21' not in r, 'reflexive TA with coder agreement: A18 once: %s' % r)
    r = run(M % 'Data were analysed with reflexive thematic analysis. Data saturation was reached.')
    ok('A19' in r and 'A20' not in r, 'reflexive TA with saturation: A19, not A20: %s' % r)
    r = run(M % 'Data were analysed with framework analysis. Data saturation was reached.')
    ok('A20' in r, 'saturation claimed without how: A20: %s' % r)
    r = run(M % 'Data were analysed with framework analysis. Saturation was reached after the tenth interview, when no new codes appeared.')
    ok('A20' not in r, 'saturation with how it was judged: nothing: %s' % r)
    r = run(M % 'Data were analysed using thematic analysis.')
    ok('A21' in r, 'thematic analysis with no kind: A21: %s' % r)
    r = run(M % 'Data were analysed using thematic analysis (Braun & Clarke, 2006).')
    ok('A21' not in r, 'a kind named through its source: nothing: %s' % r)
    r = run(M % 'The study took an interpretivist stance. The analysis was objective and free of researcher bias.')
    ok('A22' in r, 'objective in an interpretive study: A22: %s' % r)
    r = run(M % 'The analysis was objective and free of researcher bias.')
    ok('A22' not in r, 'objective without an interpretive stance: nothing: %s' % r)
    r = run('<h1>Review of literature</h1><p>Kumar (2021) used reflexive thematic analysis and reported 90% agreement between coders (Kumar, 2021). Data saturation was reached in that study (Kumar, 2021).</p>' + M % 'Data were analysed with framework analysis; the matrix was revised three times.')
    ok(r == [], 'sentences describing other studies are left alone: %s' % r)
    r = run('<h1>Methods</h1><p>A cross-sectional survey of 300 students used the PSQI. Inter-rater agreement for the coding of open answers was kappa 0.80. The analysis was objective.</p>')
    ok(r == [], 'a quantitative paper is not touched: %s' % r)
    # review cases
    r = run(M % 'Data were analysed with reflexive thematic analysis. We did not seek inter-coder agreement or saturation; the first author coded alone.')
    ok(r == [], 'sentences that reject agreement and saturation are left alone: %s' % r)
    ok(J("(()=>{editor.innerHTML=%s;return argCheck().filter(r=>r.id==='A18').map(r=>r.kind)})()" % json.dumps(M % 'Data were analysed with reflexive thematic analysis. Two coders reached 86% agreement on the codes.')) == ['L'], 'A18 is a Look at this, not a Fix')
    r = run(M % 'This qualitative study of RTA survivors used framework analysis. Two coders reached kappa of 0.8 on the codes.')
    ok('A18' not in r, 'RTA meaning road traffic accident does not count as reflexive TA: %s' % r)
    r = run(M % 'Data were analysed with reflexive thematic analysis. Rather than saturation, we used information power to decide sample size.')
    ok('A19' not in r, 'rejecting saturation is left alone: %s' % r)
    r = run(M % 'Data were analysed with framework analysis. Patients had oxygen saturation above 94%.')
    ok('A20' not in r and 'A19' not in r, 'oxygen saturation is not data saturation: %s' % r)
    r = run('<h1>Methods</h1><h2>Reflexive thematic analysis</h2><p>This qualitative study used interviews. Data were analysed using thematic analysis.</p>')
    ok('A21' not in r and 'A20' not in r, 'the kind named in a heading counts: %s' % r)
    r = run(M % 'Data were analysed with framework analysis. Interviews continued until data saturation.' + '<h2>Sample size</h2><p>Saturation was judged when the twelfth interview added no new codes.</p>')
    ok('A20' not in r, 'how saturation was judged, in another paragraph, counts: %s' % r)
    r = run(M % 'Within a constructivist paradigm the analysis cannot be objective or free of researcher bias, so we kept a reflexive journal.')
    ok('A22' not in r, 'a constructivist study saying it cannot be objective is left alone: %s' % r)
    r = run(M % 'The study took an interpretivist stance. The objective findings are listed in Table 2.')
    ok('A22' not in r, '"objective findings" is not a claim about the analysis: %s' % r)
    r = run(M % 'Data were analysed with reflexive thematic analysis.' + '<p>Survey open answers were coded by two raters with a fixed codebook; Cohen\'s kappa was 0.82.</p>')
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'mixed'});studySet(o)})()")
    r = run(M % 'Data were analysed with reflexive thematic analysis.' + '<p>Survey open answers were coded by two raters; Cohen\'s kappa was 0.82.</p>')
    ok('A18' not in r, 'a mixed-methods survey part with kappa is left alone: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'survey'});studySet(o)})()")
    r = run('<h1>Methods</h1><p>Few qualitative studies in India have used thematic analysis to explore this. This survey analysed data objectively.</p>')
    ok(r == [], 'a study planned as a survey is not touched: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'qualitative'});studySet(o)})()")
    r = run('<h1>पद्धति</h1><p>यह गुणात्मक अध्ययन था। Data का विश्लेषण विषयगत विश्लेषण से किया गया। संतृप्ति आ गई।</p>')
    ok('A21' in r and 'A20' in r, 'Hindi body text: %s' % r)
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:''});studySet(o)})()")
    J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
    run(M % 'Data were analysed using thematic analysis.')
    hi = J("argCheck().filter(r=>r.id==='A21').map(r=>r.name+'|'+r.msg)")
    ok(len(hi) == 1 and 'कौन सी' in hi[0], 'Hindi wording: %s' % hi)
    real = [e for e in errors if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
    ok(not real, 'no page errors: %s' % real[:3])
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
