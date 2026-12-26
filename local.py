"""Loopback-only demo with optional local llama.cpp Inkling endpoint."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json,urllib.request,os,math,re
from claims import ink
def review(question,answer,excerpt=False):
 first=answer[:340] if excerpt else re.split(r'(?<=[.!?])\s+|\n',answer.strip(),maxsplit=1)[0][:340]
 z=ink(f'Question: {question}\nAnswer: {first}\nThe answer is correct.')
 path=Path('inkling_policy.json')
 margin=z[0]-z[1]
 if path.exists():
  w=json.loads(path.read_text())['delta']
  margin+=sum(a*b for a,b in zip(w,z))
 return dict(score=1/(1+math.exp(-max(-50,min(50,margin)))),excerpt=first,adapted=path.exists())
os.chdir(Path(__file__).resolve().parent)
class Handler(SimpleHTTPRequestHandler):
 def do_GET(self):
  if self.path.split('?')[0] not in ['/',*['/'+p.name for p in Path('.').iterdir() if p.suffix in ['.html','.json','.js','.css']]]:
   return self.send_error(404)
  super().do_GET()
 def do_POST(self):
  if self.path not in ['/inkling','/review'] or self.headers.get('Origin')!='http://127.0.0.1:8770' or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
  try:
   n=int(self.headers.get('Content-Length',0))
   if not 0<n<=32000:return self.send_error(400)
   data=json.loads(self.rfile.read(n))
   if self.path=='/review':
    return self.reply(json.dumps(review(str(data['q'])[:420],str(data['text']),True)).encode())
   msgs=[dict(role='system',content='Answer questions concisely. Ask for missing information. State uncertainty.')]
   msgs.extend(dict(role=r,content=str(t)[:1500]) for r,t in data['history'][-4:] if r in ('user','assistant'))
   msgs.append(dict(role='user',content=str(data['q'])[:500]))
   body=dict(model='inkling',messages=msgs,max_tokens=320,temperature=0,chat_template_kwargs=dict(enable_thinking=False))
   request=urllib.request.Request('http://127.0.0.1:8670/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
   with urllib.request.urlopen(request,timeout=240) as response:answer=json.load(response)['choices'][0]['message']['content']
   try:rating=review(data['q'],answer)
   except Exception:rating={'error':'Review unavailable'}
   result=json.dumps(dict(text=answer,**rating)).encode()
  except Exception:return self.send_error(502)
  self.reply(result)
 def reply(self,result):
  self.send_response(200)
  self.send_header('Content-Type','application/json')
  self.end_headers()
  self.wfile.write(result)
if __name__=='__main__':
 print('Open http://127.0.0.1:8770/')
 ThreadingHTTPServer(('127.0.0.1',8770),Handler).serve_forever()
