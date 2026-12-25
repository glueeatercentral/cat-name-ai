#!/bin/sh
# ./make_ship.sh [net.bin or run.pkl]  -> ship/ = everything needed to play (copy the whole folder)
cd "$(dirname "$0")" || exit 1; IN=${1:-../net/asm/net.bin}; mkdir -p ship
case "$IN" in *.bin) ../../venv/bin/python - "$IN" <<'P' || exit 1
import sys,os,pickle; sys.path.insert(0,'../load')
import loader
e,F,pre,rep=loader.load_image(sys.argv[1]) if 0 else loader.load_image(__import__('numpy').fromfile(sys.argv[1],'uint8'))
full=[(int(a),int(b)) for a,b in list(pre)+F.out]; pickle.dump(full,open('ship_run.pkl','wb'))
P
IN=ship_run.pkl;; esac
/usr/bin/python3 play.py --pack "$IN" ship/run.bin && cp play.py page.html syms.py libcatemu.dylib "Play cat names.command" ship/ && ls -la ship
