"""Render EP08 V6. Supply the free clips from footage.json as .preview/<id>.mp4.
Clips common to V4 and the reporting screenshots in V5 can be reused in place.
Run with --check for a proof sheet, or without arguments for the full render.
"""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.preview'
CACHE.mkdir(exist_ok=True)
V5 = ROOT.parent / 'scheme_EP08_V5'
draft = json.loads((ROOT/'draft.json').read_text())
beats, duration = draft['beats'], draft['duration']
FPS = 30
W,H = 1080,1920
cv2.setNumThreads(2)
# time from first word, footage id, source in-point, horizontal centre.
edit = [
 [(0,151,.56,.44),(2.9,4832,0,.47)],
 [(0,44049,2,.465),(1.24,44069,5,.55),(5.45,4169,5,.48),(7.76,30011,4,.5)],
 [(0,4169,9,.5),(1.66,4802,1,.49),(3.75,241,4,.34)],
 [(0,4830,2,.39),(1.55,44049,4.3,.45),(3,101542,.7,.52),(5.95,4385,1,.6),(7.91,4830,3,.32)],
 [(0,101542,2,.5)],
 [(0,3084,2,.48),(1.18,2847,1,.5),(2.3,4385,7,.49),(4,42136,1,.5),(6.02,41359,.25,.49)],
 [(0,28893,5,.5),(1.12,18263,2,.49),(2.89,44049,6,.46),(4.65,3084,6,.55),(5.98,41350,2.6,.49)],
 [(0,4385,10,.52),(1.65,44076,2,.55),(2.88,44071,6,.52)],
 [(0,4830,1,.38),(1.48,101542,1,.5),(2.93,18263,4,.52),(6.26,4830,5,.32)],
 [(0,44049,8,.46),(1.22,4802,3.3,.5),(4.33,241,7,.34)],
 [(0,151,8.3,.363),(1.52,4802,6.7,.48),(2.45,44069,11,.54),(5.01,4832,3,.48)]]
assert len(edit)==len(beats)
assert all(a['end']+.60<=b['start'] for a,b in zip(beats,beats[1:]))
assert all(b['captions'][-1][0]<b['end']-b['start'] for b in beats)
assert {str(c[1]) for row in edit for c in row} == set(json.loads((ROOT/'footage.json').read_text()))
timeline=[(round(b['start']*FPS) if j else 0,j) for j,b in enumerate(beats)]
def position(n):
    j=max(j for a,j in timeline if n>=a)
    return j,max(0,n/FPS-beats[j]['start'])

def shot_path(i):
    f=CACHE/f'{i}.mp4'
    return f if f.is_file() else ROOT.parent/'scheme_EP08_V4/.preview'/f.name

class Camera:
    key = None
    def read(self,j,t):
        k=max(k for k,c in enumerate(edit[j]) if c[0]<=t)
        a,i,start,cx=edit[j][k]
        if self.key!=(j,k):
            self.cap=cv2.VideoCapture(str(shot_path(i)))
            assert self.cap.isOpened(),i
            self.rate=self.cap.get(5)
            self.pos=round(start*self.rate)-1
            self.cap.set(1,self.pos+1)
            self.key=j,k
        sec=t-a
        target=min(round((start+sec)*self.rate),int(self.cap.get(7))-2)
        while self.pos<target:
            ok,self.src=self.cap.read()
            assert ok,i
            self.pos+=1
        h,w=self.src.shape[:2]
        hh=round(h/(1+.012*sec))
        ww=round(hh*9/16)
        x=min(max(0,round(cx*w-ww/2)),w-ww)
        y=(h-hh)//2
        return cv2.resize(self.src[y:y+hh,x:x+ww],(720,1280))

def backplates(path):
    cam=Camera()
    with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-s','720x1280',
                  '-pix_fmt','bgr24','-r',str(FPS),'-i','-','-c:v','libx264','-threads','4',
                  '-preset','ultrafast','-crf','13','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE) as proc:
        for n in range(round(duration*FPS)):
            proc.stdin.write(memoryview(cam.read(*position(n))))
        proc.stdin.close()
        assert proc.wait()==0

if __name__=='__main__' and '--plates' in sys.argv:
    backplates(CACHE/'plates.mp4')
    sys.exit()

