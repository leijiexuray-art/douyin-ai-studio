"""EP09. Put the licensed clips from footage.json in .preview/<id>.mp4. Run render.py [--check]."""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.preview'
CACHE.mkdir(exist_ok=True)

draft = json.loads((ROOT/'draft.json').read_text())
beats, duration = draft['beats'], draft['duration']
FPS = 30
W,H = 1080,1920
cv2.setNumThreads(2)
# time from first word, footage id, source in-point, horizontal centre.
edit = [
    [(0, 796, 3, 0.505), (1.68, 1744, 3, 0.335), (3.69, 43268, 2, 0.6)],
    [(0, 4982, 3, 0.46), (1.85, 1744, 8, 0.24)],
    [(0, 41229, 2, 0.54), (1.24, 18264, 1, 0.37), (3.18, 3574, 1, 0.59), (4.8, 3578, 0.32, 0.53)],
    [(0, 18297, 3, 0.48), (1.6, 810, 17, 0.588)],
    [(0, 3575, 1, 0.5), (1.9, 43268, 5.1, 0.53), (3.3, 18297, 9, 0.54), (4.74, 237, 4, 0.55)],
    [(0, 1744, 11, 0.33), (2.39, 4982, 8, 0.48), (5.48, 43935, 2, 0.5)],
    [(0, 4993, 2, 0.55), (4.9, 3573, 2, 0.7), (7.4, 810, 27, 0.58)],
    [(0, 3578, 6.8, 0.55), (2.01, 253, 4, 0.6), (4.47, 4989, 6, 0.48), (7.77, 43940, 1, 0.48)],
    [(0, 43270, 0.7, 0.5), (1.66, 18264, 3, 0.46), (3.8, 1744, 4, 0.33), (5.68, 4982, 11, 0.5)],
    [(0, 43270, 4, 0.55), (1.69, 818, 3.3, 0.496)],
]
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
    return f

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

GOLD='#ffd576'
JADE='#006e50'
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

# The receipt is a running illustration of the same pool of cards, not a POS slip.
gift=Image.open(ROOT/'gift.png').convert('RGBA')
def paper(lines,tag):
    h=186+121*len(lines)
    page=Image.new('RGBA',(822,h+28))
    d=ImageDraw.Draw(page)
    d.polygon([(0,0),(821,0),(821,h)]+[(820-10*i,h+9*(i%2)) for i in range(83)],fill='#fff7e3')
    d.rectangle((0,0,821,15),fill=JADE)
    d.text((42,84),tag,font=font(43,'h'),fill=JADE,anchor='lm')
    d.text((775,84),'EP.09',font=font(42,'d'),fill=JADE,anchor='rm')
    for x in range(40,780,24):d.line((x,138,x+12,138),fill='#675e52',width=3)
    for n,(k,val) in enumerate(lines):
        y=213+121*n
        d.text((43,y),k,font=font(58,'h'),fill=INK,anchor='lm')
        d.text((772,y+6),val,font=font(94,'d'),fill=JADE if n+1==len(lines) else INK,anchor='rm')
    return page

@lru_cache(25)
def card(lines,tag):
    page=paper(lines,tag).rotate(3.2,resample=Image.Resampling.BICUBIC,expand=True)
    canvas=Image.new('RGBA',(page.width+64,page.height+74))
    canvas.paste((3,8,6,185),(30,48,30+page.width,48+page.height),page)
    canvas=canvas.filter(ImageFilter.GaussianBlur(14))
    canvas.alpha_composite(page,(28,24))
    return canvas

def slip(im,t,lines,tag='储值卡  /  假设算例',y=748):
    img=card(tuple(lines),tag)
    im.alpha_composite(img,(57,int(y+(1-ease(t/.21))*120)))

