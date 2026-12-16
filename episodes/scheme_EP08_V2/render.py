"""EP08 documentary edit. Supply the licensed MP4s listed in footage.json as <id>.mp4."""
import json
import math
import sys
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
draft = json.loads((ROOT/'draft.json').read_text())
duration = draft['duration']
W, H = 1080, 1920
GOLD, WHITE, RED = '#FFD16A', '#FFFCF4', '#FF6049'
# in point, footage ID, source offset, focal point, playback rate
CUTS = [
    (0,44076,1,.58,1.2),(1.43,44069,3,.58,1.35),(2.56,44071,2,.54,1.4),
    (3.26,241,2,.33,1.25),(5.04,18263,0,.49,1.3),(6.99,101542,1,.55,1),
    (10.6,34470,3,.78,1.2),(12.03,918,2,.58,1.6),(13.23,914,3,.45,2.3),
    (14.62,30011,1,.49,1),(16.85,101549,2,.45,1.6),(18.96,28893,2,.5,1.35),
    (20.79,18263,5,.46,.89),(24.76,44071,10,.52,1.05),(25.85,3650,1,.52,1.7),
    (27.36,41646,0,.52,1.4),(30.17,4835,2,.52,1.35),(32.13,2561,3,.52,1.3),
    (34.3,44076,6,.49,1.25),(36.76,44071,14,.54,1.1),(38.4,28893,6,.54,1.5),
    (41.45,2847,.65,.51,1),(44.66,28883,2,.515,1.3),(48.15,101549,6,.56,1.1),
    (51.67,3650,5,.49,1.55),(53.49,18263,8,.52,1.2),(55.52,30011,5,.47,1.2),
    (58.0,241,6,.31,1.3),(60.82,4835,6,.5,1.15),(63.13,914,12,.6,1.35),
    (65.97,44069,16,.54,1.2),(68.02,44071,6,.58,1.25),(70,44076,7,.46,1.2)
]
captions = [
    (0,'无人直播'),(1.43,'怎么还得招人？'),(3.23,'加盟九万八'),(4.64,'她却掏了二十万八'),
    (7.01,'据潮新闻报道'),(8.54,'山西的李女士说'),(9.98,'多出来这十一万'),
    (11.28,'用来买设备'),(12.35,'租场地'),(13.23,'还得招人'),(14.62,'她说，当时对方给她算的是'),
    (16.85,'一个号一天至少一百块'),(18.95,'三个月回本'),
    (20.79,'咱就把这一百块'),(22.24,'当成扣完开销净剩的钱'),(24.76,'二十个号'),(25.85,'连播九十天'),
    (27.36,'十八万！'),(28.76,'加盟费是回来了'),(30.1,'可离她掏出去的钱'),(32.04,'还差两万八'),
    (34.29,'可她告诉记者'),(35.55,'那二十个号'),(36.74,'来来回回地被封'),(38.26,'哪来那么多天，天天都能播？'),
    (41.45,'就算每个号只少播十天'),(44.36,'你猜'),(45.22,'一天得净剩多少'),(46.85,'才能回本？'),
    (48.15,'二十万八'),(49.73,'除以二十个号'),(51.18,'再除以八十天'),(53.48,'一百三十块！'),
    (55.52,'所以啊'),(56.29,'下回谁跟你说三个月回本'),(58,'把报价单翻过来'),
    (59.5,'让他写两行'),(60.82,'开张前，一共要掏多少？'),(63.13,'开不了张'),(64.06,'哪几笔钱还得照付？'),
    (65.97,'我是老雷'),(67.78,'别人给你算开播的收入'),(69.97,'我帮你算停播的代价'),(72.5,'')
]
assert sorted(CUTS)==CUTS and sorted(captions)==captions and len(draft['beats'])==11
assert 208000 - 20*90*100 == 28000 and 208000/(20*80)==130
news = Image.open(ROOT.parent/'scheme_EP08_DY/source.png').convert('RGB')
Y,X = np.mgrid[:H:4,:W:4].astype('float32')
Y /= H
X /= W
light = np.interp(Y,[0,.1,.21,.38,.46,.55,.68,.78,.9,1],[.29,.61,1,1,.82,.41,.23,.17,.42,.25])
light *= 1-.37*((X-.5)*2)**2
shade = cv2.resize(np.uint8(light*217),(W,H))
shade = cv2.merge((shade,shade,shade))
lut = np.array([np.interp(np.arange(256),[0,50,172,255],v) for v in
    [[9,49,174,231],[6,42,171,245],[6,39,177,255]]],np.uint8).T.reshape(256,1,3)

