import os, pathlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
W,H=1920,1080
from setup import crop
import json
config=json.loads(pathlib.Path("film.json").read_text(encoding='utf-8'))
shots=config["shots"]
anchors=json.loads(pathlib.Path('beats.json').read_text(encoding='utf-8'))
def source(i):
 shot=shots[i]
 im=crop(shot)
 amount=float(shot.get('saturation',1))
 return im if amount==1 else ImageEnhance.Color(im).enhance(amount)
cut=[0,50,100,152,203,255,306,358,411,442]
def lettering(im,cover=False,t=1.):
 name=config['county'];py=config['pinyin'].upper();cover_x=config.get('cover_x',880)
 layer=Image.new('RGBA',im.size,(0,0,0,0));dr=ImageDraw.Draw(layer)
 def spaced(line,sz,xc,yc,spacing,color,ix=1):
  sz,xc,yc,spacing=[round(v*1.5) for v in (sz,xc,yc,spacing)]
  custom=os.environ.get('WANJIA_DENGHUO_FONT') or os.environ.get('COUNTY_LIGHTS_FONT') or config.get('font')
  paths=[custom] if custom else [
   '/System/Library/Fonts/Supplemental/Songti.ttc',
   '/System/Library/Fonts/PingFang.ttc',
   'C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simsun.ttc',
   '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
   '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']
  chosen=next((pathlib.Path(p).expanduser() for p in paths if pathlib.Path(p).expanduser().is_file()),None)
  if chosen is None:raise ValueError('请把 WANJIA_DENGHUO_FONT 设为中文字体的完整路径')
  face=int(config.get('font_index',0)) if custom else (max(ix,0) if chosen.name=='Songti.ttc' else 2 if chosen.name.startswith('Noto') else 0)
  latin=pathlib.Path('/System/Library/Fonts/Supplemental/Times New Roman.ttf')
  if ix==-1 and not custom and latin.is_file():chosen,face=latin,0
  ft=ImageFont.truetype(str(chosen),sz,index=face)
  widths=[ft.getlength(c) for c in line]
  X=xc-(sum(widths)+spacing*(len(line)-1))/2
  for j,c in enumerate(line):
   alpha=int(255*min(1,max(0,(t-min(.20,.042*j))/.19)))
   dr.text((X+widths[j]*.5,yc),c,font=ft,anchor='mm',fill=(*color,alpha))
   X+=widths[j]+spacing
 if cover:
  for y in range(391):
   dr.line((0,y,W,y),fill=(4,10,21,int(222*(1-y/391)**.56)))
  spaced(config.get('series') or '点亮'+config['province'],29,cover_x,92,14,(255,213,137))
  spaced(name,min(94,round(480/len(name))),cover_x,166,23,(255,242,205),0)
  spaced(py,min(20,round(315/len(py))),cover_x,230,5,(255,224,156),-1)
 else:
  spaced(name,min(112,round(790/len(name))),640,338,24,(255,239,204),1)
  spaced(config['province']+'   /   '+py,min(22,round(540/(len(py)+8))),640,442,5,(229,188,123))


 return Image.alpha_composite(im.convert("RGBA"),layer).convert("RGB")
