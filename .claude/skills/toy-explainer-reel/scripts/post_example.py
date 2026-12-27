import numpy as np,wave,re,sys
SR=44100;D=50;N=SR*D;rng=np.random.default_rng(3);t=np.arange(N)/SR
SH=dict(A=(0,6),B=(6,11),C=(11,17),D=(17,23),E=(23,34),F=(34,38),G=(38,44),H=(44,50))
L=dict(A="Bagyo sa dagat. At ang ilaw ng parola ni Lola Ising? Parang kandila lang.",B="Si Mang Tonyo, paikot-ikot na. Hindi niya makita ang mga bato!",C="Sabi ni Lola: Kailangan ko ng mas malaking lente!",D="Dumating ang lente. Sobrang kapal, sobrang bigat. Ayun, bumigay ang sahig!",E="Pero heto ang sikreto: ang kurba lang ng salamin ang bumabaluktot sa ilaw. Kaya tinanggal ang makapal na gitna, at itinira ang mga kurba. Manipis na, diretso pa rin ang sinag!",F="Fresnel lens ang tawag diyan. Unang ginamit sa parola noong 1823!",G="Isang ilaw, abot hanggang laot. Nakita ni Mang Tonyo ang daan pauwi!",H="Kumatok siya kay Lola. Salamat po! Pero puwedeng pakihinaan? Hindi ako makatulog!")
def lp(x,fc):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X/(1+(f/fc)**2),len(x))
def env(pts): return np.interp(t,*zip(*pts))
out=np.zeros(N); n=rng.normal(size=N)
storm=env([(0,1),(11,1),(11.2,.25),(23,.25),(23.2,0),(34,0),(34.2,.2),(38,.2),(38.2,.8),(44,.7),(44.2,.45),(50,.4)])
out+=storm*(lp(n,700)*.35*(.65+.35*np.sin(2*np.pi*t/5.2))+(n-lp(n,3500))*.012)
def add(at,x,g=1):
    i=int(at*SR); x=x[:max(0,N-i)]; out[i:i+len(x)]+=g*x
def mar(f,d=.7):
    q=np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*f*q)*np.exp(-6*q)+.3*np.sin(2*np.pi*3.93*f*q)*np.exp(-16*q))*np.minimum(1,q*400)
def boom(d=2.5,fc=130):
    q=np.arange(int(d*SR))/SR; x=lp(rng.normal(size=len(q)),fc); return x/abs(x).max()*np.exp(-2*q)*np.minimum(1,q*60)
hz=lambda m:440*2**((m-69)/12)
beat=.25; pat_min=[57,64,60,64,62,64,60,59]; pat_maj=[60,67,64,69,67,64,62,64]
bas=[45,41,48,43]
i=0
while i*beat<D-1.2:
    T=i*beat; maj=T>=23; p=(pat_maj if maj else pat_min)[(i*3+i//8)%8]; g=.11 if not 34<=T<44 else .16
    if i%8 not in(3,6): add(T,mar(hz(p+(12 if 34<=T<44 else 0))),g)
    if i%4==0: q=np.arange(int(.9*SR))/SR; add(T,np.sin(2*np.pi*hz(bas[(i//8)%4]+(3 if maj else 0))*q)*np.exp(-3*q),.2)
    if T>=34 and T<44 and i%2==0: add(T,(lambda z:(z-lp(z,5000))*np.exp(-np.arange(len(z))/SR*45))(rng.normal(size=4000)),.05)
    i+=1
add(2.6,boom(),.8); add(9.6,boom(),.7); add(20,boom(1.6,300),1.0)
for k in range(9): add(26.8+.12*k,mar(hz(72+[0,2,4,7,9,12,14,16,19][k]),.5),.14)
for k,m in enumerate((60,64,67,72,76)): add(34.8+.06*k,mar(hz(m+12),1.6),.2)
for k in range(3): add(44.4+.17*k,boom(.25,400),.55)
out*=env([(0,0),(.15,1),(48.6,1),(50,0)])
vo=None
if len(sys.argv)>1:   # directory with A.wav..H.wav
    import subprocess
    vo=np.zeros(N)
    for k,(a,b) in SH.items():
        def rd(af): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{sys.argv[1]}/{k}.wav','-af',af,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True,check=True).stdout,np.int16)/32768
        x=rd('anull'); r=len(x)/SR/(b-a-.3)
        if r>1: x=rd(f'atempo={r:.4f}'); print(k,'sped up',round(r,2))
        i0=int((a+.15)*SR); x=x[:N-i0]; vo[i0:i0+len(x)]+=x
    e=lp(abs(vo),4); out*=1-.6*np.clip(e/ .04,0,1); 
out/=abs(out).max(); out*=.55 if vo is None else .4
if vo is not None: out=out+vo/abs(vo).max()*.85
out=np.tanh(out*1.1)/np.tanh(1.1)*.92
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((out*32767).astype(np.int16).tobytes())
def ts(x): return f'0:{int(x//60):02d}:{x%60:05.2f}'
A="""[Script Info]
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: C,Inter ExtraBold,74,&H00CFE6F3,&H00401C22,&H80000000,0,1,7,2,2,70,70,400
Style: T,Inter ExtraBold,96,&H0047B3FF,&H00401C22,&H80000000,0,1,8,3,8,70,70,230
[Events]
Format: Layer,Start,End,Style,Text
"""
A+=f"Dialogue: 0,{ts(.2)},{ts(3.4)},T,{{\\fad(150,250)}}Ang Parola\\Nni Lola Ising\n"
for k,(a,b) in SH.items():
    ch=[];c=[]
    for w_ in L[k].split():
        c.append(w_)
        if len(' '.join(c))>=13 or w_[-1] in '.!?,:': ch.append(' '.join(c)); c=[]
    if c: ch.append(' '.join(c))
    tot=sum(len(x)+3 for x in ch); p=a+.15; d=(b-a-.35)/tot
    for x in ch: q=p+(len(x)+3)*d; A+=f"Dialogue: 1,{ts(p)},{ts(q)},C,{{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{x}\n"; p=q
open('cap.ass','w').write(A)
open('vo_script.txt','w').write('\n'.join(f'{k} ({b-a}s): {L[k]}' for k,(a,b) in SH.items()))
