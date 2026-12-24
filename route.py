"""Train a compact two-head neural network for browser inference."""
import json,random,re
import numpy as np
import torch as t
t.manual_seed(15)
t.set_num_threads(3)
concepts={
'delay':('propagation delay|PCB trace delay|signal flight time|PCB delay|trace length delay|time of flight|delay','Propagation delay is the time a signal takes to travel between two points. For a uniform PCB line, doubling the length doubles the one-way delay at fixed effective permittivity.'),
'power':('power|electrical power|DC power|power consumption|wattage|power draw','Electrical power is the rate of energy transfer. At steady DC, watts equal volts times amps.'),
'voltage':('voltage|voltage drop|potential difference|resistor voltage|DC voltage','Voltage is energy per unit charge between two points. Across an ohmic resistor V = IR.'),
'current':('current|current draw|amperage|electric current','Current is charge flow per unit time. One ampere is one coulomb per second.'),
'resistance':('resistance|resistor value|electrical resistance','Resistance describes opposition to current. An ohmic element has R = V/I at fixed temperature.'),
'period':('period|clock period|cycle time|oscillation period|period of a clock','Period is the duration of one repeating cycle. T = 1/f.'),
'frequency':('frequency|clock frequency|clock rate|oscillation frequency','Frequency counts cycles per second. One hertz means one cycle per second.'),
'tau':('RC time constant|time constant|RC constant|tau','An RC time constant is the time for a first-order step response to cover about 63.2% of the change. τ = RC.'),
'cutoff':('RC cutoff frequency|cutoff|corner frequency|low pass cutoff|3 dB frequency','At the cutoff of an ideal first-order RC low-pass, voltage magnitude is 1/√2 of the passband value, about −3 dB.'),
'ohm':("Ohm’s law|ohms law|ohm law",'Ohm’s law gives V = IR for an ohmic element. At fixed resistance, doubling voltage doubles current.'),
'impedance':('impedance|characteristic impedance|transmission line impedance','Impedance is the ratio of voltage to current in sinusoidal steady state and includes phase. A line’s characteristic impedance relates voltage and current in a traveling wave.'),
'decouple':('decoupling capacitor|bypass capacitor|decoupling|bypass capacitors','A decoupling capacitor supplies transient current near a load. Short connections reduce loop inductance and help keep the local supply steady.'),
'alias':('aliasing|sampling theorem|Nyquist theorem|Nyquist rate','Aliasing makes different frequencies produce identical samples. For a baseband signal limited to B Hz, sample above 2B and filter out higher frequencies before sampling.'),
'cap':('capacitance|capacitor|capacitors','Capacitance relates stored charge to voltage, C = Q/V for a linear capacitor. A capacitor draws current when its voltage changes.'),
'ind':('inductor|inductance|inductors','An inductor stores magnetic energy. In the ideal linear model its voltage is L times the rate of change of current.'),
'pwm':('PWM|pulse width modulation|duty cycle','PWM switches between levels. Duty cycle is the fraction of each period spent high. A 25% duty cycle spends a quarter of the cycle high.'),
'ground':('ground loop|ground loops','A ground loop gives return current multiple paths. Voltage differences along those paths can couple unwanted noise into a signal.'),
'pull':('pull up resistor|pull down resistor|pullup resistor','A pull resistor gives a high-impedance input a default logic level. A pull-up connects to the positive rail and a pull-down to ground.')}
samples=['100 mm εeff 3.6','12 V 2 A','3 A 10 ohms','5 V 1 kohm','9 V 2 A','25 MHz','40 ns','10 kohm 100 nF','10 kohm 100 nF']
actions=['KNOW','CALC','RETRIEVE','ABSTAIN']
topics=list(concepts)+['other']
data=[]
def add(q,k,a):data.append((q,topics.index(k),actions.index(a)))
for i,(k,(names,_)) in enumerate(concepts.items()):
 for name in names.split('|'):
  for pre in ['explain','what is','define','what does','how does','why do we use','teach me about','what are','what is a','explain how','what is meant by','how do','describe','']:
   add(pre+' '+name,k,'KNOW')
  for pre in ['calculate','find my','how much','what is my','compute the','give me the','what is the','estimate','solve for','work out','determine','I need the','how long is the','what would be the']:
   if i<len(samples):
    for tail in ['', ' at '+samples[i],' for '+samples[i].split()[0]+' '+samples[i].split()[1]]:
     add(pre+' '+name+tail,k,'CALC')
  for pre in ['maximum rated','datasheet for','manufacturer specs for','part number for','look up the','absolute maximum']:
   add(pre+' '+name,'other','RETRIEVE')
  for pre in ['simulate','design an optimized','debug my','predict failure of','is it safe to change','prove the','compare different','diagnose','certify my']:
   add(pre+' '+name,'other','ABSTAIN')
for q in ['what is the propagation delay of my PCB','how long does a signal take on my PCB','how fast does my signal travel down a trace','PCB propagation time','delay of my board','my trace is 100 mm']:add(q,'delay','CALC')
for q in ['find my IC datasheet','board stackup','read the manual','get specs','check datasheet','manufacturer part number','maximum rated current','look up component specifications']:add(q,'other','RETRIEVE')
def norm(s):return ' '+re.sub('[^a-z0-9]+',' ',re.sub(r'\d+\.?\d*','0',s.lower().replace('’','').replace("'",""))).strip()+' '
def grams(s):
 s=norm(s)
 return {s[i:i+n] for n in range(2,6) for i in range(len(s)-n+1)}
v=sorted(set.union(*(grams(q) for q,_,_ in data)))
idx={g:i for i,g in enumerate(v)}
X=t.zeros(len(data),len(v))
for i,(q,_,_) in enumerate(data):X[i,[idx[g] for g in grams(q)]]=1
X=t.nn.functional.normalize(X)
Y=t.tensor([r[1:] for r in data])
net=t.nn.Sequential(t.nn.Linear(len(v),64),t.nn.ReLU(),t.nn.Linear(64,len(topics)+4))
opt=t.optim.AdamW(net.parameters(),lr=.025)
for _ in range(110):
 z=net(X)
 loss=sum(t.nn.functional.cross_entropy(a,b) for a,b in zip(z.split([len(topics),4],1),Y.T))
 opt.zero_grad()
 loss.backward()
 opt.step()
def arr(x):return np.round(x.detach().numpy().astype(float),4).tolist()
out=dict(v=v,W=arr(net[0].weight.T),b=arr(net[0].bias),U=arr(net[2].weight),c=arr(net[2].bias),topics=topics,actions=actions,definitions={k:d for k,(_,d) in concepts.items()})
open('router.js','w',encoding='utf8').write('const router='+json.dumps(out,separators=(',',':')))
print(len(data),len(v),loss.item())
