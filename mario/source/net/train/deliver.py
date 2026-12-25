import sys,numpy as np,ref,samp
d=dict(np.load(sys.argv[1])); t=float(d.pop('tau')); d['G']=samp.G(t,float(sys.argv[2])); d.pop('T',None); print('bytes',ref.save(d,sys.argv[3] if len(sys.argv)>3 else ref.D))
