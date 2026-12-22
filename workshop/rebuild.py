"""Repeat the final mesh passes without writing to the studio or source rig."""
from pathlib import Path
import hashlib, os, subprocess, sys, time
root = Path(__file__).resolve().parents[1]
here = root/'workshop'/'finish'
out = root/'review'/'rebuild'
out.mkdir(parents=True,exist_ok=True)
os.environ['OPENBLAS_NUM_THREADS']='1'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
source = here/'bind.glb'
assert sha(source)=='b3f711cee087e91467ebe1f8a004e481ff76358db9e4fdef8c4533c95fda5ff0'
start=time.monotonic()
for script, dest in [('sculpt','body'),('morph','expressions'),('lips','Mimi')]:
    target=out/(dest+'.glb')
    t=time.monotonic()
    subprocess.run([sys.executable, script+'.py',source,target],cwd=here,check=True)
    print(script,round(time.monotonic()-t,2),'s')
    source=target
print('Total',round(time.monotonic()-start,2),'s',sha(source))
if sha(source)!=sha(root/'public'/'Mimi.glb'):
    raise SystemExit('Different binary. Check Python, NumPy/SciPy and geometry before considering promotion.')
print('Byte-identical to public/Mimi.glb')
