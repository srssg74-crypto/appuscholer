"""Run one shard of tests/test_*.py (and stats_check on shard 0). Usage: python tests/ci_shard.py <shard> <of>.
Known old failures are reported but do not fail the job; a new failure does."""
import sys, os, glob, subprocess, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWN={'test_book_plan.py','test_reader_better.py'}
k,n=int(sys.argv[1]),int(sys.argv[2])
files=sorted(glob.glob(os.path.join(ROOT,'tests','test_*.py')))
mine=[f for i,f in enumerate(files) if i%n==k]
if k==0: mine.append(os.path.join(ROOT,'tests','stats_check.py'))
new_fail=[];known_fail=[];out=[]
for f in mine:
    t=time.time()
    try: r=subprocess.run([sys.executable,f],cwd=ROOT,capture_output=True,text=True,timeout=300); code=r.returncode; log=(r.stdout+r.stderr)[-3000:]
    except subprocess.TimeoutExpired: code=124; log='timed out after 300 s'
    name=os.path.basename(f)
    print('%s %s (%.0f s)'%('PASS' if code==0 else 'FAIL',name,time.time()-t),flush=True)
    if code:
        (known_fail if name in KNOWN else new_fail).append(name)
        print(log)
summ=os.environ.get('GITHUB_STEP_SUMMARY')
if summ:
    with open(summ,'a') as s:
        s.write('### Shard %d of %d: %d files\n'%(k+1,n,len(mine)))
        s.write('- New failures: %s\n'%(', '.join(new_fail) or 'none'))
        s.write('- Known old failures: %s\n'%(', '.join(known_fail) or 'none'))
print('NEW FAILURES:',new_fail,'KNOWN:',known_fail)
sys.exit(1 if new_fail else 0)
