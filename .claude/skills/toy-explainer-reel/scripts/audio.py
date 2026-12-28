import re,sys,os,subprocess,wave,numpy as np
src=open('anim.py').read(); a=src.index("SH=[(5,"); SH=eval(src[a+3:src.index("\nST=",a)])
ST=[sum(x[0] for x in SH[:i]) for i in range(len(SH)+1)]; D=ST[-1]; SR=44100; N=int(D*SR); t=np.arange(N)/SR; rng=np.random.default_rng(5); out=np.zeros(N)
def lp(x,f): X=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(X/(1+(q/f)**2),len(x))
def add(T,x,g): i=int(T*SR); x=x[:max(0,N-i)]; out[i:i+len(x)]+=g*x
hz=lambda m:440*2**((m-69)/12)
def pluck(m,d=.8):
    q=np.arange(int(d*SR))/SR; f=hz(m); return sum(np.sin(2*np.pi*f*k*q)*np.exp(-(4+3*k)*q)/k for k in(1,2,3,4))*np.minimum(1,q*500)
def noise(d,f1,f2,k): q=np.arange(int(d*SR))/SR; x=rng.normal(size=len(q)); return (lp(x,f2)-lp(x,f1))*np.exp(-k*q)
pop=lambda f=500:(lambda q:np.sin(2*np.pi*f*q*(1+4*q))*np.exp(-28*q))(np.arange(int(.2*SR))/SR)
sad=lambda T:ST[9]<=T<ST[11]; b=.27
CH=[(48,(60,64,67)),(45,(60,64,69)),(41,(60,65,69)),(43,(59,62,67))]; CS=[(45,(57,60,64)),(41,(57,60,65)),(38,(57,62,65)),(40,(56,59,64))]
MEL=[76,None,79,76,None,74,72,None,74,76,None,72,69,None,67,None]; i=0
while i*b<D-1.5:
    T=i*b; s=sad(T); c=(CS if s else CH)[(i//8)%4]
    if i%8==0: add(T,pluck(c[0],1.6),.22)
    if i%8==4 and not s: add(T,pluck(c[0]+7,1),.15)
    if s:
        if i%4==0: add(T,pluck(c[1][(i//4)%3]+12,1.8),.12)
    else:
        if i%2: [add(T+.012*k,pluck(n,.35),.055) for k,n in enumerate(c[1])]
        m=MEL[(i+5*(i//32))%16]
        if m and (i//32)%2: add(T,pluck(m,.6),.10)
        add(T,noise(.06,5000,11000,60),.05 if i%2 else .03)
    i+=1
for k in range(1,len(SH)): add(ST[k]-.12,noise(.35,400,3000,9),.16)
for k in range(5): add(ST[3]+.3+.45*k,pop(1300),.13)
fire=lp(rng.normal(size=N),900)*np.array([1 if ST[3]<=x<ST[5] else 0 for x in np.arange(0,D,.01)]).repeat(int(SR*.01))[:N] if int(D*100)*int(SR*.01)>=N else 0
out+=fire*.05
add(ST[7]+5.4,pluck(88,1.2),.3); add(ST[7]+5.5,pluck(95,1.4),.25)
for k in range(5): add(ST[8]+3.5+.07*k,pop(180+20*k),.4)
for k,m in enumerate((64,61,58,54)): add(ST[8]+7.8+.16*k,pluck(m,.7),.25)
add(ST[9]+.7,noise(.4,100,900,10),.5); add(ST[12]+.6,pluck(91,1.3),.22); add(ST[12]+.85,pluck(96,1.3),.2)
add(ST[13]+1.55,pop(240),.6)
for k,m in enumerate((72,76,79,84)): add(D-1.9+.09*k,pluck(m,1.6),.2)
out*=np.interp(t,[0,.05,D-.5,D],[0,1,1,0]); out/=abs(out).max(); out*=.7
if len(sys.argv)>1:
    vo=np.zeros(N)
    for k in range(len(SH)):
        f=f'{sys.argv[1]}/{k+1:02d}.wav'
        if not os.path.exists(f): print('missing',f); continue
        rd=lambda af:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',af,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True,check=True).stdout,np.int16)/32768
        x=rd('anull'); r=len(x)/SR/(SH[k][0]-.2)
        if r>1: x=rd(f'atempo={min(r,1.9):.3f}'); print(k+1,'sped',round(r,2))
        p=int((ST[k]+.1)*SR); x=x[:N-p]; vo[p:p+len(x)]+=x
    out=out*(1-.65*np.clip(lp(abs(vo),4)/.04,0,1))*.6+vo/abs(vo).max()*.88
out=np.clip(out,-.97,.97); w=wave.open('mix.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
ts=lambda x:f'0:{int(x//60):02d}:{x%60:05.2f}'
A="""[Script Info]
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: C,Inter ExtraBold,80,&H00FFFFFF,&H00100C0C,&H80000000,0,1,8,3,2,60,60,430
Style: N,Inter ExtraBold,40,&H00FFFFFF,&H00302020,&H80000000,0,3,12,0,8,60,60,150
[Events]
Format: Layer,Start,End,Style,Text
"""
A+=f"Dialogue: 0,{ts(ST[7])},{ts(ST[9])},N,Halimbawang kuwenta lang\n"
for k,(d,_,x) in enumerate(SH):
    ch=[];c=[]
    for w_ in x.split():
        c.append(w_)
        if len(' '.join(c))>=11 or w_.strip('"')[-1] in '.!?,:': ch.append(' '.join(c)); c=[]
    if c: ch.append(' '.join(c))
    q=(d-.2)/sum(len(z)+3 for z in ch); p=ST[k]+.1
    for z in ch: e=p+(len(z)+3)*q; A+=f"Dialogue: 1,{ts(p)},{ts(e)},C,{{\\fscx85\\fscy85\\t(0,80,\\fscx100\\fscy100)}}{z}\n"; p=e
open('cap.ass','w').write(A); open('vo_lines.txt','w').write('\n'.join(f'{k+1:02d} ({d}s): {x}' for k,(d,_,x) in enumerate(SH))); print('ok',D)
