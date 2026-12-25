"""Check the live UI against two audited prompts in Edge."""
import sys,json
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8770/'
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 p=b.new_page()
 p.on('pageerror',lambda e:print(e,flush=True))
 p.goto(url)
 p.click('#research')
 p.wait_for_selector('#stats tr')
 assert p.locator('#stats tr').count()==4
 p.click('#lab .close')
 def ask(q):
  p.fill('#input',q)
  p.press('#input','Enter')
  p.locator('#stop').wait_for(state='hidden',timeout=300000)
  msg=p.locator('.msg').last.inner_text()
  print(q,p.locator('.note').last.inner_text(),msg[:100],flush=True)
  return msg
 assert 'dielectric' in ask('What is the propagation delay of my PCB?')
 assert 'ASK' in ask('100 mm')
 assert '0.63289' in ask('εeff = 3.6')
 if ':8770/' in url:
  p.click('#settings')
  p.select_option('#engine','inkling')
  assert 'ohm' in ask('What is the SI unit of resistance? Give just the unit.').lower()
  p.click('#settings')
  p.select_option('#engine','smol')
 for pick in (min,max):
  if p.is_visible('#new'):p.click('#new')
  row=pick(json.load(open('audit.json')),key=lambda r:r['score'])
  text=ask(row['q'])
  if pick==min:assert 'unsure' in text
  else:assert 'volt' in text.lower()
  assert abs(float(p.locator('.note').last.inner_text().split('·')[1].split('%')[0])/100-row['score'])<.06
 p.click('#new')
 p.set_viewport_size({'width':375,'height':800})
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 b.close()
