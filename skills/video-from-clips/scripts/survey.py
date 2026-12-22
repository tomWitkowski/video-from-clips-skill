#!/usr/bin/env python3
"""survey.py WORK DIR... -> WORK/clips.json + WORK/sheets/*.jpg
survey.py WORK --dense CLIP START END N -> WORK/dense.jpg"""
import sys, os, json, glob, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
def run(a): sp.run(['ffmpeg','-v','error','-y']+a, check=True)
def grid(shots, out, cols):
    a=[]; f=''
    for i,(clip,t,label) in enumerate(shots):
        label=''.join(c for c in label if c.isalnum() or c in ' #._@-')
        a+=['-ss',f'{t:.2f}','-i',clip]
        f+=(f"[{i}:v]trim=end_frame=1,scale=240:180:force_original_aspect_ratio=decrease,pad=240:180:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"drawtext=text='{label}':fontsize=13:fontcolor=yellow:box=1:boxcolor=black@0.7:x=2:y=2[a{i}];")
    n=len(shots)
    if n==1: f=f[:-5]
    else:
        lay='|'.join(f'{(i%cols)*240}_{(i//cols)*180}' for i in range(n))
        f+=''.join(f'[a{i}]' for i in range(n))+f'xstack=inputs={n}:layout={lay}:fill=black'
    run(a+['-filter_complex',f.rstrip(';'),'-frames:v','1',out])
def probe(path):
    j=json.loads(sp.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path],capture_output=True,text=True).stdout or '{}')
    try:
        v=next(s for s in j['streams'] if s['codec_type']=='video')
        return dict(f=path,dur=float(j['format']['duration']),w=v['width'],h=v['height'],fps=v['avg_frame_rate'],
                    rot=next((int(x['rotation']) for x in v.get('side_data_list',[]) if 'rotation' in x),0),
                    audio=any(s['codec_type']=='audio' for s in j['streams']))
    except (KeyError,StopIteration,ValueError): print('UNREADABLE',path)
def main():
    W=os.path.abspath(sys.argv[1]); os.makedirs(W+'/sheets',exist_ok=True)
    if sys.argv[2]=='--dense':
        clip,a,b,n=sys.argv[3],float(sys.argv[4]),float(sys.argv[5]),int(sys.argv[6])
        ts=[a+(b-a)*(k+.5)/n for k in range(n)]
        grid([(clip,t,f'@{t:.1f}') for t in ts],W+'/dense.jpg',min(6,n)); return print(W+'/dense.jpg')
    files=[f for d in sys.argv[2:] for f in glob.glob(os.path.join(os.path.abspath(d),'**','*'),recursive=True)
           if f.lower().endswith(('.mp4','.mov','.mkv','.m4v','.avi','.3gp'))]
    files.sort(key=os.path.basename)
    with ThreadPoolExecutor(8) as p: clips=[c for c in p.map(probe,files) if c and c['dur']>0.5]
    for i,c in enumerate(clips): c['i']=i
    json.dump(clips,open(W+'/clips.json','w'),indent=1)
    for s in range(0,len(clips),8):
        group=clips[s:s+8]
        def shots(c): return [(c['f'],c['dur']*(k+.5)/8,(f"#{c['i']} {os.path.basename(c['f'])[:18]} " if k==0 else '')+f"@{c['dur']*(k+.5)/8:.0f}") for k in range(8)]
        grid([x for c in group for x in shots(c)],f'{W}/sheets/{s//8:03d}.jpg',8)
    print(len(clips),'clips,',round(sum(c['dur'] for c in clips)/60,1),'min; sheets in',W+'/sheets')
main()
