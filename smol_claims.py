from claims import *
from backbone import load
import numpy as np
from collections import defaultdict
sess,tok=load()
groups=defaultdict(list)
rows=dataset()
ids=[tok.encode(t).ids[0] for t in TOK]
assert all(len(tok.encode(t).ids)==1 for t in TOK)
for i,r in enumerate(rows):
 t=tok.encode(prompt(r['q'])).ids
 groups[len(t)].append((i,t))
for n,group in groups.items():
 for j in range(0,len(group),16):
  idx,tokens=zip(*group[j:j+16])
  b=len(idx)
  args=[np.array(tokens,np.int64),np.ones((b,n),np.int64),np.tile(np.arange(n,dtype=np.int64),(b,1))]+[np.empty((b,3,0,64),np.float32)]*60
  z=sess.run(['logits'],dict(zip([v.name for v in sess.get_inputs()],args)))[0][:,-1,ids]
  for i,l in zip(idx,z):
   rows[i]['z']=(l-np.logaddexp.reduce(l)).tolist()
 print(n,len(group),flush=True)
with open('smol_runs.jsonl','w') as f:
 for r in rows:print(json.dumps(r),file=f)