GOLD='#ffdb63'
JADE='#1d6358'
WHITE='#fffdf5'
INK='#101918'
@lru_cache(128)
def font(size,style):
    name,index={'h':('Hiragino Sans GB.ttc',1),'n':('Hiragino Sans GB.ttc',0),
                'd':('Supplemental/DIN Condensed Bold.ttf',0),'s':('Supplemental/Songti.ttc',0)}[style]
    return ImageFont.truetype('/System/Library/Fonts/'+name,size,index=index)

def label(d,x,y,s,z,c=WHITE,style='h',width=885,anchor='mm',heavy=0):
    f=font(z,style)
    if f.getlength(s)>width:f=font(int(z*width/f.getlength(s)),style)
    d.text((x+2,y+4),s,fill='#111717',font=f,stroke_width=3+heavy,anchor=anchor)
    d.text((x,y),s,fill=c,font=f,stroke_width=heavy,anchor=anchor)

def ease(t):
    x=max(0,min(1,t))
    return x*x*(3-2*x)

def load(name):
    return Image.open(name).convert('RGB')

policy=load(ROOT/'terms.jpg')
pitch=load(ROOT/'pitch.jpg')
ledger=load(V5/'earnings.png')
live=load(V5/'broadcast.png')
# Only the original clipping gets the moving highlighter. Captions remain separate.
def insert(im,pic,y,width,rect=None,amount=1,box=False):
    w=round(width)
    z=w/pic.width
    x=(1052-w)//2
    thumb=pic.resize((w,round(pic.height*z)),Image.Resampling.LANCZOS)
    im.paste(thumb,(x,y))
    if rect and amount>0:
        a,b,c,e=rect
        bounds=(x+int(a*z),y+int(b*z),x+int((a+(c-a)*amount)*z),y+int(e*z))
        if box:ImageDraw.Draw(im).rectangle(bounds,outline=GOLD,width=5)
        else:
            zone=im.crop(bounds).convert('RGB')
            tint=Image.new('RGB',zone.size,'#ffe269')
            im.paste(ImageChops.multiply(zone,tint),bounds[:2])

def source(d,kind,y):
    label(d,525,y,'《新民晚报》  2024.03.26   /   '+kind,34,WHITE,'n')

def hero(d,line,y=1088):
    label(d,523,y,line,125,GOLD,heavy=2)

def evidence(im,d,j,t):
    if j==1 and 1.8<=t<5.45:
        s=ease((t-1.8)/3.65)
        insert(im,pitch,254,705+35*s,(302,429,570,493),ease((t-3.3)*3),True)
        source(d,'招商宣讲材料',1308)
    if j==3:
        if 3<=t<5.95:
            insert(im,policy,493,890+44*ease((t-3)/2.95),(377,152,456,176),ease((t-4.53)*3))
            source(d,'奖励政策',1250)
        elif 7.94<=t:
            insert(im,ledger.crop((11,106,175,171)),698,828+45*ease((t-7.94)/2.3),
                   (32,39,59,53),ease((t-8.82)*3))
            source(d,'冯先生的收入截图 · 局部',1116)
    if j==4:
        if t<1.2:
            # Zoom into the line setting the first payout.
            k=ease((t-.23)/.87)
            w=936+(2990-936)*k
            pic=policy.resize((int(w),int(w*policy.height/policy.width)))
            im.paste(pic.crop((0,0,pic.width,round(229*w/policy.width))), (int(58-1989*k),int(505-507*k)))
        elif t<3.25:
            insert(im,policy.crop((390,144,565,184)),735,886,(64,9,167,30),ease((t-1.72)*3))
            source(d,'奖励政策 · 局部',1060)
        else:
            insert(im,policy.crop((143,120,568,204)),636,926,(223,55,311,81),ease((t-3.43)*3))
            source(d,'奖励政策 · 局部',883)
            if t>=4.28:
                piece=policy.crop((174,174,366,204))
                insert(im,piece,964,863,(5,3,180,24),ease((t-4.97)*.73))
            if t>=6.36:label(d,528,1230,'日均核销 ≥ 3 单',86,GOLD)
    if j==7 and t>=3.08:
        if t<5.48:
            insert(im,live,494,863+60*ease((t-3.08)/2.4))
            source(d,'2023.12.05 直播记录',1228)
        elif t<6.93:
            insert(im,live.crop((82,28,249,106)),643,863,(33,43,129,59),1,True)
            source(d,'同场直播 · 起止时间',1120)
        else:
            insert(im,live.crop((264,111,550,206)),673,901,(138,50,184,70),1,True)
            source(d,'同场直播 · 中断提示',1055)
    if j==8:
        if 4.17<=t<6.29:hero(d,'167.83 元')
        elif 6.29<=t<8.45:
            insert(im,ledger.crop((9,103,598,172)),732,929)
            source(d,'开户奖和交易奖',938)
            label(d,523,1115,'100 元  ＋  43 元',81,GOLD)
        elif t>=8.45:
            insert(im,ledger.crop((12,30,179,96)),595,845+38*ease((t-8.45)/2),
                   (33,40,57,53),ease((t-8.64)*3))
            source(d,'团购佣金 · 局部',1053)
            hero(d,'24.83 元',1210)
    if j==10 and 2.53<=t<5.01:
        insert(im,pitch,282,692+29*ease((t-2.53)/2.5))
        source(d,'招商宣讲材料',1306)

