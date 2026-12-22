#!/usr/bin/env python3
"""beats.py OUT.json SONG... : constant-tempo beat grid (BPM, first downbeat) per song. Stdlib + ffmpeg.
Assumes steady 4/4 and 80-160 BPM; merges into an existing OUT.json."""
import sys, os, json, math, array, subprocess as sp
def envelope(path, af):
    x=array.array('h',sp.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','8000','-af',af,'-f','s16le','-'],capture_output=True,check=True).stdout)
    e=[math.log10(1+sum(map(abs,x[i:i+80]))/80) for i in range(0,len(x)-80,80)]
    return [max(0,e[i]-e[i-2]) if i>1 else 0 for i in range(len(e))]
out=json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
for path in sys.argv[2:]:
    low=envelope(path,'lowpass=f=150'); full=envelope(path,'highpass=f=30')
    on=[a+.6*b for a,b in zip(low,full)]; N=len(on)
    def score(bpm,phase):
        P=6000/bpm; n=int((N-phase-1)/P)
        return sum(on[int(phase+k*P+.5)] for k in range(n))/n
    _,bpm,phase=max((score(b/5,p),b/5,p) for b in range(400,801) for p in range(0,int(30000/b),2))
    P=60/bpm; ph=phase/100
    bar=max(range(4),key=lambda o:sum(low[int((ph+k*P)*100+.5)] for k in range(o,int((N/100-ph)/P)-1,4)))
    out[os.path.basename(path)]=dict(f=os.path.abspath(path),bpm=bpm,t0=round(ph+bar*P,3),len=N/100)
    print(os.path.basename(path),'bpm',bpm,'first downbeat',round(ph+bar*P,2),'length',N/100)
json.dump(out,open(sys.argv[1],'w'),indent=1)
