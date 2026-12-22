#!/usr/bin/env python3
"""assemble.py PLAN.json OUT.mp4 --work DIR [--no-numbers]   (plan format: references/plan-format.md)"""
import argparse, hashlib, json, os, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ap=argparse.ArgumentParser(); ap.add_argument('plan'); ap.add_argument('out'); ap.add_argument('--work',required=True); ap.add_argument('--no-numbers',action='store_true')
args=ap.parse_args(); W=os.path.abspath(args.work); os.makedirs(W+'/seg',exist_ok=True); os.makedirs(W+'/txt',exist_ok=True)
plan=json.load(open(args.plan)); SONGS=json.load(open(plan['songs_file'])) if plan.get('songs_file') else {}
def duration(path): return float(sp.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path],capture_output=True,text=True,check=True).stdout)
def has_audio(path): return bool(sp.run(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=index','-of','csv=p=0',path],capture_output=True,text=True).stdout.strip())
jobs=[]; music=[]; T=0.0; titled=False
for part in plan['parts']:
    g=SONGS[part['song']] if part.get('song') else dict(f=None,bpm=120,t0=0,len=1e9)
    P=60/g['bpm']
    shots=[(c.get('title'),k,len(c['shots']),s) for c in part['chapters'] for k,s in enumerate(c['shots'])]
    beats=[max(4,2*round(s['sec']/P/2)) for *_,s in shots]
    def padded():                                   # every chapter starts on a bar
        b=beats[:]; pos=0
        for i,(_,k,_,_) in enumerate(shots):
            if k==0 and pos%4: b[i-1]+=4-pos%4; pos+=4-pos%4
            pos+=b[i]
        return b
    while sum(padded())>int((g['len']-g['t0'])/P):
        free=[i for i in range(len(beats)) if beats[i]>4 and not shots[i][3].get('sound') and not shots[i][3].get('caption')]
        if not free: sys.exit(f"part with song {part['song']} is longer than the song: remove shots")
        beats[max(free,key=lambda i:beats[i])]-=2
    b=padded()
    if sum(b)%4: b[-1]+=4-sum(b)%4
    edges=[0.0]; pos=0
    for n in b: pos+=n; edges.append(g['t0']+pos*P)
    L=min(g['len'],edges[-1]); edges[-1]=L
    for i,(title,k,n,s) in enumerate(shots):
        d=(round((T+edges[i+1])*30)-round((T+edges[i])*30))/30
        sources=s.get('panels') or [s]; clips=[]
        for c in sources:
            need=d*(30/29 if s.get('smooth') else 1)
            start=round(max(0,min(c.get('start',0),duration(c['clip'])-need-.05)),2)
            clips.append(dict(f=os.path.abspath(c['clip']),start=start,x=c.get('x',.5),audio=has_audio(c['clip'])))
        jobs.append(dict(clips=clips,split=bool(s.get('panels')),d=d,rotate=s.get('rotate'),smooth=bool(s.get('smooth')),
            sound=bool(s.get('sound')) or not g['f'],title=title if k==0 else None,big=False,caption=s.get('caption'),
            fin=k==0,fout=k==n-1,last=False))
        if k==0 and title and not titled: jobs[-1]['big']=titled=True
    music.append(dict(f=g['f'],d=(round((T+L)*30)-round(T*30))/30)); T+=L
jobs[-1]['last']=True

FONT=sp.run(['fc-match','-f','%{file}','sans:bold'],capture_output=True,text=True).stdout.strip()
def text_png(text,size,y):
    p=f"{W}/txt/{hashlib.md5(f'{text}|{size}|{y}'.encode()).hexdigest()[:10]}.png"
    f=ImageFont.truetype(FONT,size)
    try: f.set_variation_by_name('Bold')
    except (OSError,ValueError): pass
    size_=min(size,int(size*1800/max(1,f.getlength(text))))
    if size_<size: f=f.font_variant(size=size_)
    im=Image.new('RGBA',(1920,1080),(0,0,0,0))
    ImageDraw.Draw(im).text((960,y),text,font=f,fill=(0,0,0,255),anchor='mm'); im=im.filter(ImageFilter.GaussianBlur(14))
    im.putalpha(im.getchannel('A').point(lambda v:min(255,int(v*1.5))))
    ImageDraw.Draw(im).text((960,y),text,font=f,fill=(255,255,255,255),anchor='mm'); im.save(p); return p
FIT=("split[a][b];[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,gblur=sigma=14,eq=brightness=-0.12,scale=1920:1080,setsar=1[bg];"
     "[b]scale=1920:1080:force_original_aspect_ratio=decrease,setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
AF="aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo"
def render(j):
    key=json.dumps([j,[os.path.getmtime(c['f']) for c in j['clips']]])
    o=f"{W}/seg/{hashlib.md5(key.encode()).hexdigest()[:14]}.mkv"
    if os.path.exists(o): return o
    d=j['d']; n=len(j['clips']); a=['ffmpeg','-v','error','-y','-threads','3']; v=''; au=''
    for i,c in enumerate(j['clips']):
        a+=['-ss',str(c['start']),'-t',f'{d*1.05+.3}','-i',c['f']]
        au+=(f"[{i}:a]{AF}[q{i}];" if c['audio'] else f"anullsrc=r=48000:cl=stereo,atrim=end={d}[q{i}];")
    turn={'left':'transpose=2,','right':'transpose=1,',None:''}[j['rotate']]
    retime='setpts=N/(30*TB),' if j['smooth'] else ''
    if j['split']:
        w=1920//n//2*2
        for i,c in enumerate(j['clips']):
            v+=(f"[{i}:v]{turn}{retime}fps=30,scale=-2:1080,crop=w='min(iw,{w-4})':h=1080:x='clip(iw*{c['x']}-ow/2,0,iw-ow)':y=0,"
                f"pad={w}:1080:(ow-iw)/2:0:black,setsar=1[p{i}];")
        v+=''.join(f'[p{i}]' for i in range(n))+f'hstack={n},pad=1920:1080:(ow-iw)/2:0'
    else: v=f"[0:v]{turn}{retime}fps=30,{FIT}"
    au+=''.join(f'[q{i}]' for i in range(n))+(f'amix=inputs={n}:normalize=0,volume={1/n**.5:.2f}' if n>1 else 'anull')
    au+=(",loudnorm=I=-16:TP=-2:LRA=11,aresample=48000" if j['sound'] else ",volume=0")
    k=n
    for text,size,y in ((j['title'],220 if j['big'] else 160,540),(j['caption'],80,920)):
        if not text: continue
        a+=['-loop','1','-framerate','30','-t',f'{d}','-i',text_png(text,size,y)]
        v+=f"[m{k}];[{k}:v]format=rgba,fade=t=in:st=0.4:d=0.6:alpha=1,fade=t=out:st={d-0.8:.2f}:d=0.6:alpha=1[t{k}];[m{k}][t{k}]overlay"; k+=1
    fo=1.5 if j['last'] else 0.4
    if j['fin']: v+=',fade=t=in:st=0:d=0.4'
    if j['fout']: v+=f',fade=t=out:st={d-fo:.3f}:d={fo}'
    v+=f",tpad=stop_mode=clone:stop_duration=1,trim=end_frame={round(d*30)},format=yuv420p[v]"
    ai,ao=(0.4 if j['fin'] else 0.08),(fo if j['fout'] else 0.08)
    au+=f",apad,atrim=end={d},afade=t=in:d={ai},afade=t=out:st={d-ao:.3f}:d={ao}[a]"
    r=sp.run(a+['-filter_complex',v+';'+au,'-map','[v]','-map','[a]','-c:v','libx264','-preset','fast','-crf','19','-g','60','-c:a','pcm_s16le',o+'.tmp.mkv'],capture_output=True,text=True)
    if r.returncode: print('FAIL',j['clips'][0]['f'],r.stderr[:800]); return None
    os.rename(o+'.tmp.mkv',o); return o
with ThreadPoolExecutor(max(1,(os.cpu_count() or 4)//3)) as pool: segments=list(pool.map(render,jobs))
if None in segments: sys.exit(1)

open(W+'/list.txt','w').write(''.join("file '%s'\n"%s.replace("'",r"'\''") for s in segments))
def stamp(t): return f"{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}"
ass=["[Script Info]","PlayResX: 1920","PlayResY: 1080","[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV",
     "Style: N,Sans,56,&H0000FFFF,&H50000000,&H50000000,1,3,8,0,1,64,64,52","[Events]","Format: Layer,Start,End,Style,Text"]
t=0.0; duck=[]; lines=[]
for num,j in enumerate(jobs,1):
    if j['title']: lines.append(f"\n== {j['title']}")
    src=' | '.join(f"{os.path.basename(c['f'])} @{c['start']}s" for c in j['clips'])
    lines.append(f"{num:3d}.  {int(t//60)}:{t%60:04.1f}  {src}  {j['d']:.1f}s{'  [sound]' if j['sound'] else ''}")
    ass.append(f"Dialogue: 0,{stamp(t)},{stamp(t+j['d'])},N,{num}")
    if j['sound']: duck.append((t,t+j['d']))
    t+=j['d']
out=os.path.abspath(args.out)
open(os.path.splitext(out)[0]+'.shots.txt','w').write('\n'.join(lines)+'\n')
open(W+'/numbers.ass','w').write('\n'.join(ass)+'\n')
def pcm(cmd): return sp.run(['ffmpeg','-v','error']+cmd+['-ac','2','-ar','48000','-f','s16le','-'],capture_output=True,check=True).stdout
with open(W+'/original.raw','wb') as f:
    for s in segments: f.write(pcm(['-i',s,'-map','0:a']))
with open(W+'/music.raw','wb') as f:
    for k,m in enumerate(music):
        size=round(m['d']*48000)*4; data=b''
        if m['f']:
            fo=min(3 if k==len(music)-1 else 1.5,m['d'])
            data=pcm(['-i',m['f'],'-af',f"loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,apad,atrim=end={m['d']},afade=t=in:d=0.05,afade=t=out:st={m['d']-fo}:d={fo}"])
        f.write(data[:size].ljust(size,b'\0'))
env='+'.join(f"clip((t-{a-0.4:.2f})/0.4,0,1)*clip(({b+0.4:.2f}-t)/0.4,0,1)" for a,b in duck) or '0'
graph=("[0:v]setpts=N/(30*TB)"+('' if args.no_numbers else ",subtitles=numbers.ass")+"[v];"
       f"[2:a]volume='0.9-0.68*clip({env},0,1)':eval=frame[m];[m][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.84:level=false[a]")
open(W+'/graph.txt','w').write(graph)          # a long film makes this too big for some command lines
raw=['-f','s16le','-ar','48000','-ac','2','-i']
tmp=out+'.tmp.mp4'
r=sp.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','list.txt',*raw,'original.raw',*raw,'music.raw',
    '-filter_complex_script','graph.txt','-map','[v]','-map','[a]','-r','30','-c:v','libx264','-preset','medium','-crf','20','-profile:v','high','-level:v','4.0',
    '-maxrate','12M','-bufsize','12M','-refs','3','-bf','2','-g','30','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',tmp],cwd=W)
if r.returncode: sys.exit(1)
os.replace(tmp,out); print(len(jobs),'shots,',round(t,1),'s ->',out)
