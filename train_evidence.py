"""Fit an evidence-conditioned output update using paired synthetic examples."""
from claims import ink
import numpy as np,json
from pathlib import Path
from sklearn.linear_model import LogisticRegression
def prompt(fact,claim):
 return f'Record: {fact}\nClaim: {claim}\nThe record supports the claim.'
def rows():
 for i in range(48):
  a,b=('startup','export') if i%2 else ('opening','saving')
  if i>=32:a,b='login','printing'
  if i%4>=2:a,b=b,a
  if i%2:
   fact=f'File p{i}.svg exists. File q{i}.svg is missing.'
   opts=[f'File {x}{i}.svg exists.' for x in 'pq']
  else:
   fact=f'The package loads on {a}, never on {b}.'
   opts=[f'The package loads on {x}.' for x in (a,b)]
  for y,c in zip([1,0],opts):yield prompt(fact,c),y
if __name__=='__main__':
 data=list(rows())
 p=Path('evidence_train.cache')
 z=list(map(json.loads,p.read_text().splitlines())) if p.exists() else []
 for q,y in data[len(z):]:
  z.append(ink(q))
  with p.open('a') as f:print(json.dumps(z[-1]),file=f)
 X=np.array(z);X-=X.mean(1,keepdims=True)
 Y=np.array([y for q,y in data])
 fit=LogisticRegression(C=.25,fit_intercept=False).fit(X[:64],Y[:64])
 w=fit.coef_[0];w-=w.mean()
 base=np.array(json.load(open('inkling_policy.json'))['delta']);base[0]+=1;base[1]-=1
 for v in [base,w]:
  s=1/(1+np.exp(-X[64:]@v))
  print('accuracy',np.mean((s>.5)==Y[64:]),'Brier',np.mean((s-Y[64:])**2))
 w[0]-=1;w[1]+=1
 Path('evidence_policy.json').write_text(json.dumps(dict(delta=w.tolist())))
