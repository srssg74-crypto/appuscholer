"""Diagnostic: list requests that fail or return 4xx/5xx when the app opens under the test harness."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from harness import *
errs=[]
with sync_playwright() as p:
    b,pg=new_page(p,errs)
    pg.on('response',lambda r: print('RESP',r.status,r.url) if r.status>=400 else None)
    pg.on('requestfailed',lambda r: print('REQFAIL',r.url,r.failure))
    pg.goto(BASE);pg.wait_for_timeout(2500)
    print('ERRS',errs)
    b.close()
