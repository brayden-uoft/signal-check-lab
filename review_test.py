"""End-to-end transcript review, import, filters, model scoring and Ask AI."""
from playwright.sync_api import sync_playwright
import sys,json
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8770/'
local=':8770' in url
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 p=b.new_page(viewport={'width':1280,'height':850})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url)
 p.wait_for_selector('#paste')
 p.click('[data-view=examples]')
 p.wait_for_selector('.card')
 assert p.locator('.card').count()==24
 p.fill('#find','budget')
 assert p.locator('.card').count()==1
 p.click('[data-view=review]')
 if local:
  p.click('#settings');p.select_option('#engine','inkling')
  p.click('[data-view=ask]')
  p.fill('#input','Name the SI unit for potential difference.')
  p.press('#input','Enter')
  p.wait_for_function("document.querySelector('#stop').hidden",timeout=180000)
  print(p.inner_text('#chat')[:280],flush=True)
  assert '%' in p.inner_text('#chat')
  p.click('[data-view=review]')
 data=[{'role':'user','content':'What is the total?'},{'role':'assistant','content':'8 × 24 = 182 dollars.'},{'role':'user','content':'Can you check that?'},{'role':'assistant','content':'8 × 24 = 192 dollars.'}]
 p.set_input_files('#file',{'name':'example.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
 p.wait_for_function("document.querySelector('#paste').placeholder.includes('loaded')")
 p.click('#analyze')
 p.wait_for_function("document.querySelector('#status').innerText.includes('Complete') || document.querySelector('#status').innerText.includes('stopped')",timeout=300000)
 print(p.inner_text('#status'),p.locator('.badge').all_inner_texts(),flush=True)
 assert p.locator('.badge:not(.pending)').count()==2
 assert 'Check arithmetic' in p.inner_text('#timeline') and 'Evidence conflict' in p.inner_text('#timeline')
 p.screenshot(path='../work/score.png',full_page=True)
 p.select_option('#threshold',label='90%');p.click('[data-filter=low]')
 assert p.locator('.turn:visible').count()==p.locator('.badge.low').count()
 p.click('#replace')
 p.fill('#paste','User: who?\nAssistant: I am not sure. <script>throw Error(1)</script>')
 p.click('#analyze')
 p.click('#pause')
 assert 'Expresses uncertainty' in p.inner_text('#timeline')
 assert p.locator('#timeline script').count()==0
 p.click('#replace')
 p.set_viewport_size({'width':375,'height':790})
 p.screenshot(path='../work/mob.png')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 print('Errors',errors,flush=True)
 assert not errors
 b.close()
