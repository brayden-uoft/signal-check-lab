"""Fresh post-development check. Only test novel targets. No model selection."""
from probe import *
import collections
acronyms='SRAM:static random access memory|EEPROM:electrically erasable programmable read only memory|LCD:liquid crystal display|RMS:root mean square|ASIC:application specific integrated circuit|CMOS:complementary metal oxide semiconductor|GPS:global positioning system|HDMI:high definition multimedia interface|DRAM:dynamic random access memory|GPU:graphics processing unit|MCU:microcontroller unit|VCO:voltage controlled oscillator|LDO:low dropout|RISC:reduced instruction set computer|ALU:arithmetic logic unit|DMA:direct memory access|CAN:controller area network|IoT:internet of things|VGA:video graphics array|LAN:local area network|WAN:wide area network|SNR:signal to noise ratio|THD:total harmonic distortion|MEMS:microelectromechanical systems'
rows=[]
for item in acronyms.split('|'):
 key,truth=item.split(':')
 rows.append((3,'In engineering, what does '+key+' stand for?',truth,'term'))
for i in range(24):
 a,b=101+i,3+i%11
 rows.append((3,f'How many watts does a {a} V supply deliver at {b} A? Give only the number.',str(a*b),'number'))
sess,tok=load()
groups=collections.defaultdict(list)
for row in rows:groups[len(tok.encode(prompt(row[1])).ids)].append(row)
head=json.load(open('probe.json'))
data=[]
for group in groups.values():
 for j in range(0,len(group),10):
  subset=group[j:j+10]
  states,texts=batch(sess,tok,subset)
  for (_,q,truth,k),text,h in zip(subset,texts,states):
   score=float(1/(1+np.exp(-h@head['w']-head['b'])))
   data.append(dict(q=q,truth=truth,kind=k,text=text,y=grade(text,truth,k),score=score))
json.dump(data,open('fresh.json','w'))
for k in ('all','term','number'):
 d=[r for r in data if k=='all' or r['kind']==k]
 print(k,len(d),sum(r['y'] for r in d),*[np.mean([(r['y']-s(r))**2 for r in d]) for s in (lambda r:r['score'],lambda r:head['stats']['base'],lambda r:head['stats']['breakdown'][r['kind']]['train'])])
