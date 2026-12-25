"""Train rank-4 LoRA on SmolLM2 block 29 down_proj via cached frozen activations."""
from extract import *
import torch as t
import torch.nn.functional as F
import base64
t.manual_seed(74)
t.set_num_threads(4)
rows=list(records())
X=np.load(folder/'features.npz')
a,h,norm,emb=[t.tensor(X[k],dtype=t.float32) for k in ('a','h','norm','emb')]
tr,cal,te=[t.tensor([r['group']==s for r in rows]) for s in ['train','cal','test']]
y=t.tensor([r['y'] for r in rows],dtype=t.float32)
A=t.nn.Parameter(t.randn(a.shape[1],4)*.01)
B=t.nn.Parameter(t.zeros(4,576))
def logits(mask):
 x=h[mask]+(a[mask]@A)@B
 out=x*t.rsqrt(x.square().mean(1,keepdim=True)+1e-5)*norm
 return out@(emb[0]-emb[1])
opt=t.optim.AdamW([A,B],lr=.004,weight_decay=.1)
best=None
raw=logits(te).detach().sigmoid()
for step in range(1,161):
 opt.zero_grad()
 loss=F.binary_cross_entropy_with_logits(logits(tr),y[tr])
 loss.backward()
 opt.step()
 if step%5==0:
  with t.no_grad():
   for temp in [.5,1,1.5,2,3,5]:
    err=((logits(cal)/temp).sigmoid()-y[cal]).square().mean().item()
    if best is None or err<best[0]:best=(err,step,temp,A.clone(),B.clone())
_,step,temp,A,B=best
score=(logits(te)/temp).sigmoid()
def report(p):
 yy=y[te]
 return dict(brier=(p-yy).square().mean().item(),ece=sum(abs((p-yy)[(p*10).long().clamp(max=9)==i].sum().item()) for i in range(10))/len(p))
def baseline(mask):
 by={k:y[t.tensor([r['kind']==k for r in rows])&mask].mean() for k in ['unit','acronym','number']}
 return t.stack([by[r['kind']] for r in rows if r['group']=='test'])
typed=baseline(tr)
delta=((typed-y[te]).square()-(score-y[te]).square()).numpy()
ix=np.random.default_rng(31).integers(len(delta),size=(5000,len(delta)))
stats=dict(n=int(te.sum()),correct=int(y[te].sum()),kept=int((score>=.5).sum()),right=int(y[te][score>=.5].sum()),step=step,temp=temp,adapter=report(score),untuned=report(raw),constant=report(y[tr].mean().expand_as(score)),family=report(typed),calFamily=report(baseline(cal)),ci=np.quantile(delta[ix].mean(1),[.025,.975]).tolist())
print(stats)
test=[dict(r,score=float(p),typeRate=float(q)) for r,p,q in zip([r for r in rows if r['group']=='test'],score,typed)]
json.dump(dict(stats=stats,test=test),open('evaluation.json','w'))
# Insert trained low-rank factors into the original quantized ONNX graph before final RMSNorm.
raw=(folder/'model_q4.onnx').read_bytes()
m=onnx.load_model_from_string(raw)
g=m.graph
node=g.node[-2]
def field(k,proto):
 s=proto.SerializeToString()
 return var(k*8+2)+var(len(s))+s
old=field(1,node)
offset=raw.index(old)
down=node.input[1]
node.input[1]='review_down'
ops=[('MatMul',[g.node[-3].input[0],'review_A'],'review_low'),('MatMul',['review_low','review_B'],'review_delta'),('Mul',['review_delta','review_on'],'review_scaled'),('Add',[down,'review_scaled'],'review_down')]
insert=b''.join(field(1,onnx.helper.make_node(op,args,[out],name=out)) for op,args,out in ops)+field(1,node)
tail=field(5,onnx.numpy_helper.from_array(A.numpy(),'review_A'))+field(5,onnx.numpy_helper.from_array(B.numpy(),'review_B'))+field(11,onnx.helper.make_tensor_value_info('review_on',1,[1]))
meta=json.load(open('graph.json'))
start,end=meta['start'],meta['end']
prefix=raw[:start-4]+var(end-start+len(insert)-len(old)+len(tail))
assert len(prefix)==start
encode=lambda b:base64.b64encode(b).decode()
json.dump(dict(system=system,start=start,end=end,temp=temp,prefix=encode(prefix),insert=encode(insert),tail=encode(tail),offset=offset,skip=len(old)),open('adapter.json','w'))
# Check actual ONNX output against the offline computation.
patched=prefix+raw[start:offset]+insert+raw[offset+len(old):end]+tail+raw[end:]
opt=ort.SessionOptions()
opt.intra_op_num_threads=4
sess=ort.InferenceSession(patched,opt,providers=['CPUExecutionProvider'])
tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
for r in [min(test,key=lambda x:x['score']),max(test,key=lambda x:x['score'])]:
 ids=tok.encode(review(r['q'],r['text'])).ids
 feeds=[np.array([ids],np.int64),np.ones((1,len(ids)),np.int64),np.arange(len(ids),dtype=np.int64)[None]]+[np.empty((1,3,0,64),np.float32)]*60+[np.ones(1,np.float32)]
 l=sess.run(['logits'],dict(zip([v.name for v in sess.get_inputs()],feeds)))[0][0,-1]
 sc=1/(1+np.exp((l[2838]-l[9230])/temp))
 print('ONNX vs torch',sc,r['score'])
 assert abs(sc-r['score'])<.01
