"""End-to-end test with real remote model downloads and live WASM generation."""
import sys,json
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8079/'
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 page=b.new_page()
 page.on('pageerror',lambda e: print(str(e),flush=True))
 page.goto(url.rstrip('/')+'/v3.html')
 page.wait_for_selector('#stats tr')
 def ask(q):
  page.fill('#input',q)
  page.press('#input','Enter')
  page.wait_for_function("document.querySelector('#stop').hidden",timeout=240000)
  text=page.locator('.msg').last.inner_text()
  print(q,text[:120],page.inner_text('#score'),flush=True)
  assert 'Model unavailable' not in page.inner_text('#chat')
  return text
 assert 'dielectric' in ask('What is the propagation delay of my PCB?')
 assert 'ASK' in ask('100 mm')
 assert '0.63289' in ask('εeff = 3.6')
 page.click('#reset')
 trials=json.load(open('trials.json'))
 for pick in [max,min]:
  trial=pick(trials,key=lambda r:r['score'])
  page.click('#reset')
  page.uncheck('#useTools')
  ask(trial['q'])
  page.wait_for_function("document.querySelector('#stop').hidden",timeout=240000)
  score=page.inner_text('#score')
  print(trial['q'],score,trial['score'],page.locator('.msg').last.inner_text()[:110],flush=True)
  assert abs(float(score[:-1])/100-trial['score'])<.04
  if pick==min:assert 'ABSTAIN' in page.locator('.msg').last.inner_text()
 page.click('#reset')
 reply=ask('What is the SI unit of resistance?')
 if 'ABSTAIN' in reply:
  page.click('.msg button')
  page.wait_for_function("document.querySelector('#stop').hidden",timeout=240000)
  reply=page.locator('.msg').last.inner_text()
 assert 'ohm' in reply.lower()
 page.set_viewport_size({'width':375,'height':800})
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.click('#reset')
 page.fill('#input','Explain pulse width modulation in two sentences.')
 page.press('#input','Enter')
 page.wait_for_function("document.querySelector('.note').textContent.includes('head score') || document.querySelector('.note').textContent.includes('unavailable')",timeout=90000)
 if page.locator('.msg button').count():
  page.click('.msg button')
 page.wait_for_function("document.querySelectorAll('.msg')[document.querySelectorAll('.msg').length-1].innerText.length>25",timeout=90000)
 print('Open generation',page.locator('.msg').last.inner_text(),flush=True)
 if page.is_visible('#stop'):page.click('#stop')
 b.close()