class Footage:
    def __init__(self,folder):
        self.folder = folder
        self.cut = None

    def at(self,t):
        i = max(j for j,c in enumerate(CUTS) if c[0]<=t)
        start,asset,offset,pos,rate = CUTS[i]
        dt=t-start
        if self.cut!=i:
            self.cut=i
            self.cap=cv2.VideoCapture(str(self.folder/f'{asset}.mp4'))
            assert self.cap.isOpened(),asset
            self.index=-1
        k=int((offset+dt*rate)*self.cap.get(cv2.CAP_PROP_FPS))
        if self.index!=k:
            if k!=self.index+1 and (self.index<0 or k-self.index>5):
                self.cap.set(cv2.CAP_PROP_POS_FRAMES,k)
            else:
                for _ in range(k-self.index-1):
                    self.cap.grab()
            ok,self.src=self.cap.read()
            assert ok,(asset,k)
            self.index=k
        h,w=self.src.shape[:2]
        f=dt/((CUTS[i+1][0] if i+1<len(CUTS) else duration)-start)
        punch=.15*math.exp(-dt*9) if i in (1,4,15,17,19,25) else 0
        size=int(h/(1.08+.115*f+punch))
        width=int(size*W/H)
        left=int(np.clip(w*pos-width/2+(f-.5)*w*.075*(-1)**i,0,w-width))
        top=int((h-size)*.72)
        frame=cv2.resize(self.src[top:top+size,left:left+width],(W,H))
        frame=cv2.LUT(frame,lut)
        frame=cv2.multiply(frame,shade,scale=1/207)
        if 36.75<=t<41.45:
            frame=cv2.cvtColor(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
            if .02<dt<.25:
                for j in range(5):
                    y=245+j*157
                    frame[y:y+22]=np.roll(frame[y:y+22],(-1)**j*53,axis=1)
        return Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))

@lru_cache(128)
def face(size,style):
    files={'bold':('Hiragino Sans GB.ttc',1),'serif':('Supplemental/Songti.ttc',0),
           'digits':('Supplemental/DIN Condensed Bold.ttf',0),'normal':('Hiragino Sans GB.ttc',0)}
    path,index=files[style]
    return ImageFont.truetype('/System/Library/Fonts/'+path,size,index=index)

def text(d,x,y,s,size,color=WHITE,style='bold',limit=852,align='l',stroke=0):
    f=face(size,style)
    if f.getlength(s)>limit:
        f=face(int(size*limit/f.getlength(s)),style)
    opt=dict(anchor=align+'m',font=f,stroke_width=stroke)
    d.text((x+2,y+4),s,fill='#040912',**opt)
    d.text((x,y),s,fill=color,**opt)

def ease(v):
    return 1-(1-max(0,min(1,v)))**3

