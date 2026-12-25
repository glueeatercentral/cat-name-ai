import numpy as np,sys,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
d=dict(np.load('../train/weights.npz')); print('train H',d['H'])
if d['H']>26:
    k=np.argsort(-np.abs(d['W2'].astype(int)).sum(1))[:26]; d['W1']=d['W1'][:,k]; d['b1']=d['b1'][k]; d['W2']=d['W2'][k]; d['H']=26
np.savez('wcut.npz',**d)
import live2; live2.run('wcut.npz',out=live2.H+'cut')
from PIL import Image
g=Image.new('RGB',(3*390,2*366))
for i,n in enumerate(['start','0','1','2','3','end']): g.paste(Image.open(f'p_{n}.png').resize((384,360)),(i%3*390,i//3*366))
g.save('p.png')
