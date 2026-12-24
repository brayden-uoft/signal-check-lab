"""Leave entire facts out of probe training and selection for an additional check."""
import json,sys
import numpy as np
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
rows=[json.loads(l) for l in open('answers.jsonl')]
X=np.load(Path(sys.argv[1])/'states.npy')
target=np.array([r['y'] for r in rows])
split=np.array([r['split'] for r in rows])
kind=np.array([r['kind'] for r in rows])
keys=[r['truth'] if r['kind']!='number' else r['q'].split(' the ',1)[-1] for r in rows]
folds={}
for k in sorted(set(kind)):
 for i,key in enumerate(sorted({keys[j] for j in range(len(rows)) if kind[j]==k})):
  folds[key]=i%4
fold=np.array([folds[k] for k in keys])
pred=np.zeros(len(rows))
base=pred.copy()
typed=pred.copy()
for f in range(4):
 tr=(fold!=f)&(split==0)
 cal=(fold!=f)&(split==1)
 te=(fold==f)&(split==2)
 Z=StandardScaler().fit(X[tr]).transform(X)
 models=[LogisticRegression(C=c,max_iter=1000).fit(Z[tr],target[tr]) for c in [.0001,.0003,.001,.003,.01,.03,.1,.3,1]]
 model=min(models,key=lambda m:np.mean((m.predict_proba(Z[cal])[:,1]-target[cal])**2))
 pred[te]=model.predict_proba(Z[te])[:,1]
 base[te]=target[tr].mean()
 for k in set(kind):typed[te&(kind==k)]=target[tr&(kind==k)].mean()
for k in ['all','unit','term','number']:
 mask=split==2
 if k!='all':mask&=kind==k
 print(k,int(mask.sum()),'Brier hidden, constant, by type:',*[round(float(np.mean((s[mask]-target[mask])**2)),5) for s in [pred,base,typed]])

# Select regularization by holding complete facts out inside each training fold.
grid=[.00001,.00003,.0001,.0003,.001,.003,.01,.03,.1,.3,1]
def choose(excluded):
 errors=np.zeros(len(grid))
 for j in range(4):
  if j==excluded:continue
  train=(fold!=j)&(fold!=excluded)&(split==0)
  valid=(fold==j)&(split==1)
  z=StandardScaler().fit(X[train]).transform(X)
  for idx,c in enumerate(grid):
   probs=LogisticRegression(C=c,max_iter=1000).fit(z[train],target[train]).predict_proba(z[valid])[:,1]
   errors[idx]+=np.sum((probs-target[valid])**2)
 return grid[errors.argmin()]
for f in range(4):
 c=choose(f)
 train=(fold!=f)&(split==0)
 test=(fold==f)&(split==2)
 z=StandardScaler().fit(X[train]).transform(X)
 pred[test]=LogisticRegression(C=c,max_iter=1000).fit(z[train],target[train]).predict_proba(z[test])[:,1]
 print('Nested fold',f,'C',c)
mask=split==2
print('Nested Brier',np.mean((pred[mask]-target[mask])**2),'full C',choose(-1))