def frame(foot,t,cover=False):
    im=foot.at(t)
    d=ImageDraw.Draw(im)
    idx=max(j for j,b in enumerate(draft['beats']) if b['start']<=t)
    dt=t-draft['beats'][idx]['start']
    y=round(45*(1-ease(dt/.36))) if idx else 0
    # Keep the series signature fixed, even when the footage cuts.
    d.rectangle((90,123,100,169),RED)
    text(d,121,143,'老雷拆暗账',38,WHITE,'serif')
    text(d,358,147,'EP.08',41,GOLD,'digits')
    text(d,930,146,'情景示意',30,WHITE,'normal',align='r')
    def small(s,at=916):
        d.rectangle((96,at-15+y,104,at+17+y),RED)
        text(d,126,at+y,s,40,WHITE)
    def title(s,at=1060,size=117,c=WHITE):
        text(d,90,at+y,s,size,c,'bold',843,stroke=2)
    def amount(s,unit,at=1142,c=GOLD,size=290):
        text(d,87,at+y,s,size,c,'digits',685)
        x=102+min(685,face(size,'digits').getlength(s))
        text(d,x,at+42+y,unit,64,c,limit=int(934-x))
    def line(s):
        text(d,97,1323+y,s,41,WHITE,'normal',833)
    if idx==0:
        small('AI 数字人加盟',788)
        title('无人直播',968,159)
        title('还得招人？',1182,171,GOLD)
        d.line((98,1304,98+int(622*ease((dt-.5)/.49)),1304),RED,11)
    elif idx==1:
        if t<5.04:
            small('李女士自述   /   加盟费')
            amount('98,000','元')
        else:
            small('李女士自述   /   全部投入')
            amount('208,000','元')
            line('加盟费之外，还有一笔钱')
    elif idx==2:
        if t<10.6:
            small('潮新闻    /    2025.04.14',825)
            im.paste(news,(90,912+y))
            d.rectangle((90,911+y,90+int(840*ease(dt/.5)),918+y),RED)
            title('山西 · 李女士',1215,86,GOLD)
        else:
            small('另付 11 万元    /    据当事人自述',896)
            words=['设备','场地','员工']
            for j,cut in enumerate([10.6,12.03,13.23]):
                if t>=cut:
                    text(d,90+284*j,1100+int((1-ease((t-cut)/.29))*55),words[j],114,GOLD,'bold',249,stroke=2)
                    if j: d.line((68+284*j,1050,68+284*j,1150),WHITE,2)
            line('三项合计，未披露各项金额')
    elif idx==3:
        small('她向记者回忆的说法',835)
        title('一个号一天',972,92)
        if t>16.8:title('至少 100 元',1129,125,GOLD)
        if t>18.88:text(d,97,1301,'「三个月回本」',65,WHITE,'serif')
    elif idx in (4,5):
        small('假设测算    /    非实际收入',832)
        if t<24.76:
            title('每天 100 元',1002,120,GOLD)
            title('先按净剩算',1192,107)
        elif t<27.35:
            for j in range(min(20,1+int((t-24.76)*22))):
                x=100+j%10*84
                yy=914+j//10*109
                d.rounded_rectangle((x,yy,x+60,yy+91),10,outline=GOLD,width=4)
                d.polygon([(x+23,yy+33),(x+23,yy+58),(x+43,yy+46)],GOLD)
            title('20 个号' if t<25.85 else '20 个号 × 90 天',1230,94)
        elif t<32.07:
            smalltext='100 元 × 20 个号 × 90 天'
            amount('180,000','元',1080,size=254)
            line(smalltext if t<30.17 else '总投入 208,000 元')
        else:
            title('还差',960,89)
            amount('28,000','元',1165,RED,277)
            line('208,000 - 180,000')
    elif idx==6:
        if t<36.76:
            small('实际开播情况   /   李女士自述',893)
            title('二十个号',1065,142)
        elif t<38.4:
            title('反复被封',1065,147,RED)
            line('据受访者自述   /   潮新闻')
        else:
            title('能播满',951,118)
            title('90 天吗？',1146,152,GOLD)
            line('涉事公司否认虚假夸大宣传')
    elif idx==7:
        small('假设测算    /    每号少播 10 天',832)
        for j in range(90):
            x=98+(j%15)*55
            yy=918+j//15*44
            off=j>=90-int(ease((dt-1.1)/1.32)*10)
            d.rectangle((x,yy,x+42,yy+32),fill=RED if off else '#F7E7BE')
            if off:d.line((x+6,yy+27,x+37,yy+4),'#822E25',4)
        title('90 天' if dt<1.2 else '90 天 → 80 天',1274,87)
    elif idx==8:
        small('回本门槛   /   假设测算',828)
        if t<53.48:
            title('208,000 元',978,114,GOLD)
            if t>=49.6:title('÷ 20 个号',1134,91)
            if t>=51.16:title('÷ 80 天',1272,91)
        else:
            amount('130','元',1083,size=350)
            line('每号每个开播日，至少净剩')
    elif idx==9:
        if t<60.82:
            small('签约之前',885)
            title('把报价单',1040,129)
            title('翻过来',1222,137,GOLD)
        else:
            small('两笔钱，先写清楚',903)
            title('01  开张要花多少？',1072,87)
            if t>=63.13:title('02  停播还付什么？',1232,87,GOLD)
    else:
        small('老雷拆暗账    /    第 08 期',834)
        if t<68:
            text(d,90,1080,'老雷拆暗账',151,GOLD,'serif',stroke=1)
        else:
            title('开播的收入',1012,119)
            if t>=70:title('停播的代价',1212,126,GOLD)
    if cover:
        text(d,94,1450,'9.8 万加盟，怎么花了 20.8 万？',52,WHITE,stroke=1)
        return im
    sub=next(v for s,v in reversed(captions) if s<=t)
    if sub:text(d,515,1470,sub,58,WHITE,'bold',850,'m',1)
    # Low-key time indicator, outside the caption strip.
    d.rectangle((93,1576,931,1579),'#655F55')
    d.rectangle((93,1575,93+int(t/duration*838),1580),GOLD)
    return im

if __name__=='__main__':
    folder=Path(sys.argv[1])
    foot=Footage(folder)
    if '--check' in sys.argv:
        contact=Image.new('RGB',(6*210,6*374))
        for j,t in enumerate(sorted([s+.36 for s,*_ in CUTS]+[9.9,18.2,52.3])):
            contact.paste(frame(foot,t).resize((210,374)),(j%6*210,j//6*374))
        contact.save(folder/'check.jpg',quality=94)
        sys.exit()
    frame(foot,1.95,cover=True).save(ROOT/'cover_9x16.png')
    with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
         '-r','30','-i','-','-i',str(ROOT/'mixed_audio.m4a'),'-c:v','libx264','-preset','veryfast','-crf','19',
         '-maxrate','2300k','-bufsize','3900k','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',
         str(ROOT/'output.mp4')],stdin=subprocess.PIPE) as encoder:
        for n in range(math.ceil(duration*30)):
            encoder.stdin.write(frame(foot,n/30).tobytes())
        encoder.stdin.close()
        assert encoder.wait()==0
