import json,sys
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel='msedge')
 p=browser.new_page()
 p.goto((sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8000/').rstrip('/')+'/classic.html')
 p.wait_for_selector('#stats tr',timeout=12000)
 def ask(q,want):
  p.fill('#input',q)
  p.press('#input','Enter')
  result=p.locator('.msg').last.inner_text()
  assert want in result,result
 assert 'effective dielectric' in p.inner_text('#chat')
 ask('100 mm','ASK')
 ask('εeff = 3.6','0.63289')
 ask('actually 20 cm','1.2658')
 ask('Power at 12 V and 2 A','24 W')
 ask('period at 25 MHz','40 ns')
 ask('voltage for 2 A and 4 ohms','8 V')
 ask('Find my IC datasheet','RETRIEVE')
 ask('Explain gravity','ABSTAIN')
 ask("What is Ohm's law?",'KNOW')
 ask('What is the capital of France?', 'ABSTAIN')
 ask('Why do we use decoupling capacitors?', 'transient current')
 ask('How much current flows through a 220 ohm resistor with 5V across it?', '0.022727 A')
 ask('Calculate RC cutoff for 10 kΩ and 100 nF','159.15 Hz')
 ask('What is the resistance if I have 5V and 20mA?', '250 Ω')
 ask('What frequency is a 10 ns period?', '100 MHz')
 p.click('#reveal')
 assert 'correct' in p.inner_text('#result').lower()
 p.click('#next')
 assert '2 / 300' in p.inner_text('#count')
 scores=p.evaluate("""()=>Array.from({length:300},()=>{let n=document.querySelector('#bar').value;document.querySelector('#next').click();return n})""")
 for i,r in enumerate(json.load(open('hybrid.json'))['items']):
  assert abs(scores[i-1]-r['score'])<1e-5
 p.set_viewport_size({'width':375,'height':800})
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 print('Passed chat, trials, all 300 predictions and mobile width')
 if p.url=='http://127.0.0.1:8765/classic.html':
  r=json.load(open('lab.json'))['items'][0]
  p.fill('#input',r['q'].replace(' Yes or No:',''))
  p.press('#input','Enter')
  p.get_by_text('Score last question',exact=False).click()
  p.locator('#chat').get_by_text('Unverified.',exact=False).wait_for(timeout=5000)
  print(p.locator('.msg').last.inner_text())
  assert f"{r['score']:.1%}" in p.locator('.msg').last.inner_text()
 browser.close()



