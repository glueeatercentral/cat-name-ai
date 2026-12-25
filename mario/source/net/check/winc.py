"""weights.inc alone -> fake image tmp/w.bin + w.sym, so that the model can be checked before the program exists. usage: winc.py [folder with weights.inc]"""
import subprocess,os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; o=H+'tmp'; os.makedirs(o,exist_ok=True); D=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else os.path.realpath(H+'../train')
open(o+'/w.s','w').write('.segment "CODE"\n.include "weights.inc"\n')
open(o+'/w.cfg','w').write('MEMORY{M:start=$200,size=$2000,file=%O;}\nSEGMENTS{CODE:load=M,type=rw;}\n')
subprocess.run(['ca65','-g','-I',D,o+'/w.s','-o',o+'/w.o'],check=True); subprocess.run(['ld65','-C',o+'/w.cfg',o+'/w.o','-o',o+'/w.raw','-Ln',o+'/w.sym'],check=True)
b=np.fromfile(o+'/w.raw',np.uint8); np.concatenate([np.zeros(256,np.uint8),b]).tofile(o+'/w.bin'); print('weights',len(b),'bytes')