def overlay(j,t):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    evidence(im,d,j,t)
    outro=j==10 and t>=8.14
    if not outro:
        label(d,68,136,'老雷拆暗账',40,WHITE,'s',255,'lm',1)
        flag={0:'数字人经销商',1:'场景设想',5:'假设案例 · 一单一券',6:'假设案例 · 当月',8:'截至 2023 年底'}.get(j,'情景示意')
        label(d,956,137,flag,33,WHITE,'n',389,'rm')
    if j==0 and t<2.93:
        label(d,526,858,'一年加盟费',52)
        label(d,533,1096,'65,000',274,GOLD,'d',878,'mm',3)
        if t>=.59:label(d,523,1280,'给自己找了份工作？',84,WHITE,'h',845,'mm',2)
    if j==2 and 0<=t<3.71:
        label(d,80,1102,'2023 年 5 月',63,WHITE,'h',778,'lm')
        label(d,80,1199,'一场数字人招商会',77,GOLD,'h',860,'lm')
    if j==5:
        if 2.73<=t<4:label(d,522,1148,'30 天 × 3 单 ＝ 90 单',76,GOLD)
        if 4.92<=t<6.04:label(d,522,1138,'售出 1,000 张',95)
        if t>=7.73:label(d,522,1148,'核销 89 单',106,GOLD)
    if j==6 and t<1.11:hero(d,'89 / 90',1064)
    if j==8 and 1.48<=t<4.17:label(d,524,1118,'大半年总收入',78)
    if j==4 and 2.27<=t<3.25:label(d,526,1190,'2 户 × 50 元 ＝ 100 元',74,GOLD)
    if outro:
        d.rounded_rectangle((246,790,816,935),radius=10,outline=GOLD,width=6)
        label(d,531,859,'老雷拆暗账',92,GOLD,'s',537,'mm',1)
        label(d,531,1020,'数字人，到底替谁卖货？',44,WHITE,'n')
    cap=next(s for a,s in reversed(beats[j]['captions']) if t>=a)
    if (j or t>=2.93) and t<beats[j]['end']-beats[j]['start']+.28 and not outro:
        # Keep the spoken words inside Douyin's right and bottom controls.
        emph=cap in ['跑销售','差一张','冯先生自己','怎么帮人卖数字人','今晚想不想吃面？']
        label(d,513,1457,cap,74 if emph else 64,GOLD if emph else WHITE,'h',856,'mm',1)
    return im

# Freeze identical overlays between word changes; retain the camera frame rate.
points={
 0:[.59,2.93],1:[1.8,5.45],2:[3.71],3:[3,5.95,7.94],4:[1.2,2.07,2.27,3.25,3.78,4.28,6.36,6.37],
 5:[2.73,4,4.92,6.04,7.73],6:[1.11],7:[3.08,5.48,6.93],8:[1.48,4.17,6.29,8.45],
 9:[4.42],10:[2.53,5.01,8.14]}
motion={1:[(1.8,5.45)],3:[(3,5.95),(7.94,10.39)],4:[(.23,1.2),(1.72,2.07),(3.43,3.78),(4.97,6.37)],
        7:[(3.08,5.48)],8:[(8.45,10.87)],10:[(2.53,5.01)]}
@lru_cache(3)
def ink(j,slot):
    p=np.asarray(overlay(j,slot))
    a=p[:,:,3].copy()
    p=cv2.cvtColor(p,cv2.COLOR_RGBA2BGR)
    edges=np.where((a>0)&(a<255))
    return p,a,edges,a[edges][:,None].astype('f')/255
