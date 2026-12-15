"""Version 155 part 2: PRISMA method fields and data room quotes, identifying words, backup warning."""
import sys
from playwright.sync_api import sync_playwright
fails=0
def ok(c,m):
    global fails
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails+=1
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('dialog',lambda d:d.dismiss())
    pg.goto('http://localhost:8765/index.html');pg.wait_for_timeout(1500)
    ok(pg.evaluate("()=>typeof wSynthCard==='function'&&SY_FIELDS.length===8"),'synthesis card has 8 method fields')
    ok(pg.evaluate("()=>wSynthOk({write:{B1:{type:'narr'}}})===true"),'narrative review not asked for synthesis fields')
    ok(pg.evaluate("()=>wSynthOk({write:{B1:{type:'sys'},B5:{}}})===false"),'systematic review needs the fields')
    ok(pg.evaluate("()=>{const f={};SY_FIELDS.forEach(x=>f[x[0]]='not applicable');return wSynthOk({write:{B1:{type:'sys'},B5:f}})}"),'fields filled passes')
    ok(pg.evaluate("()=>f2Auto({write:{B1:{type:'sys',rvS:'2 people',crit:'x'.repeat(30)}}},'8')==='B1'&&f2Auto({write:{}},'8')===''"),'F2 shows answered-in-B1 only when filled')
    ok(pg.evaluate("()=>Object.keys(F2_SUB).length===6"),'F2 sub-items listed')
    ok(pg.evaluate("()=>{LS.set(pkey('appu_ptd_ids'),'Rampur\\nMeena Devi');return ptdIdFind('She lived in Rampur, near the college.').join()==='Rampur'&&ptdIdFind('Rampuri tea').length===0&&ptdIdFind('meena devi said').join()==='Meena Devi'}"),'identifying words found whole-word, case-blind')
    ok(pg.evaluate("()=>{LS.set(pkey('appu_ptd_ids'),'');return ptdIdFind('Rampur').length===0}"),'empty list finds nothing')
    ok(pg.evaluate("()=>typeof ptdCopyQuote==='function'&&typeof ptdIdsOpen==='function'"),'quote and identifying-words functions exist')
    pg.evaluate("()=>ptdIdsOpen()");pg.wait_for_timeout(200)
    ok(pg.evaluate("()=>document.getElementById('ptdIdsDlg').open"),'identifying-words window opens')
    ok(pg.evaluate("()=>/ptdIdCheck/.test(downloadDoc.toString())&&/ptdIdCheck/.test(shareDocx.toString())&&/ptdIdCheck/.test(sharePdf.toString())"),'Word, share and PDF exits run the check')
    ok(pg.evaluate("()=>/ptdDocs\\(\\)\\.length/.test(backupExport.toString())"),'plain backup checks for participant data')
    ok(not errs,'no page errors '+str(errs));b.close()
print('failures:',fails);sys.exit(1 if fails else 0)
