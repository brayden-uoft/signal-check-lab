"""Fit a small calibration layer on draft log probabilities and adapted review logits."""
import extract as collector
from extract import *
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import base64
def vec(s,z):
 x=np.asarray(s or [-10])
 return [z,float(x.mean()),float(x.std()),float(x.min()),float(x[:5].mean()),float(x[5:].mean() if len(x)>5 else x.mean()),float((x<-.5).mean())]
def run():
 rows=list(map(json.loads,open('transfer.jsonl')))
 assert len(rows)==len(list(__import__('transfer').rows()))
 if not (folder/'second.npz').exists():
  collector.records=lambda:iter(rows)
  collector.extract('second.npz')
 data=np.load(folder/'second.npz')
 a,h,norm,emb=[data[k] for k in ('a','h','norm','emb')]
 meta=json.load(open('adapter.json'))
 patch=base64.b64decode(meta['tail'])
 mats=[]
 from google.protobuf.internal.decoder import _DecodeVarint
 pos=0
 for i in range(2):
  _,pos=_DecodeVarint(patch,pos)
  n,pos=_DecodeVarint(patch,pos)
  mats.append(onnx.numpy_helper.to_array(onnx.TensorProto.FromString(patch[pos:pos+n])))
  pos+=n
 u=h+(a@mats[0])@mats[1]
 z=(u/np.sqrt((u*u).mean(1,keepdims=True)+1e-5)*norm)@(emb[0]-emb[1])/meta['temp']
 y=np.array([r['y'] for r in rows])
 tr=np.array([r['group']=='dev' for r in rows])
 te=~tr
 kind=np.array([r['kind'] for r in rows])
 v=np.array([vec(r['lp'],float(val)) for r,val in zip(rows,z)])
 sc=StandardScaler().fit(v[tr])
 clf=LogisticRegression(C=.25).fit(sc.transform(v[tr]),y[tr])
 w=clf.coef_[0]/sc.scale_
 b=float(clf.intercept_[0]-sc.mean_@w)
 p=clf.predict_proba(sc.transform(v))[:,1]
 def metrics(s):
  return dict(brier=float(np.mean((s[te]-y[te])**2)),ece=float(sum(abs((s-y)[te&(np.minimum((s*10).astype(int),9)==j)].sum()) for j in range(10))/te.sum()))
 typed=np.array([y[tr&(kind==k)].mean() for k in kind])
 delta=((typed-y)**2-(p-y)**2)[te]
 ci=np.quantile(delta[np.random.default_rng(932).integers(len(delta),size=(5000,len(delta)))].mean(1),[.025,.975])
 keep=te&(p>=.5)
 stats=dict(n=int(te.sum()),correct=int(y[te].sum()),kept=int(keep.sum()),right=int(y[keep].sum()),review=metrics(1/(1+np.exp(-z))),combined=metrics(p),constant=metrics(np.full(len(p),y[tr].mean())),family=metrics(typed),ci=ci.tolist())
 ablated=LogisticRegression(C=.25).fit(sc.transform(v[tr])[:,1:],y[tr])
 stats['tokensOnly']=metrics(ablated.predict_proba(sc.transform(v)[:,1:])[:,1])
 print(stats)
 json.dump(dict(w=w.tolist(),b=b,stats=stats),open('policy.json','w'))
 json.dump([dict(r,score=float(s),reviewLogit=float(l)) for r,s,l in zip(rows,p,z) if r['group']=='new'],open('audit.json','w'))
if __name__=='__main__':run()


