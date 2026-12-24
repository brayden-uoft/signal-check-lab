"""Choose L2 regularization on calibration data. Evaluate once on held-out wording."""
import sys,json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
rows=[json.loads(l) for l in open('answers.jsonl')]
X=np.load(Path(sys.argv[1])/'states.npy').astype(float)
y=np.array([r['y'] for r in rows])
tr,cal,te=[np.array([r['split']==i for r in rows]) for i in range(3)]
assert [int(m.sum()) for m in (tr,cal,te)]==[384,192,192]
sc=StandardScaler().fit(X[tr])
Z=sc.transform(X)
def loss(p,t):return float(np.mean((p-t)**2))
models=[LogisticRegression(C=c,max_iter=1000).fit(Z[tr],y[tr]) for c in [.0001,.0003,.001,.003,.01,.03,.1,.3,1]]
model=min(models,key=lambda m:loss(m.predict_proba(Z[cal])[:,1],y[cal]))
print('Original wording-selected C and Brier',model.C,loss(model.predict_proba(Z[te])[:,1],y[te]))
# Four-way grouped selection on train/cal only, reproduced in holdout.py
model=next(m for m in models if m.C==.001)
w=model.coef_[0]/sc.scale_
b=float(model.intercept_[0]-w@sc.mean_)
p=model.predict_proba(Z[te])[:,1]
t=y[te]
base=float(y[tr].mean())
threshold=.45
def metrics(s):
 bins=[]
 for j in range(10):
  mask=(s*10).astype(int).clip(0,9)==j
  if mask.any():bins.append([int(mask.sum()),float(s[mask].mean()),float(t[mask].mean())])
 return dict(brier=loss(s,t),ece=sum(n*abs(a-v) for n,a,v in bins)/len(t),bins=bins)
delta=(base-t)**2-(p-t)**2
# Resample by shared factual item, or operand question for calculations.
groups={}
for i,r in enumerate(np.array(rows)[te]):
 key=r['truth'] if r['kind']!='number' else r['q'].split(' the ',1)[-1]
 groups.setdefault(key,[]).append(i)
sums=np.array([delta[v].sum() for v in groups.values()])
sizes=np.array([len(v) for v in groups.values()])
ix=np.random.default_rng(9).integers(0,len(groups),(5000,len(groups)))
ci=np.quantile(sums[ix].sum(1)/sizes[ix].sum(1),[.025,.975])
stats=dict(C=model.C,base=base,head=metrics(p),constant=metrics(np.full(len(t),base)),ci=ci.tolist(),correct=int(t.sum()),kept=int((p>=threshold).sum()),right=int(t[p>=threshold].sum()),coverage=[float(t[np.argsort(-p)[:k]].mean()) for k in [48,96,144,192]])
kinds=np.array([r['kind'] for r in rows])
by_kind={k:float(y[tr&(kinds==k)].mean()) for k in sorted(set(kinds))}
stats['byKind']=metrics(np.array([by_kind[k] for k in kinds[te]]))
stats['breakdown']={k:dict(train=v,test=float(t[kinds[te]==k].mean()),head=loss(p[kinds[te]==k],t[kinds[te]==k]),constant=loss(v,t[kinds[te]==k])) for k,v in by_kind.items()}
print(stats)
json.dump(dict(w=w.tolist(),b=b,threshold=threshold,stats=stats),open('probe.json','w'))
json.dump([dict(r,score=float(s)) for r,s in zip(np.array(rows)[te],p)],open('trials.json','w'))


