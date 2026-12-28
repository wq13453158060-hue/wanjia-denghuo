"""Check moving regions against measured percussion, using rendered frames or decoded MP4."""
import argparse,json,subprocess,shutil,wave
from pathlib import Path
import numpy as np
from PIL import Image

CUT=[0,50,100,152,203,255,306,358,411,442]

def trace(path):
 with wave.open(str(path)) as w:
  if (w.getframerate(),w.getnchannels(),w.getsampwidth())!=(44100,2,2):
   raise ValueError('需44.1kHz PCM16立体声')
  a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).mean(1)
 if abs(len(a)/1470-442)>1.5:raise ValueError('音轨与442帧不匹配')
 wins=np.lib.stride_tricks.sliding_window_view(np.pad(a,(735,735)),1470)[::147]
 spectra=np.abs(np.fft.rfft(wins*np.hanning(1470)))[:,3:460]
 flux=(np.diff(spectra,axis=0).clip(0)**.64).sum(1)
 if flux.max()<1:raise ValueError('无可用音头')
 return flux/flux.max()

def frames(movie,needed):
 if not movie:
  for n in sorted(needed):
   with Image.open(f'frames/f{n:03d}.jpg') as im:
    yield n,np.asarray(im.resize((1280,720)))
  return
 ffmpeg=shutil.which('ffmpeg')
 if not ffmpeg:raise ValueError('找不到 FFmpeg')
 size=1280*720*3
 with subprocess.Popen([ffmpeg,'-nostdin','-v','error','-i',str(movie),'-vf','scale=1280:720','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) as proc:
  for n in range(CUT[-1]):
   data=proc.stdout.read(size)
   if len(data)!=size:raise ValueError('解码帧不足')
   if n in needed:yield n,np.frombuffer(data,'uint8').reshape((720,1280,3))
  if proc.stdout.read() or proc.wait():raise ValueError('检查帧数或解码器')

def check(movie,audio,report):
 flux=trace(audio)
 anchors=json.loads(Path('beats.json').read_text(encoding='utf-8'))
 shots=json.loads(Path('film.json').read_text(encoding='utf-8'))['shots']
 if len(anchors)!=8 or len(shots)!=8:raise ValueError('需要8镜及其音头')
 jobs={}; results=[]
 for i,shot in enumerate(shots):
  lo,hi=CUT[i:i+2]
  checks=shot.get('checks',[])
  if len({c[0] for c in checks})<2:raise ValueError(f'镜号{i}请标至少两个不同击点的实物位置 checks')
  for k,X,Y in checks:
   if not (0<=k<len(anchors[i]) and 0<=X<640 and 0<=Y<360):raise ValueError(f'镜号{i}抽查标记越界')
   t=lo+anchors[i][k]
   if not lo<t<hi-7:raise ValueError('抽查音头须在镜内、定格前')
   p=round(t*10)
   ix=int(np.argmax(flux[p-9:p+10]))+p-9
   row=dict(shot=i,beat=k,xy=[X,Y],audio_frame=round((ix+.5)/10,2),strength=round(float(flux[ix]),3),levels=[])
   results.append(row)
   s,e,cx,cy=shot['camera']
   for n in range(max(lo,round(t)-4),min(hi,round(t)+10)):
    u=min(1,(n-lo)/(hi-lo-7));z=s+(e-s)*u*(2-u)
    xx=round((X-640*cx*z)*2/(1-z));yy=round((Y-360*cy*z)*2/(1-z))
    if not (9<=xx<=1271 and 10<=yy<=710):raise ValueError(f'镜号{i} 抽查点 {X,Y} 离开画面')
    jobs.setdefault(n,[]).append((row,xx,yy))
 for n,im in frames(movie,jobs):
  for row,x,y in jobs[n]:
   sub=im[y-10:y+10,x-9:x+9]
   light=np.sort((sub@[.299,.587,.114]).ravel())[-90:].mean()
   row['levels'].append([n,round(float(light),2)])
 bad=[]
 for row in results:
  t=row['audio_frame']
  n,y=np.array(row['levels']).T
  # Identify the largest increase near the marked object, including the adjacent short strike.
  d=np.diff(y); centers=n[1:]-.5
  j=int(np.argmax(np.where(abs(centers-t)<=3.6,d,-np.inf)))
  delta=float(centers[j]-t)
  peak=float(max(y[j+1:j+5]))
  row.update(delta_frames=round(delta,2),rise=round(float(d[j]),2),peak=peak,settled=float(y[-1]))
  if abs(delta)>1.001 or d[j]<10 or row['strength']<.065:
   bad.append((row['shot'],row['beat'],row['xy'],row['delta_frames'],row['rise'],row['strength']))
 report.write_text(json.dumps(dict(decoded=bool(movie),points=results,review=bad),ensure_ascii=False,indent=1))
 print('实测点数',len(results),'需复查(镜号,拍号,位置,偏差帧,亮度增量,音头强度)',bad)
 return bad

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--movie',type=Path)
 p.add_argument('--audio',type=Path,required=True)
 p.add_argument('--out',type=Path,default=Path('timing.json'))
 args=p.parse_args()
 if check(args.movie,args.audio,args.out):raise SystemExit(1)
