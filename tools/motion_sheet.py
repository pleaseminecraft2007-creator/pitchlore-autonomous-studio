"""Motion test sheet: one clip per row, sampled across its duration. python3 tools/motion_sheet.py out.jpg clip[:char] ..."""
import json,subprocess,sys,tempfile,os
from PIL import Image
out,clips=sys.argv[1],sys.argv[2:]; cast=json.load(open('characters/cast.json')); DUR=dict(volley=1.15,kick=1.05,header=1.15,dive=1.9,tackle=1.4,kneeSlide=1.3,glovesOn=1.6,fist=1,point=.9,kneel=.9,handsOnHead=1.2,shrug=1.2)
SP=dict(walk=1.4,jog=3.2,run=5,sprint=7.6); shots=[];ts=[];t0=0;N=7
for c in clips:
    c,_,ch=c.partition(':'); ch=ch or 'glass'; d=DUR.get(c,.6 if c in SP else 1.4); a=dict(id='a',char=ch,face=0 if c=='dive' else 62,seed=1,expr='determined',phase=0)
    cam=dict(keys=[[0,[0,1.2,5.6],[0,.95,0],26]],shake=0)
    if c in SP: a['path']=[[0,0,0],[d,SP[c]*d,0]]; a.pop('face'); cam['follow']='a'
    else: a['at']=[0,0]; a['acts']=[[0,c,{'in':0}]]
    if c=='dive': cam=dict(keys=[[0,[.8,1.2,6.5],[.8,.8,0],32]],shake=0)
    shots.append(dict(start=t0,dur=d,actors=[a],cam=cam)); ts+=[t0+d*(i+.5)/N for i in range(N)]; t0+=d
with tempfile.TemporaryDirectory() as tmp:
    json.dump(dict(fps=30,duration=t0,characters=cast,shots=shots),open(tmp+'/e.json','w')); subprocess.check_call(['node','animation/render.mjs',tmp+'/e.json','--out',tmp,'--scale','.35','--still',','.join(f'{t:.3f}' for t in ts)])
    fs=sorted(f for f in os.listdir(tmp) if f.endswith('.jpg')); w,h=300,400; o=Image.new('RGB',(w*N,h*len(clips)))
    for i,f in enumerate(fs):
        im=Image.open(f'{tmp}/{f}'); W,H=im.size; im=im.crop((0,int(H*.5-W*.667),W,int(H*.5+W*.667))).resize((w,h)); o.paste(im,(i%N*w,i//N*h))
    o.save(out,quality=90)
