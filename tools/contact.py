"""Storyboard sheet: n evenly spaced frames per shot. python3 tools/contact.py build/x out_prefix [n] [shots]"""
import json,sys,subprocess,os,tempfile
from PIL import Image, ImageDraw
b,out=sys.argv[1],sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 3; e=json.load(open(b+'/episode.json')); sel=[int(x) for x in sys.argv[4].split(',')] if len(sys.argv)>4 else range(len(e['shots']))
ts=[(i,e['shots'][i]['start']+e['shots'][i]['dur']*(k+.5)/n) for i in sel for k in range(n)]
with tempfile.TemporaryDirectory() as t:
    subprocess.check_call(['node','animation/render.mjs',b+'/episode.json','--out',t,'--scale','.4','--still',','.join(f'{x:.3f}' for _,x in ts)]); w,h=300,533; cols=7
    ims=[(i,x,Image.open(f'{t}/f_{k:04d}.jpg').resize((w,h))) for k,(i,x) in enumerate(ts)]
    for p in range(0,len(ims),cols*3):
        q=ims[p:p+cols*3]; o=Image.new('RGB',(w*cols,h*((len(q)+cols-1)//cols)))
        for k,(i,x,m) in enumerate(q): ImageDraw.Draw(m).text((6,4),f'#{i} {x:.2f}',fill='yellow'); o.paste(m,(k%cols*w,k//cols*h))
        o.save(f'{out}_{p//(cols*3)}.jpg',quality=88); print(f'{out}_{p//(cols*3)}.jpg')
