"""Original stereo score, effects and narration mix. Inputs: 48 kHz mono voice/0..5.wav."""
import wave
import numpy as np
rate=48000
rng=np.random.default_rng(1260)
tau=2*np.pi
bed=np.zeros((42*rate,2))
speech=np.zeros_like(bed)
def time(d):
    return np.arange(round(d*rate))/rate
def put(start,sound,pan=0,dst=bed):
    i=round(start*rate)
    n=min(len(sound),len(dst)-i)
    if n>0:
        dst[i:i+n]+=sound[:n,None]*np.sqrt([1-pan,1+pan])
def mist(t,width):
    noise=rng.normal(size=len(t))
    f=np.cumsum(noise)
    return (f-np.roll(f,width))/np.sqrt(width)
def freq(n):
    return 440*2**((n-69)/12)
def hit(start,power):
    t=time(2.9)
    boom=np.sin(tau*(37*t+7*(1-np.exp(-24*t))))*np.exp(-2.6*t)
    put(start,power*(.88*boom+.24*np.sin(tau*(69*t+1-np.exp(-15*t)))*np.exp(-3*t)))
    for side in [-.68,.68]:
        put(start,power*(mist(t,15)*.14*np.exp(-7*t)+mist(t,260)*.11*np.exp(-1.9*t)),side)
    for j in range(5):
        put(start,power*.035*np.sin(tau*(621+j*398.2)*t)*np.exp(-t*(3+j)),rng.uniform(-1,1))
def swell(end,length,level):
    t=time(length)
    for side in [-.8,.8]:
        env=(t/length)**3
        put(end-length,level*env*(mist(t,62)*.12+mist(t,7)*.036+np.sin(tau*(110*t+60*t*t/length+side*t))*.07),side)
for pos,power in [(0,.63),(4,.75),(7,1.35),(10.5,1),(12,.64),(13,.6),(14.5,1),(18.5,1.25),(22,.75),(24.5,.8),(25.5,1),(28,1.3),(30,.95),(32,1),(33,.82),(34.5,1.35),(40,.59)]:
    if pos:swell(pos,1.88 if power>1 else .56,power)
    hit(pos,power)
# Sustained string/brass layers and bowed bass
for start,end,notes in [(0,4,[26,38,45,64]),(4,7,[22,41,50,57]),(7,10.5,[26,45,53,64]),(10.5,14.5,[22,41,50,65]),(14.5,18.5,[24,43,52,62]),(18.5,22,[26,45,53,69]),(22,25.5,[29,48,57,72]),(25.5,28,[21,40,55,64]),(28,30,[22,41,53,69]),(30,32,[24,43,55,67]),(32,34,[25,45,52,70]),(34.5,41.9,[26,45,53,64,69])]:
    t=time(end-start+.85)
    env=np.minimum(1,t/.38)*np.clip((end-start+.85-t)/1.1,0,1)
    for i,note in enumerate(notes):
        for side in [-.69,.69]:
            phase=tau*freq(note)*t*(1+.002*side)+.06*np.sin(tau*4.4*t+side)
            brass=sum(np.sin(j*phase)/j**1.18 for j in range(1,9))
            put(start,env*brass*(.135 if i==0 else .041)*(.76+.24*np.cos(4*np.pi*t)),side)
    if start<10:continue
    for j,pos in enumerate(np.arange(start,end,.25 if start>=28 else .5)):
        u=time(.6)
        note=notes[[1,2,3,2,1,2,1,3][j%8]]+12
        put(pos,.11*np.sin(tau*freq(note)*u)*np.exp(-9*u)*np.minimum(1,u*80),(-1)**j*.61)
        put(pos,.051*(mist(u,3)+np.sin(tau*(1370+65*j)*u))*np.exp(-84*u),rng.uniform(-.85,.85))
for i,pos in enumerate([.33,4.42,14.69,19.5,27.65,35.26]):
    with wave.open(f'voice/{i}.wav') as wav:
        assert wav.getframerate()==rate and wav.getnchannels()==1
        v=np.frombuffer(wav.readframes(wav.getnframes()),'<i2')/32768
    v=.41*np.tanh(.36*v/np.sqrt(np.mean(v*v)))
    put(pos,v,0,speech)
    for j in range(10):put(pos+.077+j*.047,v*.058*.82**j,(-1)**j*.6,speech)
    a=round(pos*rate); duck=np.clip(np.minimum(np.arange(len(v)),np.arange(len(v))[::-1])/9000,0,1)
    bed[a:a+len(v)]*=1-.32*duck[:,None]
for delay in [.181,.317,.481]:
    n=int(rate*delay)
    bed[n:]+=.108*bed[:-n,::-1]
mix=np.tanh(.84*bed+1.53*speech)
mix[-rate:]*=np.linspace(1,0,rate)[:,None]
with wave.open('mix.wav','wb') as out:
    out.setparams((2,2,rate,0,'NONE','NONE'))
    out.writeframes((mix*30900).astype('<i2').tobytes())