def cards(im,y,w):
    p=gift.resize((w,round(w*gift.height/gift.width)),Image.Resampling.LANCZOS)
    im.alpha_composite(p,((1046-w)//2,y))

def note(d,s,y=1289):
    label(d,519,y,s,36,WHITE,'n',884)

def caption(d,word,focus=False):
    label(d,510,1443,word,74 if focus else 64,GOLD if focus else WHITE,'h',854,'mm',1)

def overlay(j,t):
    im=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
    b=beats[j]
    cap=next(s for a,s in reversed(b['captions']) if t>=a)
    outro=j==9 and t>=5.28
    if not outro:
        label(d,69,131,'老雷拆暗账',43,WHITE,'s',254,'lm',1)
        flag={1:'财报线索',7:'全球口径',8:'中国大陆星礼卡',9:'情景示意'}.get(j,'假设算例')
        label(d,950,131,flag,35,WHITE,'n',340,'rm')
    if j==0:
        if t<1.77:
            label(d,74,882,'星巴克储值卡',61,WHITE,'h',784,'lm')
            label(d,73,1144,'9',390,GOLD,'d',450,'lm',4)
            label(d,258,1190,'元',99,WHITE,'h',250,'lm',2)
        elif t<3.76:
            rows=[('刷卡消费','9.00')]
            if t>=2.38:rows.append(('确认收入','10.00'))
            slip(im,t-1.77,rows,'咖啡店的账  /  示意',681)
        else:
            label(d,514,1088,'多出 1 元',132,WHITE,'h',873,'mm',2)
            if t>=5.19:label(d,519,1258,'谁付的？',132,GOLD,'h',872,'mm',2)
    elif j==1:
        if t<1.87:
            cards(im,565,round(854+54*ease(t/1.87)))
            note(d,'星巴克中国官网  /  星礼卡示意',1066)
        else:
            label(d,522,790,'星巴克 2026 财年年报',69)
            label(d,522,950,'Stored Value Cards',79,GOLD,'h')
            label(d,522,1075,'储值卡',71)
            note(d,'Form 10-K   /   收入确认政策',1220)
    elif j==2:
        if 1.49<=t<3.22:label(d,516,1166,'10 人 × 100 元',99,GOLD,'h',864,'mm',2)
        if t>=3.22:
            lines=[('已收款','1,000.00')]
            if t>=4.86:lines.append(('充值时收入','0.00'))
            slip(im,t-3.22,lines,y=709)
    elif j==3 and t>=1.64:
        label(d,516,1122,'这笔钱，先记负债',86,WHITE,heavy=2)
        note(d,'递延收入   /   等顾客来消费',1255)
    elif j==4 and 3.39<=t<4.74:
        cards(im,699,852)
        note(d,'卡面示意  /  星巴克中国官网',1152)
    elif j==5 and t>=2.39:
        lines=[('合计充值','1,000')]
        if t>=4.79:lines.append(('预计会用','900'))
        if t>=6.22:lines.append(('预计不会用','100'))
        slip(im,t-2.39,lines,y=579)
    elif j==6:
        if t<5.77:
            # Each line follows its own spoken cue. Highlight the common fraction.
            lines=[('预计消费','900')]
            if t>=1.72:lines=[('花掉一半','900  /  2  =  450')]
            if t>=2.88:lines.append(('预计不用','100'))
            if t>=3.92:lines[1]=('也记一半','100  /  2  =  50')
            slip(im,t,lines,'同一批卡  /  假设算例',693)
            if t>=4.13:label(d,518,1253,'两边都是 50%',70,GOLD)
        elif t>=6.63:
            label(d,521,1082,'9 元' if t<8.02 else '9 ＋ 1 ＝ 10 元',113,WHITE,'h',889,'mm',3)
            if t>=8.02:label(d,517,1240,'顾客只付了 9 元',62,WHITE)
    elif j==7:
        if 2.06<=t<4.57:
            label(d,520,979,'星巴克',118)
            label(d,520,1155,'2026 财年',117,GOLD)
        if 4.57<=t<7.83:
            label(d,520,969,'Breakage',120,GOLD)
            label(d,520,1129,'预计不再兑换的部分',71)
            note(d,'来源   /   Starbucks FY2026 Form 10-K')
        if t>=7.83:
            label(d,521,739,'储值卡未兑换收入',66)
            label(d,520,945,'2.222 亿美元',140,GOLD,'h',863,'mm',2)
            label(d,520,1120,'直营 1.982 亿  ＋  授权 0.240 亿',48)
            note(d,'星巴克 2026 财年   /   全球合计',1244)
    elif j==8:
        if t<1.62:label(d,521,1110,'余额没被多扣',98,GOLD)
        elif t<5.68:
            cards(im,575,round(860+53*ease((t-1.62)/4)))
            note(d,'卡面图   /   星巴克中国官网',1081)
        else:
            label(d,523,846,'星礼卡到期后',80)
            if t>=6.43:label(d,524,1048,'自动延 3 年',137,GOLD,'h',879,'mm',2)
            if t>=7.52:label(d,524,1199,'再到期，再延 3 年',55)
            note(d,'来源   /   星巴克中国帮助中心',1306)
    elif outro:
        label(d,519,1153,'老雷拆暗账',86,GOLD,'s',678,'mm',2)
    if t<b['end']-b['start']+.24 and not (j==0 and t>=3.76) and not outro:
        caption(d,cap,cap in ['一分没有','什么时候算收入？','三年前就有人请过你了'])
    return im

# Hold artwork through each subtitle; update at video rate only during movement.
keys=[[1.77,2.38,3.76,5.19],[1.87],[1.49,3.22,4.86],[1.64],[3.39,4.74],
      [2.39,4.79,6.22],[1.72,2.88,3.92,4.13,5.77,6.63,8.02],
      [2.06,4.57,7.83],[1.62,5.68,6.43,7.52],[5.28]]
motion={0:(1.77,1.99),1:(0,1.87),2:(3.22,3.44),5:(2.39,2.61),6:(0,.22),8:(1.62,5.68)}
for j,(a,b) in motion.items():keys[j].append(b)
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
    slot=max(x for x in [cutoff,*keys[j],*(a for a,s in b['captions'])] if x<=t)
    if j in motion and motion[j][0]<=t<motion[j][1]:slot=t
    p,a,edge,z=ink(j,slot)
    lum=1
    if (j==7 and t>=4.57) or (j==8 and t>=5.68) or j==1:lum=.51
    if j==3 and t>=1.64 or j==6 and t>6.5:lum=.75
    if j==9:lum=1-.52*ease((t-5.03)/.5)
    im=cv2.multiply(cv2.LUT(raw,levels),grad,scale=lum/245)
    im=cv2.resize(im,(W,H))
    blend=p[edge]*z+im[edge]*(1-z)
    cv2.copyTo(p,a,im)
    im[edge]=blend
    return im

def cover():
    # The latte and the two-line bill establish the question before playback.
    cap=cv2.VideoCapture(str(shot_path(818)))
    cap.set(0,6350)
    ok,raw=cap.read()
    assert ok
    h,w=raw.shape[:2]
    cut=raw[:,int(w*.496-h*.28125):int(w*.496+h*.28125)]
    img=Image.fromarray(cv2.cvtColor(cv2.resize(cut,(W,H)),cv2.COLOR_BGR2RGB))
    y=np.interp(np.arange(H),[0,406,873,1290,H],[.56,.09,0,.58,.94])
    img.paste((3,22,18),(0,0,W,H),Image.fromarray(np.uint8(y[:,None]*255)).resize((W,H)))
    d=ImageDraw.Draw(img)
    d.rectangle((73,224,516,314),fill=JADE)
    d.text((297,267),'星巴克  /  储值卡',font=font(48,'h'),anchor='mm',fill=WHITE)
    label(d,67,1093,'刷了 9 块',177,WHITE,'h',910,'lm',5)
    label(d,67,1310,'记了 10 块？',166,GOLD,'h',930,'lm',5)
    label(d,78,1504,'多的一块，谁付的？',76,WHITE,'h',920,'lm',2)
    label(d,81,1670,'老雷拆暗账   /   09',43,GOLD,'s',635,'lm',1)
    img.save(ROOT/'cover_9x16.png')

def main():
    cover()
    plates=CACHE/'plates.mp4'
    if '--reuse' not in sys.argv or not plates.is_file():backplates(plates)
    feed=cv2.VideoCapture(str(plates))
    frames=round(duration*FPS)
    assert feed.isOpened() and int(feed.get(7))==frames
    if '--check' in sys.argv:
        sheet=[]
        for j,ts in enumerate([[.53,2.92,5.36],[1,2.7],[.65,1.9,4.0,5.59],[1,3.42],[1.1,3.86,5.3],
                              [1.6,5.3,7.45],[2.1,4.58,7.18,8.64],[1.2,3,5.5,8.91],
                              [1,3,8.3],[1,2.24,4.3,5.7]]):
            for t in ts:
                feed.set(1,round((beats[j]['start']+t)*FPS))
                ok,raw=feed.read()
                sheet.append(cv2.resize(frame(raw,j,t),(184,327),interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(CACHE/'proof.jpg'),np.vstack([np.hstack(sheet[x:x+8])for x in range(0,len(sheet),8)]))
        return
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920',
          '-r',str(FPS),'-i','-','-i',str(ROOT/'mixed_audio.m4a'),'-c:v','libx264',
          '-pix_fmt','yuv420p','-crf','18','-maxrate','2380k','-bufsize','4490k','-preset','veryfast',
          '-c:a','copy','-movflags','+faststart',str(ROOT/'output.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for n in range(frames):
            ok,src=feed.read()
            assert ok,n
            encoder.stdin.write(memoryview(frame(src,*position(n))))
        encoder.stdin.close()
        assert encoder.wait()==0

if __name__=='__main__':main()
