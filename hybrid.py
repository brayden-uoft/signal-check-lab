import math
import torch as t, random,json,sys
from transformers import AutoTokenizer,AutoModelForCausalLM
t.manual_seed(4)
t.set_num_threads(4)
rng=random.Random(31)
src=sys.argv[1] if len(sys.argv)>1 else "EleutherAI/pythia-14m"
tok=AutoTokenizer.from_pretrained(src)
tok.pad_token=tok.eos_token
m=AutoModelForCausalLM.from_pretrained(src).eval()
ids=[tok.encode(x)[0] for x in [" No"," Yes"]]
rows=[]
numeric=[]
for split,(n,verbs) in enumerate([(800,['Is','Check whether','Determine if','Tell me if']),(200,['Decide whether']),(300,['Please check if','Is it true that'])]):
 for i in range(n):
  if split==2 and i==0:rng=random.Random(6975)
  a,b=rng.randint(1,100),rng.randint(1,40)
  topic,value,unit,desc=[
   ('Voltage',a*b,'V',f'{a} A through {b} ohms'),
   ('Power',a*b,'W',f'{a} V at {b} A'),
   ('Delay',a*b**.5/299.792458,'ns',f'{a} mm trace with effective permittivity {b}'),
   ('Period',1000/a,'ns',f'{a} MHz clock')][i%4]
  threshold=round(value*rng.uniform(.4,1.6),5)
  op=rng.choice(['above','below'])
  q=f'{rng.choice(verbs)} the {topic.lower()} for a {desc} is {op} {threshold} {unit}? Yes or No:'
  # Only raw prompt numbers, topic and comparison direction. No formula output.
  f=[0.]*16
  f[4*(i%4):4*(i%4)+4]=[(-1 if op=='above' else 1)*v for v in [1,math.log(a),math.log(b) if i%4!=3 else 0,math.log(threshold)]]
  numeric.append(f)
  rows.append(dict(q=q,topic=topic,value=value,unit=unit,truth=int(value>threshold if op=='above' else value<threshold)))
features=[]
with t.no_grad():
 for i in range(0,len(rows),32):
  x=tok([r['q'] for r in rows[i:i+32]],padding=True,return_tensors='pt')
  h=m.gpt_neox(**x,use_cache=False).last_hidden_state
  features.append(h[t.arange(len(h)),x.attention_mask.sum(1)-1])
H=t.cat(features)
p=(H@m.embed_out.weight[ids].T).softmax(1).detach()
y=(p.argmax(1)==t.tensor([r['truth'] for r in rows])).float()
H=H.detach()
X=(H-H[:800].mean(0))/H[:800].std(0).clamp_min(.0001)
N=t.tensor(numeric)*(2*p.argmax(1)[:,None]-1)
def fit(A):
 head=t.nn.Linear(A.shape[1],1)
 opt=t.optim.LBFGS(head.parameters(),max_iter=400,line_search_fn='strong_wolfe')
 def closure():
  opt.zero_grad()
  loss=t.nn.functional.binary_cross_entropy_with_logits(head(A[:800]).flatten(),y[:800])+.0001*head.weight.square().sum()
  loss.backward()
  return loss
 opt.step(closure)
 z=head(A).detach().flatten()
 temps=t.linspace(.1,8,159)
 temp=temps[((z[800:1000,None]/temps).sigmoid()-y[800:1000,None]).square().mean(0).argmin()]
 return head,temp,(z/temp).sigmoid()
head,temp,score=fit(t.cat([X*.02,N],1))
_,_,num=fit(N)
_,_,hidden=fit(X)
def report(s):
 s=s[1000:]
 target=y[1000:]
 bins=[]
 for i in range(10):
  mask=(s*10).long().clamp(max=9)==i
  if mask.any():bins.append([int(mask.sum()),float(s[mask].mean()),float(target[mask].mean())])
 return dict(brier=float((s-target).square().mean()),ece=sum(n*abs(a-b) for n,a,b in bins)/300,bins=bins,coverage=[float(target[s.argsort(descending=True)[:k]].mean()) for k in [75,150,225,300]])
metrics=dict(head=report(score),numeric=report(num),hidden=report(hidden),token=report(p.max(1).values),constant=report(y[:800].mean().expand_as(y)))
for i in range(1000,1300):
 rows[i].update(h=t.cat([X[i]*.02,N[i]]).tolist(),pred=int(p[i].argmax()),prob=float(p[i].max()),score=float(score[i]))
json.dump(dict(mean=H[:800].mean(0).tolist(),std=H[:800].std(0).clamp_min(.0001).tolist(),metrics=metrics,w=head.weight.flatten().tolist(),bias=head.bias.item(),temp=temp.item(),items=rows[1000:]),open('hybrid.json','w'))
for k,v in metrics.items():print(k,v["brier"],v["ece"],v["coverage"])

