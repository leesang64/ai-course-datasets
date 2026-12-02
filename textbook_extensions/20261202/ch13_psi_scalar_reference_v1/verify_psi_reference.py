from pathlib import Path
import ast,json,math,bisect,hashlib
import numpy as np
b=Path(__file__).resolve().parent;source=b/'source/psi_guard.py';tree=ast.parse(source.read_text());selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef))];scope={};exec(compile(ast.Module(body=selected,type_ignores=[]),str(source),'exec'),scope);actual=scope['psi_checked']
def reference(ref,cur,bins=10,eps=1e-6,recorded_edges=None):
 ordered=sorted(float(x) for x in ref)
 def quantile(p):
  index=(len(ordered)-1)*p;lo=math.floor(index);hi=math.ceil(index)
  return ordered[lo]+(ordered[hi]-ordered[lo])*(index-lo)
 edges=[quantile(k/bins) for k in range(1,bins)] if recorded_edges is None else recorded_edges
 def counts(values):
  c=[0]*bins
  for x in values:c[bisect.bisect_right(edges,float(x))]+=1
  return c
 a,z=counts(ref),counts(cur)
 def ratios(c):
  denominator=sum(c);floored=[max(x/denominator,eps) for x in c];total=sum(floored)
  return [x/total for x in floored]
 p,q=ratios(a),ratios(z)
 value=math.fsum((qq-pp)*math.log(qq/pp) for pp,qq in zip(p,q))
 return {'PSI':value,'ref_counts':a,'cur_counts':z,'ref_ratio':p,'cur_ratio':q,'interior_edges':edges}
cases=[('identical',list(range(101)),list(range(101)),10,1e-6),('shifted',list(range(101)),list(range(10,111)),10,1e-6),('decimal_boundary_observations',list(range(101)),list(range(10,100,10)),10,1e-6),('all_above_reference',list(range(101)),[10000.]*50,10,1e-6),('two_extremes_nondefault',list(range(101)),[-500.]*17+[500.]*23,5,1e-3)]
records=[]
for name,ref,cur,bins,eps in cases:
 measured=actual(ref,cur,bins,eps);theoretical=reference(ref,cur,bins,eps);expected=reference(ref,cur,bins,eps,measured['interior_edges'])
 assert measured['ref_counts']==expected['ref_counts'];assert measured['cur_counts']==expected['cur_counts']
 err=abs(measured['PSI']-expected['PSI']);assert err<1e-12
 assert np.allclose(measured['ref_ratio'],expected['ref_ratio'],rtol=0,atol=1e-14);assert np.allclose(measured['cur_ratio'],expected['cur_ratio'],rtol=0,atol=1e-14)
 records.append({'name':name,'reference_input':ref,'current_input':cur,'bins':bins,'eps':eps,'numpy_implementation':measured,'rational_probability_reference':theoretical,'boundary_count_differences':{'ref':measured['ref_counts']!=theoretical['ref_counts'],'cur':measured['cur_counts']!=theoretical['cur_counts']},'independent_standard_library':expected,'absolute_error':err,'status':'PASSED'})
result={'project':'PythonAITextbook','task_id':'ch13-psi-scalar-reference-v1','status':'PASSED','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'cases':records,'counts_equal_at_recorded_edges':True,'numpy_version':np.__version__,'max_absolute_error':max(x['absolute_error'] for x in records),'scope':'Existing psi_checked function only; independent bisect counting and scalar math at recorded edges; rational probability interpolation recorded separately to expose floating-boundary sensitivity; synthetic inputs; not notebook/kernel/browser/model/operations certification'}
(b/'evidence/psi_reference_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'status':result['status'],'cases':len(records),'max_absolute_error':result['max_absolute_error'],'values':{x['name']:x['numpy_implementation']['PSI'] for x in records}},ensure_ascii=False))
