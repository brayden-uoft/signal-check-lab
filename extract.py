"""Extract frozen prefixes for LoRA fine-tuning and disjoint evaluations."""
from backbone import *
from collections import defaultdict
def records():
 train=[json.loads(l) for l in open('answers.jsonl') if json.loads(l)['split']==0]+json.load(open('fresh.json'))
 for r in train:
  yield dict(r,group='train',kind='acronym' if r['kind']=='term' else r['kind'])
 for r in map(json.loads,open('unseen.jsonl')):
  yield dict(r,group='test' if r['test'] else 'cal')
def review(q,d):
 return prompt('Question: '+q+'\nDraft: '+d+'\nDoes the draft correctly answer the question? Reply Yes or No.')+'Decision:'
def extract(filename='features.npz'):
 m=onnx.load(folder/'model_q4.onnx')
 g=m.graph
 params={i.name:i for i in g.initializer}
 norm=onnx.numpy_helper.to_array(params[g.node[-2].input[2]])
 emb=onnx.numpy_helper.to_array(params['model.embed_tokens.weight'])[[9230,2838]]
 del g.output[:]
 for name in [g.node[-3].input[0],*g.node[-2].input[:2]]:
  g.output.append(onnx.helper.make_tensor_value_info(name,1,['batch_size','sequence_length',None]))
 del g.node[-2:]
 opt=ort.SessionOptions()
 opt.intra_op_num_threads=4
 sess=ort.InferenceSession(m.SerializeToString(),opt,providers=['CPUExecutionProvider'])
 tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
 rows=list(records())
 groups=defaultdict(list)
 for i,r in enumerate(rows):
  ids=tok.encode(review(r['q'],r['text'])).ids
  groups[len(ids)].append((i,ids))
 vals=[None]*len(rows)
 for length,group in groups.items():
  for j in range(0,len(group),12):
   idx,seq=zip(*group[j:j+12])
   b=len(seq)
   x=[np.array(seq,np.int64),np.ones((b,length),np.int64),np.tile(np.arange(length,dtype=np.int64),(b,1))]+[np.empty((b,3,0,64),np.float32)]*60
   act,skip,down=sess.run(None,dict(zip([v.name for v in sess.get_inputs()],x)))
   for k,i in enumerate(idx):vals[i]=(act[k,-1].copy(),skip[k,-1]+down[k,-1])
  print(length,sum(v is not None for v in vals),flush=True)
 a,h=zip(*vals)
 np.savez(folder/filename,a=a,h=h,norm=norm,emb=emb)
if __name__=='__main__':extract()

