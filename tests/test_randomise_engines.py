"""The two allocation engines (tools/randomise/alloc.js and randomise.py) must give the same answer
for the same seed. Runs the engines' own tests, then 25 fresh seeds through both engines and compares."""
import json, os, subprocess, sys, random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'tools', 'randomise')
sys.path.insert(0, D)
import randomise as R

def run(cmd, **kw):
    r = subprocess.run(cmd, cwd=D, capture_output=True, text=True, timeout=120, **kw)
    assert r.returncode == 0, (cmd, r.stdout[-800:], r.stderr[-800:])
    return r.stdout

out = run(['node', 'test_alloc.js']); assert 'FAIL' not in out, out[-800:]
run([sys.executable, 'test_randomise.py'])

rng = random.Random(20270102)
seeds = [bytes(rng.getrandbits(8) for _ in range(32)) for _ in range(25)]
HI = {"method": "perm", "maker": "डॉ. मीना शर्मा", "holder": "समन्वयक", "arms": "A,B"}
pairs = [["u%d" % i, "v%d" % i] for i in range(6)]

JS = r'''
const A=require("./alloc.js");const inp=JSON.parse(require("fs").readFileSync(0,"utf8"));
const out=inp.seeds.map(h=>{const s=Uint8Array.from(Buffer.from(h,"hex"));
 return {commit:A.commitment(s),simple:A.simple(s,30,["A","B"]),blocks:A.permutedBlocks(s,40,["A","B"]),
  pairs:A.matchedPairs(s,inp.pairs),plan:A.planHash(inp.plan),
  cross:A.crossover(s,8,["X","Y"])}});
const bad={};
try{A.planHash({"x":"a\ud800b"});bad.surrogate="accepted"}catch(e){bad.surrogate="refused"}
try{A.matchedPairs(Uint8Array.from(Buffer.from(inp.seeds[0],"hex")),[[1,2],["1",3]]);bad.pair="accepted"}catch(e){bad.pair="refused"}
console.log(JSON.stringify({out,bad}));'''
payload = json.dumps({"seeds": [s.hex() for s in seeds], "pairs": pairs, "plan": HI})
res = json.loads(subprocess.run(['node', '-e', JS], cwd=D, input=payload, capture_output=True, text=True, timeout=120).stdout)
for s, j in zip(seeds, res['out']):
    assert j['commit'] == R.commitment(s), 'commitment'
    assert j['simple'] == R.simple(s, 30, ['A', 'B']), 'simple'
    assert j['blocks'] == R.permuted_blocks(s, 40, ['A', 'B']), 'permuted blocks'
    assert j['pairs'] == R.matched_pairs(s, pairs), 'matched pairs'
    assert j['plan'] == R.plan_hash(HI), 'plan hash'
    assert j['cross'] == [list(r) for r in R.crossover(s, 8, ['X', 'Y'])], 'crossover'

def refused(f):
    try: f()
    except ValueError: return True
    return False
assert res['bad']['surrogate'] == 'refused' and refused(lambda: R.plan_hash({"x": "a\ud800b"})), 'lone surrogate'
assert res['bad']['pair'] == 'refused' and refused(lambda: R.matched_pairs(seeds[0], [[1, 2], ["1", 3]])), '1 and "1" are one unit'
# Non-text ids: both engines must refuse the same inputs.
BAD = [[[1, "a"], [1.0, "b"]], [[1, "a"], [True, "b"]], [[None, "x"], ["None", "y"]], [[[1, 2], "a"], ["b", "c"]]]
JS2 = r'''const A=require("./alloc.js");const s=new Uint8Array(32);const o=JSON.parse(require("fs").readFileSync(0,"utf8")).map(p=>{try{A.matchedPairs(s,p);return "accepted"}catch(e){return "refused"}});console.log(JSON.stringify(o))'''
js_bad = json.loads(subprocess.run(['node', '-e', JS2], cwd=D, input=json.dumps(BAD), capture_output=True, text=True, timeout=120).stdout)
for p, j in zip(BAD, js_bad):
    assert j == 'refused' and refused(lambda: R.matched_pairs(bytes(32), p)), 'non-text unit id accepted: ' + json.dumps(p)
print('ALL TESTS PASSED: 25 seeds, both engines agree')
