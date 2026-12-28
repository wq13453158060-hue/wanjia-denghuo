"""Generate proof frames, native-scale detail pairs and final 30 fps sequence."""
import argparse,importlib.util,json,sys,multiprocessing as mp
from pathlib import Path
from PIL import Image,ImageDraw
from setup import crop, verify_rebuilds
import numpy as np

def load_scene():
 spec=importlib.util.spec_from_file_location('local_scene',Path.cwd()/'scene.py')
 obj=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(obj)
 return obj

def run(task):
 i,mode=task
 m=load_scene()
 lo,hi=m.cut[i:i+2]
 if i==8:
  for n in range(lo,hi):
   f=m.make(i,n,None)
   if mode=='render':f.save(f'frames/f{n:03d}.jpg',quality=98,subsampling=0)
  f.resize((640,360)).save('title.png')
  return
 shot=m.shots[i]
 maps=m.plan(i)
 first=hi-7
 ref=m.make(i,first,maps)
 last=m.make(i,hi-1,maps)
 if ref.tobytes()!=last.tobytes():raise ValueError(f'第{i}镜最后7帧不稳定')
 if hasattr(m,'anchors'):
  origin=m.source(i).resize((1920,1080),Image.Resampling.LANCZOS)
  _,z,cx,cy=shot['camera']
  target=origin.resize(origin.size,Image.Resampling.BICUBIC,box=(1920*cx*z,1080*cy*z,1920-1920*(1-cx)*z,1080-1080*(1-cy)*z))
  if target.tobytes()!=last.tobytes():raise ValueError(f'第{i}镜收尾与同构图调色底片不一致')
 if i==0:m.lettering(last.copy(),True).save('cover.jpg',quality=98,subsampling=0)
 if mode=='render':
  for n in range(lo,hi):
   f=last if n>=first else m.make(i,n,maps)
   f.save(f'frames/f{n:03d}.jpg',quality=98,subsampling=0)
 strip=Image.new('RGB',(320*5,180))
 for j,t in enumerate([6,17,30,hi-lo-11,hi-lo-1]):
  strip.paste(m.make(i,lo+t,maps).resize((320,180),Image.Resampling.LANCZOS),(j*320,0))
 strip.save(f'proof/{i}.jpg',quality=94)
 # Match the exact final crop before comparing detail. No sharpening on the source.
 _,z,cx,cy=shot['camera']
 base=crop(shot).resize((1920,1080),Image.Resampling.LANCZOS)
 base=base.resize(base.size,Image.Resampling.BICUBIC,box=(1920*cx*z,1080*cy*z,1920*(1-(1-cx)*z),1080*(1-(1-cy)*z)))
 xx,yy=shot['detail']
 X=int(np.clip(3*(xx-640*cx*z)/(1-z)-256,0,1408));Y=int(np.clip(3*(yy-360*cy*z)/(1-z)-144,0,792))
 pair=Image.new('RGB',(1024,288))
 for j,f in enumerate([base,last]):pair.paste(f.crop((X,Y,X+512,Y+288)),(j*512,0))
 pair.save(f'proof/detail-{i}.png')
 last.save(f'proof/last-{i}.png')
 print(i,shot['landmark'],'stable',hi-first,flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['preview','render']);p.add_argument('indices',type=int,nargs='*');p.add_argument('--jobs',type=int,default=2)
 a=p.parse_args(); m=load_scene();cfg=m.config
 if len(m.shots)!=8 or not all(cfg.get(k,'').strip() for k in ['county','province','pinyin']):p.error('需片名、省份、拼音和八个实景')
 verify_rebuilds(m.shots)
 if a.mode=='render' and a.indices:p.error('整片输出不能少镜头')
 if len({(str(Path(q['file']).resolve()),str(q.get('crop'))) for q in m.shots})!=8:p.error('取景重复')
 for i,q in enumerate(m.shots):
  if not all(q.get(k,'').strip() for k in ['source','landmark','reason']):p.error(f'{i} 缺来源、地标或灯路说明')
  if not Path(q['file']).is_file():p.error('图片缺失 '+q['file'])
  if len(q.get('detail',[]))!=2:p.error(f'{i} 请标出检查纹理的主体位置 detail')
  if hasattr(m,'anchors') and a.mode=='render' and len({v[0] for v in q.get('checks',[])})<2:
   p.error(f'{i} 请标至少两拍的实物检查点')
  s,e,cx,cy=q['camera']
  if not (0<=s<.4 and 0<=e<.4 and 0<=cx<=1 and 0<=cy<=1):p.error('取景参数越界')
 if a.mode=='render':
  if any(Path('frames').glob('f*.jpg')):p.error('已有帧序列。请使用独立版本目录。')
  Path('frames').mkdir(exist_ok=True)
 Path('proof').mkdir(exist_ok=True)
 ids=a.indices or list(range(9))
 if min(ids)<0 or max(ids)>8:p.error('镜号 0 至 8')
 with mp.get_context('spawn').Pool(min(4,max(1,a.jobs))) as pool:
  pool.map(run,[(i,a.mode) for i in ids])
 if not a.indices:
  sheet=Image.new('RGB',(1600,1440))
  for i in range(8):sheet.paste(Image.open(f'proof/{i}.jpg'),(0,i*180))
  sheet.save('proof/all.jpg',quality=94)
if __name__=='__main__':main()
