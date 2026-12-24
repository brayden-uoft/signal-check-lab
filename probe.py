"""Collect real greedy answers and fit a correctness readout on hidden states only."""
from backbone import *
import random,re,time
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss
units='resistance:ohm|voltage:volt|electric current:ampere|power:watt|frequency:hertz|energy:joule|electric charge:coulomb|capacitance:farad|inductance:henry|force:newton|pressure:pascal|length:metre|time:second|mass:kilogram|temperature:kelvin|magnetic flux:weber|conductance:siemens|magnetic flux density:tesla|luminous intensity:candela|radioactive activity:becquerel|absorbed dose:gray|illuminance:lux|luminous flux:lumen|plane angle:radian'
terms='PCB:printed circuit board|PWM:pulse width modulation|ADC:analog to digital converter|DAC:digital to analog converter|CPU:central processing unit|RAM:random access memory|ROM:read only memory|LED:light emitting diode|USB:universal serial bus|AC:alternating current|DC:direct current|IC:integrated circuit|RF:radio frequency|EMI:electromagnetic interference|ESD:electrostatic discharge|DSP:digital signal processing|VLSI:very large scale integration|UART:universal asynchronous receiver transmitter|SPI:serial peripheral interface|FPGA:field programmable gate array|MOSFET:metal oxide semiconductor field effect transistor|TTL:transistor transistor logic|BJT:bipolar junction transistor|PLL:phase locked loop'
def examples():
 rng=random.Random(972)
 for split,starts in enumerate([['What is','Tell me','Give me','State'],['Please provide','Can you name'],['Identify','Could you tell me']]):
  rows=[]
  for kind,items in enumerate([units,terms]):
   for item in items.split('|'):
    key,truth=item.split(':')
    for pre in starts:
     q=pre+(' the SI unit of ' if not kind else ' the full form of ')+key+'?'
     rows.append((q,truth,'unit' if not kind else 'term'))
  for i in range(48*len(starts)):
   a,b=rng.randint(2,99),rng.randint(2,49)
   desc=[f'power in watts at {a} V and {b} A',f'voltage in volts across {a} ohms at {b} A'][i%2]
   rows.append((rng.choice(starts)+' the '+desc+'? Answer with just the number.',str(a*b),'number'))
  yield from ((split,*row) for row in rows)
def grade(text,truth,kind):
 if kind=='number':
  m=re.search(r'-?\d+(?:\.\d+)?',text.replace(',',''))
  return int(bool(m) and float(m[0])==int(truth))
 clean=re.sub('[^a-z]+',' ',text.lower()).replace('met er','meter').replace('meter','metre').replace('analogue','analog')
 return int(bool(re.search(r'\b'+truth+r's?\b',clean)))
def batch(sess,tok,rows):
 ids=np.array([tok.encode(prompt(q)).ids for _,q,_,_ in rows],np.int64)
 b=len(ids)
 kv=[np.empty((b,3,0,64),dtype='float32')]*60
 answers=[[] for _ in rows]
 for step in range(16):
  past=kv[0].shape[2]
  total=past+ids.shape[1]
  inputs=[ids,np.ones((b,total),np.int64),np.tile(np.arange(past,total,dtype=np.int64),(b,1))]+kv
  logits,*kv,h=sess.run(None,dict(zip([i.name for i in sess.get_inputs()],inputs)))
  if step==0:states=h[:,-1].copy()
  ids=logits[:,-1].argmax(1).astype(np.int64)[:,None]
  del logits
  for seq,x,row in zip(answers,ids[:,0],rows):
   if 2 not in seq and (row[-1]!='number' or step<8):seq.append(int(x))
  if all(2 in seq or row[-1]=='number' and step>=7 for seq,row in zip(answers,rows)):break
 return states,[tok.decode(seq) for seq in answers]
def collect():
 sess,tok=load()
 groups={}
 for row in examples():groups.setdefault(len(tok.encode(prompt(row[1])).ids),[]).append(row)
 start=time.time()
 states=[]
 with open('answers.jsonl','w') as f:
  for group in groups.values():
   for j in range(0,len(group),12):
    rows=group[j:j+12]
    H,texts=batch(sess,tok,rows)
    for (split,q,truth,kind),h,text in zip(rows,H,texts):
     states.append(h)
     print(json.dumps(dict(split=split,q=q,truth=truth,kind=kind,text=text,y=grade(text,truth,kind))),file=f,flush=True)
    np.save(folder/'states.npy',states)
    print(len(states),time.time()-start,flush=True)
if __name__=='__main__':collect()