# Preserve the full-colour documentary shots, darkening only the caption areas.
y=np.arange(1280)/1280
shade=np.interp(y,[0,.07,.2,.49,.62,.77,1],[.30,.63,1,1,.90,.46,.31])
levels=np.array([np.interp(np.arange(256),[0,60,165,255],v)
                 for v in [[12,65,166,240],[9,61,168,248],[4,53,169,255]]],np.uint8).T.reshape(256,1,3)
grad=np.repeat(np.uint8(shade*245)[:,None,None],720,1).repeat(3,2)
def frame(raw,j,t):
    b=beats[j]
    cutoff=b['end']-b['start']+.28
    slot=max(x for x in [cutoff,*points[j],*(a for a,s in b['captions'])] if x<=t)
    if any(a<=t<e for a,e in motion.get(j,[])):slot=t
    p,a,edge,z=ink(j,slot)
    lum=1
    if (j==4 or (j==7 and t>3.08) or (j==8 and t>6.29) or (j==3 and (3<=t<5.95 or t>=7.94))):lum=.42
    if j==0 and t<2.9:lum=1.57
    if j==10 and t<1.52:lum=1.43
    elif j==10:lum=1-.965*ease((t-7.72)/.54)
    im=cv2.multiply(cv2.LUT(raw,levels),grad,scale=lum/245)
    im=cv2.resize(im,(W,H))
    blend=p[edge]*z+im[edge]*(1-z)
    cv2.copyTo(p,a,im)
    im[edge]=blend
    return im

def cover():
    pic=Camera().read(10,6.07)
    im=Image.fromarray(cv2.cvtColor(cv2.resize(pic,(W,H)),cv2.COLOR_BGR2RGB))
    yy=np.arange(H)
    taper=np.interp(yy,[0,510,778,1180,1919],[.10,0,.20,.7,.92])
    mask=Image.fromarray(np.uint8(taper[:,None]*255)).resize((W,H))
    im.paste((8,17,20),(0,0,W,H),mask)
    d=ImageDraw.Draw(im)
    d.rectangle((89,816,658,913),fill=JADE)
    label(d,373,864,'数字人直播的生意经',56,WHITE)
    label(d,78,1055,'花了 6 万 5',166,GOLD,'h',916,'lm',4)
    label(d,78,1240,'给自己找了份',149,WHITE,'h',900,'lm',4)
    label(d,80,1430,'工作？',176,WHITE,'h',910,'lm',4)
    label(d,91,1640,'老雷拆暗账   /   08',50,GOLD,'s',793,'lm',1)
    im.save(ROOT/'cover_9x16.png')

def main():
    cover()
    plates=CACHE/'plates.mp4'
    if '--reuse' not in sys.argv or not plates.is_file():backplates(plates)
    feed=cv2.VideoCapture(str(plates))
    frames=round(duration*FPS)
    assert feed.isOpened() and int(feed.get(7))==frames
    if '--check' in sys.argv:
        sheet=[]
        for j,ts in enumerate([[.5,2.1,4.2],[1,4,6],[2,5],[1.8,5.4,9.3],[.8,2.6,5.1,7],
                              [1,3.2,5.5,8.35],[.62,6.6],[4.6,6.28,8],[4.9,7.1,9.8],[5],[.6,3.7,7.5,8.84]]):
            for t in ts:
                feed.set(1,round((beats[j]['start']+t)*FPS))
                ok,raw=feed.read()
                sheet.append(cv2.resize(frame(raw,j,t),(184,327),interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(CACHE/'proof.jpg'),np.vstack([np.hstack(sheet[x:x+8])for x in range(0,len(sheet),8)]))
        return
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920',
          '-r',str(FPS),'-i','-','-i',str(ROOT/'mixed_audio.m4a'),'-c:v','libx264',
          '-pix_fmt','yuv420p','-crf','18','-maxrate','1860k','-bufsize','3700k','-preset','veryfast',
          '-c:a','copy','-movflags','+faststart',str(ROOT/'output.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for n in range(frames):
            ok,src=feed.read()
            assert ok,n
            encoder.stdin.write(memoryview(frame(src,*position(n))))
        encoder.stdin.close()
        assert encoder.wait()==0

if __name__=='__main__':main()
