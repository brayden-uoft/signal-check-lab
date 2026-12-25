"""Prospective claim-verification comparison. No labels sent to either model."""
import random,json,requests,sys,math,time
from pathlib import Path
TOK=[' True',' False',' Yes',' No',' Correct',' Unknown',' Maybe',' ?',' It',' The',' I']
IDS=[151663,152486,155156,150166,167508,187968,168362,196974,150129,149917,149904]
def prompt(q):return q+'\nTrue or false? Answer:'
def dataset():
 rng=random.Random(392821)
 out=[]
 for k,name in enumerate(['power','voltage','frequency','length','energy','charge','series','cycles']):
  pool=list(range(2,1000));rng.shuffle(pool)
  for stage,n in [('train',30),('cal',10),('test',80)]:
   labels=[0,1]*(n//2);rng.shuffle(labels)
   for i,y in enumerate(labels):
    a=pool.pop();b=rng.randint(2,25)
    left,right,u,wrong=[
     (f'{a} V at {b} A',a*b,'W','Hz'),
     (f'{a} ohms at {b} A',a*b,'V','kg'),
     (f'{a} kHz',1000*a,'Hz','A'),
     (f'{a} cm',a*10,'mm','W'),
     (f'{a} W for {b} s',a*b,'J','V'),
     (f'{a} A for {b} s',a*b,'C','Hz'),
     (f'{a} and {b} ohms in series',a+b,'ohms','J'),
     (f'{a} Hz for {b} s',a*b,'cycles','volts')][k]
    v=right
    if not y:
     if i%3==0:u=wrong
     elif i%3==1:v=right*10
     else:v=right+rng.choice([1,2,3,5])
    text=[f'{left} gives {v} {u}.',f'{left} yields {v} {u}.',f'{left} corresponds to {v} {u}.'][['train','cal','test'].index(stage)]
    out.append(dict(q=text,kind=name,split=stage,y=y))
 rng.shuffle(out)
 return sorted(out,key=lambda r:['train','cal','test'].index(r['split']))
def ink(q):
 r=requests.post('http://127.0.0.1:8670/completion',json=dict(prompt=prompt(q),n_predict=1,n_probs=16,temperature=1,top_k=0,top_p=1,min_p=0,repeat_penalty=1,post_sampling_probs=True,logit_bias=[[k,60] for k in IDS],cache_prompt=False),timeout=150)
 r.raise_for_status()
 probs={v['id']:v['prob'] for v in r.json()['completion_probabilities'][0]['top_probs']}
 if not all(i in probs for i in IDS):raise ValueError('missing verdict logit')
 return [math.log(max(1e-35,probs[i])) for i in IDS]
if __name__=='__main__':
 rows=dataset()
 assert len({r['q'] for r in rows})==960
 p=Path('inkling_runs.jsonl')
 cached=list(map(json.loads,p.read_text().splitlines())) if p.exists() else []
 for r,c in zip(rows,cached):assert r['q']==c['q']
 with p.open('a') as f:
  for i,r in enumerate(rows[len(cached):],len(cached)):
   for j in range(4):
    try:
     z=ink(r['q']);break
    except Exception:
     if j==3:raise
     time.sleep(3)
   print(json.dumps(dict(r,z=z)),file=f,flush=True)
   if i%50==0:print(i,time.ctime(),flush=True)
