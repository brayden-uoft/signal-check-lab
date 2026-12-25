"""Collect unseen, single-turn drafts before scoring. No circuit tools."""
from probe import *
import collections
families={
'acronym':'''NPN:negative positive negative|PID:proportional integral derivative|SMPS:switched mode power supply/switch mode power supply|MCB:miniature circuit breaker|NAND:not and|BNC:bayonet neill concelman|UPS:uninterruptible power supply|IIR:infinite impulse response|FIR:finite impulse response|FFT:fast fourier transform|DFT:discrete fourier transform|AM:amplitude modulation|FM:frequency modulation|VHF:very high frequency|UHF:ultra high frequency|HDD:hard disk drive|SSD:solid state drive|NIC:network interface card|PSU:power supply unit|WLAN:wireless local area network|IP:internet protocol|TCP:transmission control protocol|UDP:user datagram protocol|HTTP:hypertext transfer protocol|HTML:hypertext markup language|DNS:domain name system|CAD:computer aided design|CNC:computer numerical control|HVAC:heating ventilation and air conditioning/heating ventilation air conditioning|LIDAR:light detection and ranging|RADAR:radio detection and ranging|SONAR:sound navigation and ranging|IGBT:insulated gate bipolar transistor|ESR:equivalent series resistance|JFET:junction field effect transistor|LNA:low noise amplifier|RSSI:received signal strength indicator|RTOS:real time operating system|VHDL:vhsic hardware description language|PLC:programmable logic controller|CRC:cyclic redundancy check|DRC:design rule check|BLE:bluetooth low energy|SDR:software defined radio|MIMO:multiple input multiple output|CMRR:common mode rejection ratio|GPIO:general purpose input output|VFD:variable frequency drive''',
'unit':'''electrical reactance:ohm|magnetic reluctance:ampere per weber/inverse henry|battery charge:coulomb|radiant power:watt|mechanical work:joule|stress:pascal|angular displacement:radian|gravitational force:newton|oscillation rate:hertz|mutual inductance:henry|thermal energy:joule|capacitive susceptance:siemens|magnetic induction:tesla|electric potential:volt|transconductance:siemens|dynamic viscosity:pascal second|electric field strength:volt per metre/volts per metre|acceleration:metre per second squared/metres per second squared|wavelength:metre|surface area:square metre|volume:cubic metre|moment of force:newton metre|speed:metre per second/metres per second|mass density:kilogram per cubic metre/kilograms per cubic metre|impedance:ohm|entropy:joule per kelvin/joules per kelvin|electromotive force:volt|electric current density:ampere per square metre/amperes per square metre|radioactive decay rate:becquerel|amount of substance:mole|equivalent dose:sievert|solid angle:steradian|catalytic activity:katal|photometric illuminance:lux|acoustic pressure:pascal|electric dipole moment:coulomb metre|heat flow rate:watt|specific energy:joule per kilogram/joules per kilogram|exposure time:second|wire diameter:metre|magnetic flux linkage:weber|output conductance:siemens|electric displacement field:coulomb per square metre/coulombs per square metre|inductive reactance:ohm|oscillation period:second|angular velocity:radian per second/radians per second|thermal resistance:kelvin per watt|spring stiffness:newton per metre/newtons per metre'''}
def questions():
 rng=random.Random(722)
 for k,items in families.items():
  pairs=[s.split(':') for s in items.split('|') if not s.split(':')[0].endswith(('X','Z'))]
  rng.shuffle(pairs)
  for i,(key,truth) in enumerate(pairs):
   q=('In technical documentation, expand the abbreviation '+key+'.' if k=='acronym' else 'Which SI unit measures '+key+'?')
   yield (int(i>=12),q,truth,k)
 for i in range(48):
  a,b=rng.randint(151,499),rng.randint(11,63)
  yield (int(i>=12),f'A DC load draws {b} amps at {a} volts. Give its power in watts as one number.',str(a*b),'number')
if __name__=='__main__':
 sess,tok=load()
 groups=collections.defaultdict(list)
 for row in questions():groups[len(tok.encode(prompt(row[1])).ids)].append(row)
 with open('unseen.jsonl','w') as f:
  for group in groups.values():
   for j in range(0,len(group),12):
    subset=group[j:j+12]
    _,texts=batch(sess,tok,subset)
    for (test,q,truth,k),text in zip(subset,texts):
     y=max(grade(text,a,k) for a in truth.split('/'))
     print(json.dumps(dict(test=test,q=q,truth=truth,kind=k,text=text,y=y)),file=f,flush=True)
