"""Export with stock FFmpeg and verify decoded frames and audio."""
import argparse,json,subprocess,sys,wave,shutil
from pathlib import Path
import numpy as np
from PIL import Image
ap=argparse.ArgumentParser()
ap.add_argument('--name',required=True,help='filename stem, including version')
ap.add_argument('--audio',type=Path,default=Path(__file__).resolve().parents[1]/'assets/bed.wav')
args=ap.parse_args()

def require(ok,message):
 if not ok:raise SystemExit(message)
name=args.name
require(name and name not in ('.','..') and name==Path(name).name and name not in ['.','..'],'使用本地片名')
from setup import verify_rebuilds
verified_shots=json.loads(Path('film.json').read_text(encoding='utf-8'))['shots']
verify_rebuilds(verified_shots)
require(Path('beats.json').is_file() and all(len(q.get('checks',[]))>=2 for q in verified_shots),'请先完成节奏表和抽查标记')
project=Path('delivery')/name
require(not project.exists(),'已有同名交付，换版本后缀')
require(Path('cover.jpg').is_file() and Path('发布简介.txt').is_file(),'缺少封面或发布简介')
require(all((Path('frames')/f'f{i:03d}.jpg').is_file() for i in range(442)) and len(list(Path('frames').glob('f*.jpg')))==442,'帧不完整')
log=Path('qc')/name
log.mkdir(parents=True,exist_ok=False)
def run(*argv):
 subprocess.run(['ffmpeg','-v','error','-nostdin','-n',*map(str,argv)],check=True)
for tool in ('ffmpeg','ffprobe'):
 require(shutil.which(tool),f'缺少 {tool}，请安装并加入 PATH')
audio=args.audio.resolve()
require(audio.is_file(),'找不到已选音轨')
def samples(f):
 with wave.open(str(f)) as w:
  require(w.getframerate()==44100 and w.getnchannels()==2 and w.getsampwidth()==2,'请先准备44.1k立体声PCM16 WAV')
  return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f').reshape(-1,2).mean(1)

src=samples(audio)
require(abs(len(src)/44100-442/30)<.05,'配乐长度与本模板不符，应按新配乐重排')
movie=log/(name+'.mp4')
run('-framerate','30','-start_number','0','-i','frames/f%03d.jpg','-i',audio,
    '-map','0:v:0','-map','1:a:0','-t','14.733333','-vf','scale=out_color_matrix=bt709:out_range=tv',
    '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
    '-c:v','libx264','-crf','15','-c:a','aac','-b:a','192k','-movflags','+faststart',movie)
data=subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(movie)])
(log/'probe.json').write_bytes(data)
streams={s['codec_type']:s for s in json.loads(data)['streams']}
v,a=streams['video'],streams['audio']
from fractions import Fraction
require((v['width'],v['height'],Fraction(v['avg_frame_rate']),int(v['nb_frames']),v['codec_name'],a['channels'],a['codec_name'])==(1920,1080,30,442,'h264',2,'aac'),'尺寸、帧数或音轨错误')
check=log/'verify.wav'
run('-i',movie,'-vn','-ac','2','-ar','44100','-c:a','pcm_s16le',check)
dst=samples(check)
lags=[]
for n in (0,3,6,9,12):
 sl=slice(n*44100,(n+2)*44100)
 x,y=src[sl],dst[sl]
 if np.std(x)<1:continue
 cross=np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(x).conj())
 lags.append(int((cross.argmax()+44100)%88200-44100))
require(lags and max(map(abs,lags))<=735,'音轨偏移超过半帧')
from hold import check as verify_holds
verify_holds(movie,log)
print('偏移采样',lags)
from timing import check as verify_hits
review=verify_hits(movie,check,log/'timing.json')
require(not review,'复看对应位置，先修正节拍或定位再交付。')
project.mkdir(parents=True)
shutil.copyfile(movie,project/movie.name)
shutil.copyfile('cover.jpg',project/(name+'-封面.jpg'))
shutil.copyfile('发布简介.txt',project/(name+'-发布简介.txt'))
print(project,'请查看检查图和实际播放效果后再交付')
