"""Optional loopback-only live backbone."""
import json,sys
from http.server import HTTPServer,SimpleHTTPRequestHandler
import torch as t
from transformers import AutoTokenizer,AutoModelForCausalLM
src=sys.argv[1] if len(sys.argv)>1 else 'EleutherAI/pythia-14m'
tok=AutoTokenizer.from_pretrained(src)
model=AutoModelForCausalLM.from_pretrained(src).eval()
lab=json.load(open('lab.json'))
ids=[tok.encode(x)[0] for x in [' No',' Yes']]
class Handler(SimpleHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/':self.path='/v3.html'
  if self.path not in ['/','/index.html','/app.js','/lab.json','/router.js','/inference.js','/hybrid.json','/tools.js','/classic.html','/chat.js','/generate.js','/probe.json','/trials.json','/graph.json','/v3.html']:
   return self.send_error(404)
  super().do_GET()
 @t.no_grad()
 def do_POST(self):
  if self.path!='/predict' or self.headers.get('Content-Type')!='application/json':
   return self.send_error(400)
  size=int(self.headers.get('Content-Length',0))
  if not 0<size<=4096:return self.send_error(400)
  try:q=json.loads(self.rfile.read(size))['q']
  except (ValueError,KeyError,TypeError):return self.send_error(400)
  if not isinstance(q,str) or not 0<len(q)<=300:return self.send_error(400)
  h=model.gpt_neox(**tok(q+' Yes or No:',return_tensors='pt')).last_hidden_state[0,-1]
  prob=(model.embed_out.weight[ids]@h).softmax(0)
  x=(h-t.tensor(lab['mean']))/t.tensor(lab['std'])
  score=((x@t.tensor(lab['w'])+lab['bias'])/lab['temp']).sigmoid()
  data=json.dumps(dict(pred=int(prob.argmax()),score=float(score),prob=float(prob.max()))).encode()
  self.send_response(200)
  self.send_header('Content-Type','application/json')
  self.end_headers()
  self.wfile.write(data)
print('Open http://127.0.0.1:8765',flush=True)
HTTPServer(('127.0.0.1',8765),Handler).serve_forever()

