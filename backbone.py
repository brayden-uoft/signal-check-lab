"""Expose final RMSNorm as an additional output. No change to backbone tensors."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
import onnx, onnxruntime as ort
from google.protobuf.internal.decoder import _DecodeVarint
from google.protobuf.internal.encoder import _VarintBytes as var
from tokenizers import Tokenizer
folder=Path(sys.argv[1])
system='You are an electronics tutor. Give a direct, concise answer. If unsure, say I do not know. Ask for missing inputs.'
def prompt(q):
 return f'<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n'
def load():
 raw=(folder/'model_q4.onnx').read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='933577110303a2964096d19b6f15d3b4639bef7f99481ac0b61d9f3ad72f392a'
 pos=0
 while True:
  tag,pos=_DecodeVarint(raw,pos)
  n,start=_DecodeVarint(raw,pos)
  if tag==58:break
  assert tag%8 in (0,2)
  pos=start+(n if tag%8==2 else 0)
 name='/model/layers.30/final_norm_layernorm/output_0'
 v=onnx.helper.make_tensor_value_info(name,1,['batch_size','sequence_length',576]).SerializeToString()
 tail=var(12*8+2)+var(len(v))+v
 prefix=raw[:pos]+var(n+len(tail))
 json.dump(dict(prefix=list(prefix),start=start,end=start+n,tail=list(tail),system=system),open('graph.json','w'))
 opt=ort.SessionOptions()
 opt.intra_op_num_threads=4
 sess=ort.InferenceSession(prefix+raw[start:start+n]+tail+raw[start+n:],opt,providers=['CPUExecutionProvider'])
 return sess,Tokenizer.from_file(str(folder/'tokenizer.json'))
def generate(sess,tok,q,limit=10):
 ids=tok.encode(prompt(q)).ids
 kv=[np.empty((1,3,0,64),dtype='float32')]*60
 out=[]
 for step in range(limit):
  past=kv[0].shape[2]
  total=past+len(ids)
  inputs=[np.array([ids],np.int64),np.ones((1,total),np.int64),np.arange(past,total,dtype=np.int64)[None]]+kv
  logits,*kv,h=sess.run(None,dict(zip([i.name for i in sess.get_inputs()],inputs)))
  if step==0: state=h[0,-1].copy()
  token=int(logits[0,-1].argmax())
  if token==2:break
  out.append(token)
  ids=[token]
 return state,tok.decode(out)
if __name__=='__main__':
 sess,tok=load()
 print(generate(sess,tok,'What is the SI unit of resistance?')[1])
