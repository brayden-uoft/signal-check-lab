"""Materialize the rank-one Inkling update locally. No original weights are uploaded."""
import gguf,sys,json,numpy as np
from claims import IDS
from pathlib import Path
source,dest=map(Path,sys.argv[1:3])
assert source.resolve()!=dest.resolve() and not dest.exists()
r=gguf.GGUFReader(str(source))
matrix=next(x for x in r.tensors if x.name=='output.weight')
assert list(matrix.shape)==[2304,201024]
W=gguf.dequantize(np.array(matrix.data[IDS]),matrix.tensor_type).astype(np.float32)
delta=np.array(json.load(open('inkling_policy.json'))['delta'])
assert abs(delta.sum())<1e-6
# A single active rank, padded to 8 for GGML kernels.
a=np.zeros((8,W.shape[1]),np.float32)
a[0]=delta@W
b=np.zeros((int(matrix.shape[1]),8),np.float32)
b[IDS[0],0]=.5
b[IDS[1],0]=-.5
out=gguf.GGUFWriter(str(dest),'inkling2_loop')
out.add_type('adapter')
out.add_string('adapter.type','lora')
out.add_float32('adapter.lora.alpha',8.)
out.add_tensor('output.weight.lora_a',a)
out.add_tensor('output.weight.lora_b',b)
out.write_header_to_file()
out.write_kv_data_to_file()
out.write_tensors_to_file()
out.close()
readback=gguf.GGUFReader(str(dest))
A,B=[np.asarray(x.data) for x in readback.tensors]
H=np.random.default_rng(40).normal(size=(50,W.shape[1]))
z=H@W.T
actual=z+(H@A.T)@B[IDS].T
np.testing.assert_allclose(actual[:,0]-actual[:,1],z[:,0]-z[:,1]+z@delta,atol=1e-5)
print('Read back GGUF and checked 50 output projections',a.shape,b.shape)
