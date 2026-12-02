from pathlib import Path
import numpy as np, csv,hashlib,json,argparse
parser=argparse.ArgumentParser(description='Fixed teaching CSV cross-correlation scalar check');parser.add_argument('--csv',type=Path,required=True);parser.add_argument('--output',type=Path,default=Path('correlation_verification.json'));args=parser.parse_args();src=args.csv
with src.open() as f:r=csv.reader(f);header=next(r);rows=[[float(v) for v in row] for row in r]
x=np.array(rows);assert x.shape==(12,12), 'Expected the fixed 12x12 teaching CSV';k=np.array([[-1,0,1],[-2,0,2],[-1,0,1]],float)
# Scalar reference intentionally does not use sliding_window_view or einsum.
def scalar(a,b):
 return np.array([[sum(float(a[i+u,j+v])*float(b[u,v]) for u in range(3) for v in range(3)) for j in range(10)] for i in range(10)])
def pool(a):return np.array([[max(float(a[2*i+u,2*j+v]) for u in range(2) for v in range(2)) for j in range(5)] for i in range(5)])
checks=[]
for name,kernel in [('original',k),('reversed',k[::-1,::-1]),('negative',-k)]:
 actual=np.einsum('ijab,ab->ij',np.lib.stride_tricks.sliding_window_view(x,(3,3)),kernel);expected=scalar(x,kernel);a=np.maximum(actual,0);p=a.reshape(5,2,5,2).max(axis=(1,3));q=pool(np.maximum(expected,0));assert np.array_equal(actual,expected) and np.array_equal(p,q)
 checks.append({'condition':name,'feature_elements':actual.size,'pool_elements':p.size,'feature_max_abs_diff':float(np.max(np.abs(actual-expected))),'pool_max_abs_diff':float(np.max(np.abs(p-q))),'feature_0_4':float(actual[0,4]),'feature_shape':list(actual.shape),'pool_shape':list(p.shape)})
assert checks[0]['feature_0_4']==4 and checks[1]['feature_0_4']==-4
r={'source_csv_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_csv_bytes':src.stat().st_size,'source_url':'https://github.com/leesang64/ai-course-datasets/blob/b5aef0708c92b1cf665d1898e335d42e863e1de5/textbook_extensions/20261016/ch11/data/image.csv','input_shape':list(x.shape),'numpy':np.__version__,'checks':checks,'scope':'Actual fixed educational CSV; numeric operator and pooling validation only; not trained CNN, accuracy or independent Jupyter Run All.'}
args.output.write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False))
