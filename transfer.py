"""Second experiment. First study becomes development data, new questions stay sealed."""
from probe import *
from collections import defaultdict
from scipy.special import logsumexp
new_terms='''GND:ground|EMC:electromagnetic compatibility|NTC:negative temperature coefficient|PTC:positive temperature coefficient|MOS:metal oxide semiconductor|DIP:dual in line package|SMD:surface mount device|LDR:light dependent resistor|VNA:vector network analyzer/vector network analyser|DMM:digital multimeter|PFC:power factor correction|TFT:thin film transistor|SOI:silicon on insulator|OLED:organic light emitting diode|NFC:near field communication|GSM:global system for mobile communications|LTE:long term evolution|DVD:digital versatile disc/digital video disc|OS:operating system|BIOS:basic input output system|APU:accelerated processing unit|PC:personal computer|MAC:media access control|VPN:virtual private network|SQL:structured query language|API:application programming interface|SSH:secure shell|URL:uniform resource locator|WWW:world wide web|XML:extensible markup language|AI:artificial intelligence|ML:machine learning|ANN:artificial neural network|DCT:discrete cosine transform|DUT:device under test|TRIAC:triode for alternating current|SCR:silicon controlled rectifier|PAM:pulse amplitude modulation|BPSK:binary phase shift keying|QAM:quadrature amplitude modulation|BER:bit error rate|FSK:frequency shift keying'''
new_units='''path length:metre|electrical energy:joule|magnetic permeance:henry|surface tension:newton per metre/newtons per metre|ambient thermodynamic temperature:kelvin|compressive stress:pascal|radio carrier frequency:hertz|propagation delay:second|electrical admittance:siemens|potential difference:volt|motor torque:newton metre|battery current:ampere|dissipated power:watt|electric flux:volt metre|magnetomotive force:ampere|angular acceleration:radian per second squared/radians per second squared|apparent weight:newton|charge density:coulomb per cubic metre/coulombs per cubic metre|electrical resistivity:ohm metre|heat capacity:joule per kelvin/joules per kelvin|electrical conductivity:siemens per metre|fluid flow rate by volume:cubic metre per second/cubic metres per second|speed of sound:metre per second/metres per second|linear momentum:kilogram metre per second|moment of inertia:kilogram metre squared/kilogram square metre|magnetic field strength:ampere per metre/amperes per metre|relative phase angle:radian|illuminating luminous flux:lumen|plane wave irradiance:watt per square metre/watts per square metre|leakage inductance:henry|gate capacitance:farad|stored electric charge:coulomb|kinematic viscosity:square metre per second/square metres per second|optical wavelength:metre|shear modulus:pascal|mechanical strain:dimensionless/one|capacitance per unit length:farad per metre/farads per metre|thermal conductivity:watt per metre kelvin/watts per metre kelvin|electric permittivity:farad per metre/farads per metre|magnetic permeability:henry per metre/henries per metre|radiation equivalent dose:sievert|ionizing radiation absorbed dose:gray|energy density:joule per cubic metre/joules per cubic metre'''
def rows():
 for r in map(json.loads,open('unseen.jsonl')):
  yield ('dev',r['q'],r['truth'],r['kind'])
 for item in new_terms.split('|'):
  key,ref=item.split(':')
  yield ('new',f'What does {key} mean in computing or electronics?',ref,'acronym')
 for item in new_units.split('|'):
  key,ref=item.split(':')
  yield ('new',f'Name the SI unit for {key}.',ref,'unit')
 for i in range(42):
  yield ('new',f'Find the voltage in volts for {i+72} ohms carrying {i+18} A. Output one number.',str((i+72)*(i+18)),'number')
def collect():
 sess,tok=load()
 groups=defaultdict(list)
 for row in rows():groups[len(tok.encode(prompt(row[1])).ids)].append(row)
 with open('transfer.jsonl','w') as f:
  for group in groups.values():
   for j in range(0,len(group),12):
    sub=group[j:j+12]
    texts,lp=trace(sess,tok,sub)
    for (split,q,truth,k),text,s in zip(sub,texts,lp):
     y=max(grade(text,a,k) for a in truth.split('/'))
     print(json.dumps(dict(group=split,q=q,truth=truth,kind=k,text=text,y=y,lp=s)),file=f,flush=True)

def trace(sess,tok,rows):
 ids=np.array([tok.encode(prompt(q)).ids for _,q,_,_ in rows],np.int64)
 b=len(ids)
 kv=[np.empty((b,3,0,64),dtype='float32')]*60
 answers=[[] for _ in rows]
 lp=[[] for _ in rows]
 for step in range(16):
  past=kv[0].shape[2]
  total=past+ids.shape[1]
  inputs=[ids,np.ones((b,total),np.int64),np.tile(np.arange(past,total,dtype=np.int64),(b,1))]+kv
  logits,*kv,h=sess.run(None,dict(zip([i.name for i in sess.get_inputs()],inputs)))
  if step==0:states=h[:,-1].copy()
  ids=logits[:,-1].argmax(1).astype(np.int64)[:,None]
  for i,l in enumerate(logits[:,-1]):
   if 2 not in answers[i] and ids[i,0]!=2:lp[i].append(float(l.max()-logsumexp(l)))
  del logits
  for seq,x,row in zip(answers,ids[:,0],rows):
   if 2 not in seq:seq.append(int(x))
  if all(2 in seq for seq,row in zip(answers,rows)):break
 return [tok.decode(seq) for seq in answers],lp

if __name__=='__main__':collect()
