"""Version 162: print for the study plan, statistics results, reading matrix and a blank reading sheet."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors)
    J = pg.evaluate
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;window._pr=[];window.open=()=>({document:{open(){},write(h){window._pr.push(h)},close(){}},focus(){},print(){}})")
    J("openSaveAsProject();document.getElementById('sapName').value='P';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("studyPatch('design',{type:'cross',pop:'Hostel students',n:'120',vars:[{name:'Sleep quality',role:'outcome',type:'scale'}],hyp:'Poor sleep goes with more stress'});spOpen()")
    J("if(!document.getElementById('spType').value)document.getElementById('spType').selectedIndex=1;spPrint()")
    h = J("window._pr.pop()||''")
    ok('Hostel students' in h and 'Sleep quality' in h and 'Poor sleep' in h and '<input' not in h, 'study plan prints with its variables')
    J("document.getElementById('spDlg').close();statsOpen();statsResultsShow('<table><tr><th>Group</th><th>Mean</th></tr><tr><td>A</td><td>4.2</td></tr></table>','t(10) = 2.10, p = .062')")
    ok(J("!!document.querySelector('#statsResults button[onclick=\"statsPrint()\"]')"), 'statistics print button is there')
    J("statsPrint()"); h = J("window._pr.pop()||''")
    ok('4.2' in h and 't(10) = 2.10' in h and 'Insert into document' not in h, 'statistics results print without buttons')
    J("document.getElementById('statsDlg').close();SH.papers=[{id:'a',title:'Sleep & stress <x>',cells:{}}];SH.papers[0].cells[shCols()[0]]='One finding';shMatrixPrint()")
    m = J("window._pr.pop()||''")
    ok('landscape' in m and 'One finding' in m and 'Sleep &amp; stress &lt;x&gt;' in m, 'reading matrix prints sideways, text escaped')
    r = J("readSheetHTML('',true)"); n = J("readSheetHTML('',false)")
    ok('app.appuscholar.com' not in n and 'class="wm"' in r and 'class="wm"' not in n and '<footer>' not in n, 'logo and footer can be switched off')
    pg.set_content(r); pg.pdf(path='/tmp/v162_sheet.pdf', prefer_css_page_size=True, print_background=True)
    pg.set_content(h); pg.pdf(path='/tmp/v162_stats.pdf')
    real = [e for e in errors if 'ERR_' not in str(e)]
    ok(not real, 'no page errors %s' % real[:3])
    b.close()
print('FAILS', len(fails)); sys.exit(1 if fails else 0)
