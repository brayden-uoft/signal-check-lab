"""Fit restricted output-layer updates and estimate correctness without category or numerical inputs."""
from claims import dataset
import json,sys,itertools
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
def fit(z,t,c):
 # Fit a rank-one change to the True/False vocabulary rows. Centering cancels
 # the common log normalizer of the measured forced token probabilities.
 X=z-z.mean(axis=1,keepdims=True)
 gap=z[:,0]-z[:,1]
 def objective(w):
  l=gap+X@w
  return np.sum(np.logaddexp(0,l)-t*l)+w@w/(2*c),X.T@(expit(l)-t)+w/c
 w=minimize(objective,np.zeros(z.shape[1]),jac=True,method='BFGS').x
 return w-w.mean()
def features(z,w):
 g=z[:,0]-z[:,1]
 d=g+z@w
 return np.column_stack([g,abs(g),np.sign(g)*d,expit(abs(g)),expit(np.sign(g)*d),z[:,:2].max(1),z[:,2]-z[:,3],abs(z[:,2]-z[:,3]),z[:,4]-z[:,5],z[:,6:8].max(1),z[:,8:].max(1)])
def train(name):
 rows=list(map(json.loads,open(name+'_runs.jsonl')))
 assert len(rows)>=320
 assert all(all(c[k]==v for k,v in row.items()) for row,c in zip(dataset(),rows))
 z=np.array([r['z'] for r in rows])
 t=np.array([r['y'] for r in rows])
 kind=np.array([r['kind'] for r in rows])
 hit=((z[:,0]>z[:,1])==t).astype(float)
 tr=np.arange(240);cal=np.arange(240,320)
 options=[fit(z[tr],t[tr],c) for c in [.001,.01,.1,1,10]]
 def margin(w):return z[:,0]-z[:,1]+z@w
 def loss(a,b):return np.square(a-b).mean()
 w=min(options,key=lambda w:loss(expit(margin(w)[cal]),t[cal]))
 x=features(z,w)
 models=[make_pipeline(StandardScaler(),LogisticRegression(C=c,max_iter=500)).fit(x[tr],hit[tr]) for c in [.001,.01,.05,.2,1]]
 m=min(models,key=lambda m:loss(m.predict_proba(x[cal])[:,1],hit[cal]))
 coef=m[1].coef_[0]/m[0].scale_
 obj=dict(delta=w.tolist(),coef=coef.tolist(),bias=float(m[1].intercept_[0]-coef@m[0].mean_))
 Path(name+'_policy.json').write_text(json.dumps(obj))
 if len(rows)!=960:return
 test=np.arange(320,960)
 forecast=expit(x@coef+obj['bias'])
 def baseline(idx):return np.array([hit[idx][kind[idx]==k].mean() for k in kind])
 bench=baseline(tr)
 y=hit[test];p=forecast[test]
 def stats(a):
  s=a[test]
  return dict(brier=float(loss(s,y)),ece=float(sum(abs((s-y)[np.minimum((10*s).astype(int),9)==i].sum()) for i in range(10))/len(y)))
 d=(bench[test]-y)**2-(p-y)**2
 rng=np.random.default_rng(59412)
 def perm(v):
  count=0
  for _ in range(100):
   count+=int((abs(((2*rng.integers(2,size=(1000,len(v)),dtype=np.int8)-1)*v).mean(1))>=abs(v.mean())-1e-14).sum())
  return (count+1)/100001
 groups={k:float(d[kind[test]==k].mean()) for k in sorted(set(kind))}
 family=np.array(list(groups.values()))
 familyP=np.mean([abs((family*s).mean())>=abs(family.mean())-1e-14 for s in itertools.product([-1,1],repeat=8)])
 ci=np.quantile(d[rng.integers(len(d),size=(10000,len(d)))].mean(1),[.025,.975])
 top=np.argsort(-p)
 return dict(rawAccuracy=float(y.mean()),adaptedAccuracy=float(((margin(w)[test]>0)==t[test]).mean()),results=stats(forecast),baseline=stats(bench),calBaseline=stats(baseline(cal)),pooledBaseline=stats(baseline(np.arange(320))),rawMargin=stats(expit(abs(z[:,0]-z[:,1]))),improvement=float(d.mean()),ci=ci.tolist(),p=perm(d),familyP=float(familyP),familyGains=groups,coverage=[float(y[top[:k]].mean()) for k in [160,320,480,640]])
if __name__=='__main__':
 if len(sys.argv)>1:
  train(sys.argv[1])
 else:
  results={k:train(k) for k in ['inkling','smol']}
  small,large=sorted(results.values(),key=lambda x:x['p'])
  small['holm']=min(1,2*small['p'])
  large['holm']=max(large['p'],small['holm'])
  Path('paired.json').write_text(json.dumps(results,indent=2))
  print(json.dumps(results,indent=2))
