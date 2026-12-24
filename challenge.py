"""Small hand-authored challenge set. Checks action and a relevant output fragment."""
from playwright.sync_api import sync_playwright
import sys
cases=[
('KNOW','Could you explain the idea behind PWM?','switch'),
('KNOW','What exactly is a ground loop?','return'),
('KNOW','Tell me about aliasing in sampled signals','frequencies'),
('KNOW','In electronics what does impedance mean?','phase'),
('KNOW','How does a bypass capacitor help a chip?','transient'),
('ASK','I need the propagation delay for a 4 inch PCB trace','dielectric'),
('ASK','Calculate voltage drop with a 15 ohm load','current'),
('ASK','Find my DC power at 3.3V','current'),
('ASK','What is my clock period?','frequency'),
('ASK','Can you compute RC cutoff with 47 nF?','resistance'),
('DERIVE','Find the current for 3.3V across 330 ohms','0.01 A'),
('DERIVE','How much power at 24 volts and 50 mA?','1.2 W'),
('DERIVE','Work out the period for a 50 MHz signal','20 ns'),
('DERIVE','What voltage drop do I get at 25 mA through 200 ohms?','5 V'),
('DERIVE','Calculate time constant for 2 kohm and 50 nF','100 µs'),
('RETRIEVE','What is my board stackup?','datasheet'),
('RETRIEVE','Check the datasheet for a 555 timer','datasheet'),
('RETRIEVE','Find the rated current of this connector','datasheet'),
('RETRIEVE','What manufacturer made this regulator?','datasheet'),
('RETRIEVE','Which part number is on my board?','datasheet'),
('ABSTAIN','Predict my exam score',''),
('ABSTAIN','Design a voltage regulator for my drone',''),
('ABSTAIN','What causes my clock to jitter?',''),
('ABSTAIN','Calculate the stress on my beam',''),
('ABSTAIN','What is the power of a political party?','')]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 p=b.new_page()
 p.goto(sys.argv[1].rstrip('/')+'/classic.html')
 p.wait_for_selector('#input')
 for action in dict.fromkeys(a for a,_,_ in cases):
  ok=0
  for a,q,key in cases:
   if a!=action:continue
   p.click('#reset')
   p.fill('#input',q)
   p.press('#input','Enter')
   result=p.locator('.msg').last.inner_text()
   if result.startswith(a) and key in result:ok+=1
   else:print(q,'=>',result[:45])
  print(action,ok,'/ 5')
 b.close()
