"""Prepare an editable county project, without writing into the skill."""
from pathlib import Path
import json,sys,shutil
from PIL import Image,ImageDraw,ImageOps
ROOT=Path(__file__).resolve().parents[1]
def setup():
 folder=Path.cwd()
 if folder==ROOT or ROOT in folder.parents: raise SystemExit('请在单独项目目录执行')
 if not (folder/'film.json').exists():
  meta={'county':'','province':'','pinyin':'','series':'','shots':[
   dict(original='',rebuild=dict(tool='',prompt='',review=''),file='',landmark='',source='',reason='',detail=[],crop=None,saturation=1.0,checks=[],camera=[.0,.035,.5,.5])
   for _ in range(8)]}
  (folder/'film.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf-8')
 if not (folder/'scene.py').exists():shutil.copyfile(ROOT/'assets/scene.py',folder/'scene.py')
 if not (folder/'beats.json').exists():shutil.copyfile(ROOT/'assets/beats.json',folder/'beats.json')
 print('film.json  scene.py  beats.json')
def verify_rebuilds(shots):
 import hashlib
 def digest(path):
  with Image.open(path) as img:
   pix=ImageOps.exif_transpose(img).convert('RGB')
   return hashlib.sha256(pix.tobytes()).digest()
 if len(shots)!=8:raise ValueError('需要八个实景镜头')
 originals=set();outputs=set()
 for i,q in enumerate(shots):
  r=q.get('rebuild') or {}
  if not q.get('original') or r.get('tool')!='imagegen' or not r.get('review','').strip():
   raise ValueError(f'镜号{i}缺原图、AI 重建或逐张比对记录')
  if not Path(r.get('prompt','')).is_file() or not Path(r['prompt']).read_text(encoding='utf-8').strip():
   raise ValueError(f'镜号{i}缺重建提示词')
  originals.add(digest(q['original']))
  pic=digest(q['file'])
  if pic in outputs:raise ValueError(f'镜号{i}重复使用重建图')
  outputs.add(pic)
 if outputs & originals:raise ValueError('成片输入中有原图，请逐张 AI 重建')
 print('已检查 8 组原图、重建图及比对记录')
def crop(entry):
 if not entry.get('file'):raise ValueError('先填写 file 图片路径')
 with Image.open(entry['file']) as src:
  im=ImageOps.exif_transpose(src).convert('RGB')
  if entry.get('crop'):
   x,y,w,h=entry['crop']
   if x<0 or y<0 or x+w>im.width or y+h>im.height or min(w,h)<1:raise ValueError('取景越界 '+entry['file'])
   im=im.crop((x,y,x+w,y+h))
  w,h=im.size;w,h=min(w,round(h*16/9)),min(h,round(w*9/16))
  return ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS)
def sheet():
 # Accept any number of candidates, before or after the final eight are selected.
 file=Path(sys.argv[2] if len(sys.argv)>2 else 'film.json')
 entries=json.loads(file.read_text(encoding='utf-8'))['shots']
 if not entries:raise SystemExit('没有候选图片')
 for j in range(0,len(entries),8):
  rows=entries[j:j+8];page=Image.new('RGB',(1280,390*((len(rows)+1)//2)),'#101119')
  for n,row in enumerate(rows):
   src=crop(row);x=n%2*640;y=n//2*390
   im=src.resize((640,360),Image.Resampling.LANCZOS)
   page.paste(im,(x,y))
   d=ImageDraw.Draw(page)
   zoom=max(row.get('camera',[0,0])[:2]); effective=int(src.width*(1-zoom))
   d.text((x+8,y+367),f'{j+n:02d}' if not row.get('rebuild',{}).get('review') else '%02d    %dx%d    min width %d    %s'%(j+n,*src.size,effective,'CHECK 1:1' if effective<1920 else ''))
   g=ImageDraw.Draw(im,'RGBA')
   for u in range(0,640,40):
    for v in range(0,360,40):
     g.point((u,v),'white')
     if u%80==0 and v%80==0:g.text((u,v),f'{u},{v}',fill=(255,255,255,170),stroke_width=1,stroke_fill=(0,0,0,110))
   im.save('grid-%02d.png'%(j+n))
  page.save('sheet-%02d.jpg'%(j//8),quality=95)
if __name__=='__main__':
 if sys.argv[1:] and sys.argv[1]=='sheet':sheet()
 else:setup()
