import numpy as np,ref,sys
n=ref.Net(sys.argv[1]) if len(sys.argv)>1 else ref.Net(); c=np.indices((27,)*n.K).reshape(n.K,-1).T; mz=[];ma=[];mo=[]
for i in range(0,len(c),60000):
    a=n.b1*16+n.emb[c[i:i+60000]].reshape(-1,n.K*n.E)@n.W1; h=np.clip(a>>n.SH1,0,15); o=n.b2*16+h@n.W2; ma+=[a.min(),a.max()]; mo+=[o.min(),o.max()]; z=o>>n.SH2; mz+=[z.min(),z.max()]
print('K,E,H,SH',n.K,n.E,n.H,n.SH1,n.SH2,'acc h',min(ma),max(ma),'acc o',min(mo),max(mo),'z',min(mz),max(mz),'G',n.G.min(),n.G.max(),'range',n.G.max()-n.G.min(),'contexts',len(c))