def plan(i):
 im=source(i).resize((W,H),Image.Resampling.LANCZOS)
 y,x=np.indices((H,W),dtype='f')/3
 r,g,b=np.array(im,dtype='f').transpose((2,0,1))/255
 lum=.299*r+.587*g+.114*b
 sat=lambda a:np.clip(a,0,1)
 def curve(t,points):
  return np.interp(t,*np.array(points).T).astype('f')
 def lin(t,a,b):return sat((t-a)/(b-a))
 def band(t,a,b,edge):return lin(t,a-edge,a)*lin(t,b+edge,b)
 def choose(mask,center,width):
  nonlocal T,F
  T=T+(center-T)*mask;F=F+(width-F)*mask
 def early(mask,center,width):
  choose(mask*(T>center),center,width)
 def poly(points):
  z=Image.new("L",(W,H))
  ImageDraw.Draw(z).polygon([(round(3*a),round(3*b)) for a,b in points],255)
  return np.array(z.filter(ImageFilter.GaussianBlur(1.35)),dtype='f')/255
 def patches(a,k):
  # small variation tied to texture and surface colour, never blur the picture
  return a*(.44*np.sin(x/k+y/(k*1.7))+.29*np.cos((x-y*1.9)/(k*1.9))+.27*np.sin(y/k*.7))
 red=r-(g+b)*.5;blue=b-r;gold=(r+g)*.5-b
 hue=np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])
 # Beat frames are the moment of maximal contrast change. Unlit material keeps a neutral contour.
 def rect(l,u,r,v,e=2):return band(x,l,r,e)*band(y,u,v,e)
 def ridge(pts):return curve(x,pts)
 def step(m,t,span=1.8,flow=0):
  choose(m,t-.46+flow,span)
 def front(pts,t,half,flow=0,gate=1):
  step(band(y-ridge(pts),-half,half,2)*band(x,pts[0][0],pts[-1][0],2)*gate,t,1.9,flow)
 bright=lin(lum+.42*hue,.055,.21)
 light=lin(lum+.36*hue,.16,.38)
 warm=lin(gold+lum*.37,.04,.24)
 ice=lin(blue,.04,.16)
 ht=lin(hue,.02,.10)
 grain=patches(.8,9)
 z=np.zeros_like(y)
 T=z+min(34,cut[i+1]-cut[i]-12)+patches(1.7,45)
 F=z+10
 A=z.copy(); P=z.copy(); U=z.copy(); V=z.copy()
 beats=anchors[i]
 def hit(m,t,gain=.85,delay=0,attack=1.5,decay=3.):
  # t = measured attack in local frames. Align maximum change, not the peak.
  if not (1<=attack<=2.25 and 2<=decay<=3.8 and 0<=gain<=1.1):
   raise ValueError('检查局部强度和起落时长')
  t=t-.38+delay
  a=attack;d=decay
  m=sat(m)
  keep=m>.18
  k=sat((m-.02)/.48)
  choose(k,t+.23,1.7)
  A[keep]=(gain*m)[keep]
  P[keep]=np.broadcast_to(t+a-.35,x.shape)[keep]
  U[keep]=a;V[keep]=d
 def ribbon(pts,key,w=4,gate=1,gain=.85,delay=0):
  hit(band(y-ridge(pts),-w,w,1.3)*band(x,pts[0][0],pts[-1][0],1.4)*gate,key,gain,delay)
 def window(x0,y0,x1,y1,k,gate=1,gain=.92,delay=0):
  hit(rect(x0,y0,x1,y1,1.3)*gate,k,gain,delay)
 hot=lin(lum+.45*hue,.095,.38)
 amber=lin(gold+lum*.22,.025,.23)
 # BEGIN ROUTES
 raise ValueError('请按本县 grid 图填写 8 镜的灯路')
 # END ROUTES
 factor=.34+.19*lin(.25-lum,0,.25)
 factor*=shots[i].get('base',1.)
 def byte(a):return Image.fromarray(np.rint(a).clip(0,255).astype('uint8'))
 gray=byte(255*lum*factor+4).convert('RGB')
 end=cut[i+1]-cut[i]-7
 t0=np.maximum(0,np.minimum(T-F*.5,end-F))
 rgb=np.asarray(im,dtype='f')/255
 peak=byte((rgb+(.85*rgb+(.28*lin(lum+.3*hue,.055,.45))[...,None])*(1-rgb)*A[...,None])*255)
 return gray,im,byte(t0*4),byte(F*4),peak,byte(np.where(A>.001,P*4,255)),byte(np.rint(U*2)*10+np.rint(V*2))

def make(i,n,planes):
 t=n-cut[i]
 if i==8:return lettering(Image.new('RGB',(W,H),(7,9,15)),False,t/30+.05)
 gray,col,tm,span,hot,pk,kind=planes
 if t==0:im=gray
 elif n>=cut[i+1]-7:im=col
 else:
  v=np.arange(256,dtype='f')
  u=np.clip((4*t-v[None,:])/np.maximum(1,v[:,None]),0,1)
  lut=np.rint(u*u*(3-2*u)*255).astype('uint8')
  im=Image.composite(col,gray,Image.fromarray(lut[np.asarray(span),np.asarray(tm)]))
  dt=t-v[None,:]/4
  a=np.maximum(1,(v[:,None]//10)/2);d=np.maximum(1,(v[:,None]%10)/2)
  u=np.clip(np.where(dt<0,1+dt/(a+.35),1-dt/(d*1.95)),0,1)
  lut=np.rint(u*u*(3-2*u)*255*min(1,(cut[i+1]-7-n)/4)).astype('uint8')
  im=Image.composite(hot,im,Image.fromarray(lut[np.asarray(kind),np.asarray(pk)]))

 start,end,cx,cy=shots[i]['camera']
 # Smooth deceleration and a completely still final seven frames.
 u=min(1.,(n-cut[i])/(cut[i+1]-cut[i]-7))
 z=start+(end-start)*u*(2-u)
 return im.resize((W,H),Image.Resampling.BICUBIC,box=(W*cx*z,H*cy*z,W-W*(1-cx)*z,H-H*(1-cy)*z))
