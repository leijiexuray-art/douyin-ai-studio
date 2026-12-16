"""EP08 story cut. Reuse V4's footage directory and V3's series seal."""
from pathlib import Path
import importlib.util
import json
import math
import subprocess
import sys
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
def episode(version):
    path = ROOT.parent/f'scheme_EP08_{version}/render.py'
    spec = importlib.util.spec_from_file_location(version, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

v = episode('V4')
v3 = episode('V3')
draft = json.loads((ROOT/'draft.json').read_text())
beats = draft['beats']
duration = draft['duration']
text, gold, red, white = v.text, v.GOLD, v.RED, v.WHITE
v.seconds = duration
v.shots = {
  0:[(0,44069),(1.13,44076),(2.93,41646),(5.31,44071),(8.11,28893)],
  1:[(0,30011),(1.50,241),(3.24,18263),(5.57,34470),(6.97,42136),(9.27,4835)],
  2:[(0,30011),(2.6,44069),(4.09,44071),(7.11,241)],
  3:[(0,918),(.86,914)],
  4:[(0,101542),(1.91,4835),(3.99,101549)],
  5:[(0,101549)],
  6:[(0,241),(1.9,30011),(4.42,44076),(5.98,41646),(6.96,44071)],
  7:[(0,241),(1.97,18263),(3.84,2561),(5.69,30011),(6.97,42136),(8.15,42137),(9.86,18263)],
  8:[(0,44076)]}
assert len(v.shots)==len(beats) and 22-15==7 and 16783-10000-4300==2483
assert all(b['captions'][-1][0] < b['end']-b['start'] for b in beats)
assert all(a['end']<b['start'] for a,b in zip(beats,beats[1:]))
assert all((v.CACHE/f'{n}.mp4').exists() for cuts in v.shots.values() for _,n in cuts)
broadcast=Image.open(ROOT/'broadcast.png').convert('RGB')
income=Image.open(ROOT/'earnings.png').convert('RGB')
ease=v.film.ease

def still(picture,w):
    return picture.resize((w,round(picture.height*w/picture.width)),Image.Resampling.LANCZOS)

def press(im,d,t):
    # The two highlighted details are visible in the original press photo.
    pic=still(broadcast,round(857+37*ease((t-2.93)/2.35)))
    x=(1040-pic.width)//2
    im.paste(pic,(x,544))
    k=pic.width/broadcast.width
    for j,(left,top,right,bottom) in enumerate([(40,98,155,117),(286,163,450,196)]):
        if j and t<3.52:continue
        d.rounded_rectangle((x+left*k,544+top*k,x+right*k,544+bottom*k),5,outline=gold,width=4)
    text(d,89,472,'2023.12.05   /   这场直播的记录',50)
    text(d,94,1234,'11:15 — 11:22',87,gold,'digits')
    text(d,94,1331,'截图来源    《新民晚报》2024.03.26',37,white,'normal')

def bill(im,d,t):
    # t=0 at the income reveal. Keep the commission concealed until the payoff.
    pic=still(income,882)
    x,y=76,800
    im.paste(pic,(x,y))
    d.rectangle((x+19,y+39,x+411,y+137),'#243137')
    if t<7.05:
        text(d,x+57,y+87,'团购佣金    ？',40,gold)
    else:
        im.paste(pic,(x,y))
        d.rounded_rectangle((x+23,y+44,x+182,y+134),5,outline='#cc3520',width=5)
    text(d,x+9,748,'收入明细    /    《新民晚报》配图',41)
    if t<5.89:
        text(d,88,1215,'开户奖 100 元',52)
        text(d,512,1215,'交易奖 43 元',52)
    for j in (0,1):
        frac=ease((t-5.89-j*.13)/.33)
        if frac:
            left=x+21+j*424
            d.rounded_rectangle((left,y+151,left+int(408*frac),y+244),5,fill='#182126')
            if frac>.8:
                text(d,left+37,y+197,['开户奖   100 元','交易奖    43 元'][j],39,'#babec1')
                d.line((left+24,y+228,left+362,y+165),red,6)
    if t>=7.05:
        text(d,89,1265,'24.83',190,gold,'digits')
        text(d,475,1263,'元',66,gold)
        if t>=9.27:text(d,672,1233,'团购佣金',57)
    elif t>=5.89:
        text(d,93,1240,'把两项奖励捂住',79,white,'serif')

def stamp():
    base=np.zeros((2100,1440,3),'uint8')
    img=v3.seal(base)[1300:1540,520:1210,0]
    alpha=Image.fromarray(np.uint8(np.clip(img.astype('f')*1.9,0,255)))
    art=Image.new('RGBA',alpha.size,'#ff7255')
    art.putalpha(alpha)
    return art
badge=stamp()

def overlay(i,t,caption):
    im=Image.new('RGBA',(1080,1920))
    d=ImageDraw.Draw(im)
    if i<8:
        d.rectangle((90,123,101,170),red)
        text(d,122,144,'老雷拆暗账',41,white,'serif')
        text(d,369,146,'EP.08',44,gold,'digits')
        text(d,923,146,'情景示意',32,white,'normal',220,'r')
    if i==0:
        if t<2.93:
            text(d,90,847,'数字人直播    /    2023.12.05',44)
            text(d,86,1034,'播了 7 分钟',136,white)
            if t>=1.13:text(d,86,1230,'禁了 10 分钟',133,red)
        elif t<5.31:press(im,d,t)
        elif t>=8.11:
            text(d,89,1080,'24',297,gold,'digits')
            text(d,379,1125,'小时连播',97)
    elif i==1:
        if t<3.24:
            text(d,90,1062,'回到签约那天',119,white,'serif')
            text(d,95,1210,'2023 年 5 月  /  一份经销合同',48,gold)
        elif t<5.57:
            text(d,90,910,'一年期合同金额',50)
            text(d,90,1145,'65,000',231,gold,'digits')
            text(d,655,1193,'元',71,gold)
        elif t>=7.68:text(d,90,1104,'到店核销',110,gold,'serif')
    elif i==2:
        text(d,95,802,'假设你是店老板',51,gold)
        if 5.68<=t<7.11:
            d.arc((454,878,572,996),t*508,t*508+262,white,8)
        if t>=8.71:text(d,92,1110,'你还签吗？',133,white,'serif')
    elif i==3:
        text(d,91,920,'据冯先生自述    /    截至 2023 年底',44)
        if t>=.86:text(d,86,1125,'只绑了 2 家',132,gold)
    elif i in (4,5):
        a=t if i==4 else t+beats[5]['start']-beats[4]['start']
        text(d,90,406,'大半年总收入',53)
        if a>=1.91:
            text(d,88,574,'167.83',181,white,'digits')
            text(d,547,604,'元',57)
        if a>=3.48:bill(im,d,a)
    elif i==6:
        if t<4.42:
            text(d,94,1063,'后来，他去谈退款',94,white,'serif')
            text(d,96,1203,'据冯先生向记者回忆',42,gold)
        elif t>=6.96:
            text(d,92,942,'对方提议换项目',48)
            text(d,88,1125,'AI 做短视频',137,gold)
    elif i==7:
        if t<3.84:
            text(d,90,904,'他交钱',61)
            text(d,87,1119,'签一次字',138,gold,'serif')
        else:
            text(d,93,874,'他收佣金',56)
            for j,(start,s) in enumerate([(5.69,'商家签约'),(6.97,'顾客下单'),(8.15,'到店核销')]):
                if t>=start:
                    text(d,95,1021+142*j,'0'+str(j+1),80,gold,'digits')
                    text(d,207,1015+142*j,s,87)
    elif i==8:
        im.alpha_composite(badge,(163,916))
    if caption and not (i==0 and t<2.93):text(d,515,1470,caption,58,white,'bold',852,'m')
    return im

@lru_cache(3)
def cached(i,slot,s):
    a=np.asarray(overlay(i,slot/30,s))
    alpha=a[:,:,3].copy()
    edges=np.where((alpha>0)&(alpha<255))
    return cv2.cvtColor(a,cv2.COLOR_RGBA2BGR),alpha,edges,alpha[edges][:,None].astype('f')/255

def frame(j,t,cam):
    b=beats[j]
    dt=max(0,t-b['start'])
    cuts=v.shots[j]
    pos=max(k for k,(a,n) in enumerate(cuts) if a<=dt)
    if cam.get('cut')!=(j,pos):
        end=(beats[j+1]['start'] if j+1<len(beats) else duration)-b['start']
        length=(cuts[pos+1][0] if pos+1<len(cuts) else end)-cuts[pos][0]
        cam.update(cut=(j,pos),shot=v.Shot(j,pos,length))
    u=dt-cuts[pos][0]
    if j==2 and 5.68<=dt<7.11:u=5.68-cuts[pos][0]
    bg=cam['shot'].read(u)
    if j in (4,5):
        bg = cv2.convertScaleAbs(bg,alpha=.57)
    if j==2 and 5.68<=dt<7.11:
        bg=cv2.convertScaleAbs(bg,alpha=.53)
        for k in range(4):
            p=210+k*157
            bg[p:p+17]=np.roll(bg[p:p+17],int(22*np.sin(t*48+k)),axis=1)
    clock,caption=next((a,s) for a,s in reversed(b['captions']) if dt>=a)
    if t>b['end']+.23:caption=''
    slot=max([clock]+[a for a in {4:[3.48,4.03],5:[.01,2.2]}.get(j,[]) if dt>=a])
    if (j==0 and 2.93<=dt<5.31) or (j==2 and 5.68<=dt<7.11) or (j==4 and dt>=5.89):
        slot=dt
    layer,mask,edges,mix=cached(j,math.ceil(slot*30),caption)
    edge=bg[edges]*(1-mix)+layer[edges]*mix
    cv2.copyTo(layer,mask,bg)
    bg[edges]=edge
    return v.progress(bg,t)

def cover():
    img=Image.fromarray(v.Shot(0,0,1.13).read(.44)[:,:,::-1])
    d=ImageDraw.Draw(img)
    d.rectangle((86,130,100,191),red)
    text(d,119,159,'老雷拆暗账',54,white,'serif')
    text(d,931,161,'EP.08',55,gold,'digits',170,'r')
    text(d,90,832,'AI 数字人直播',59,gold)
    text(d,86,1034,'播了 7 分钟',145)
    text(d,86,1247,'禁了 10 分钟',141,red)
    d.line((95,1381,920,1381),gold,4)
    text(d,96,1478,'一年 6.5 万，怎么回本？',61,white,'serif')
    img.save(ROOT/'cover_9x16.png')

if __name__=='__main__':
    cover()
    if '--check' in sys.argv:
        proof=Image.new('RGB',(1152,1705))
        for n,(j,dt) in enumerate([(0,.32),(0,1.36),(0,3.8),(0,8.5),(1,2),(1,4),
                (2,5.9),(2,8.9),(3,1.4),(4,2.8),(4,3.85),(4,4.9),(4,6.44),
                (5,.56),(5,2.69),(6,2),(6,7.6),(7,2),(7,9.39),(8,1.9)]):
            f=frame(j,beats[j]['start']+dt,{})
            proof.paste(Image.fromarray(cv2.resize(f,(224,398))[:,:,::-1]),((n%5)*228,(n//5)*400))
        (ROOT/'.preview').mkdir(exist_ok=True)
        proof.save(ROOT/'.preview/proof.jpg',quality=96)
        sys.exit()
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1080x1920','-pix_fmt','bgr24','-r','30',
         '-i','-','-i',str(ROOT/'mixed_audio.m4a'),'-c:v','libx264','-preset','veryfast','-crf','19',
         '-maxrate','2500k','-bufsize','5000k','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(ROOT/'output.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        cam={}
        for n in range(round(duration*30)):
            t=n/30
            j=max([0]+[k for k,b in enumerate(beats) if b['start']<=t])
            enc.stdin.write(memoryview(frame(j,t,cam)))
        enc.stdin.close()
        assert enc.wait()==0
