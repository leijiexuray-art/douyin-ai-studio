"""Render EP08 deep cut. Place footage.json assets as <id>.mp4 in .preview/."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'.preview'
spec = importlib.util.spec_from_file_location("film", ROOT.parent/'scheme_EP08_V2/render.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
cv2.setNumThreads(2)
draft = json.loads((ROOT/'draft.json').read_text())
beats = draft['beats']
seconds = draft['duration']
fps = 30
GOLD,RED,WHITE = '#ffcb68','#ff684e','#fffaf0'
assert 98000/2000==49 and 208000/2000==104 and 104-49==55
assert (1000-200)*.1-30==50 and 208000-80*20*100==48000
assert 10000+4300+2483==16783 and 5000/(350-300)==100
assert len(beats)==23 and all(a['end'] < b['start'] for a,b in zip(beats,beats[1:]))
assert all(b['captions'][-1][0]<b['end']-b['start'] for b in beats[:20])

# B-roll edits are local to each recorded passage. Duration and focal point
# are independent of the live-revenue examples.
shots = {
 0:[(0,28893),(1.98,2561),(3.78,28883),(5.03,44069)],
 1:[(0,101542),(4.61,44076),(8.03,241),(11.03,914)],
 2:[(0,30011),(1.97,34470),(3.94,918),(5.31,18263)],
 3:[(0,44071),(2.18,101549),(5.59,28893),(8.07,42136),(9.98,42137),(12.01,18263)],
 17:[(0,42136),(3.69,42137),(6.54,42136),(8.96,4835),(11.29,41646),(14.84,918)],
 4:[(0,34470),(3.42,44071),(7.22,18263),(9.11,241)],
 5:[(0,2847),(3.3,3650),(8.1,28893),(11.2,2561)],
 6:[(0,44069),(2.4,241),(4.95,28893),(7.9,28883)],
 7:[(0,44071),(3.29,44076),(5.05,914),(9.03,101542),(12.84,4835)],
 16:[(0,34470),(1.97,41646),(6.47,44069),(10.12,44076),(11.93,44071),(14.36,914)],
 8:[(0,101549),(1.65,44071),(4.9,918),(7.38,2561),(9.76,44076),(12.6,44069),(14.55,28883)],
 9:[(0,2847),(3.55,3650),(6.64,18263),(9.74,4835)],
 10:[(0,30011),(3.76,241),(8.13,101549),(10.23,914),(12.52,42137),(15.84,44069),(18.55,44071),(20.36,28893)],
 11:[(0,42136),(3.13,41646),(5.99,101542),(9.86,30011),(13.5,4835),(16.37,18263)],
 12:[(0,101549),(4.86,241),(8.51,101542),(11.65,42137),(14.01,42136)],
 13:[(0,914),(3.01,44071),(5.29,2847),(6.84,41646),(9,44076),(11.67,4835),(15.27,42137)],
 14:[(0,101549),(4.25,44071),(7.61,44069),(10,18263),(12.66,2561)],
 18:[(0,44076),(3.56,42137),(5.12,34470),(7.67,44071),(11.06,101542)],
 19:[(0,44069),(2.99,42137),(6.11,18263),(9.75,34470),(13.78,41646),(16.31,42136)],
 15:[(0,241),(3.11,44076),(6.02,4835),(9.29,241)]}
centers = {241:.33,34470:.74,44071:.55,44076:.54,44069:.55,2847:.48,28883:.46,101542:.5}
chapters = {0:'一笔钱，两种回本日',1:'一笔钱，两种回本日',2:'一笔钱，两种回本日',
            3:'成交额能装进口袋吗',17:'成交额能装进口袋吗',4:'成交额能装进口袋吗',
            5:'回本的那一天',6:'回本的那一天',7:'谁承担停播风险',16:'谁承担停播风险',
            8:'谁承担停播风险',9:'谁承担停播风险',10:'谁承担停播风险',11:'另一份收入明细',
            12:'另一份收入明细',13:'现场验账',14:'现场验账',18:'已有门店怎么算',19:'已有门店怎么算',15:'签约前的一问'}
# 1-channel vignette and warm shadow roll-off, composed in BGR.
y,x = np.mgrid[:1920:6,:1080:6]
light = np.interp(y,[0,170,390,630,790,990,1180,1450,1700,1920],
                  [.23,.48,.96,1,.88,.50,.31,.23,.35,.12])*(1-.33*((x-540)/540)**2)
shade = cv2.resize(np.uint8(np.dstack((light*.98,light,light))*245),(1080,1920))

class Shot:
    def __init__(self,scene,index,length):
        _,n = shots[scene][index]
        self.cap = cv2.VideoCapture(str(CACHE/f'{n}.mp4'))
        assert self.cap.isOpened(),n
        self.fps = self.cap.get(5)
        total = (self.cap.get(7)-2)/self.fps
        self.rate = min(total/length,1.04 if n!=2847 else 1.2)
        self.offset = ((scene*31+index*17)%61)/61*(total-length*self.rate)
        self.focal = centers.get(n,.50)
        self.pos = -1
        self.length = length
        self.direction = (-1)**(scene+index)
    def read(self,s):
        k = int((self.offset+max(0,s)*self.rate)*self.fps)
        if k!=self.pos:
            if self.pos<0 or k-self.pos>8:
                self.cap.set(1,k)
            else:
                for _ in range(k-self.pos-1):
                    self.cap.grab()
            ok,self.img = self.cap.read()
            assert ok,(k,self.cap.get(7))
            self.pos = k
        h,w = self.img.shape[:2]
        frac = s/self.length
        z = (1-frac) if self.direction==-1 else frac
        H = int(h/(1.035+.105*z))
        W = int(H*9/16)
        l = min(w-W,max(0,int(w*(self.focal+.058*(z-.5))-W/2)))
        a = int(.41*(h-H))
        view = cv2.resize(self.img[a:a+H,l:l+W],(1080,1920))
        return cv2.multiply(view,shade,scale=1/230)

def text(d,x,y,s,n,c=WHITE,style='bold',limit=852,align='l'):
    film.text(d,x,y,s,n,c,style,limit,align,1 if n>52 else 0)

def mark(d,label,number='',detail='',color=GOLD):
    if not number:
        text(d,90,1100,label,102,WHITE,'serif')
        return
    text(d,94,920,label,51)
    text(d,86,1100,number,150,color)
    if detail:
        text(d,97,1282,detail,46,WHITE,'normal')

def receipt(d,title,rows):
    # Itemized printout. Blank rows stay offscreen until spoken.
    x,y=91,819
    end=y+128+95*len(rows)
    d.polygon([(x,y),(935,y),(935,end)]+[(935-i*8,end+7*(i%2)) for i in range(106)]+[(x,end)],fill='#f1e9d8')
    def ink(dx,dy,s,c,size,align='l'):
        d.text((dx,dy),s,font=film.face(size,'bold'),fill=c,anchor=align+'m')
    ink(135,y+56,title,'#534739',40)
    for j in range(135,900,20):
        d.line((j,y+106,j+10,y+106),'#9f9180',3)
    for j,(s,v) in enumerate(rows):
        ty=y+165+95*j
        ink(135,ty,s,'#2b3133',49)
        ink(883,ty,v,'#a42e15' if j==len(rows)-1 else '#222831',57,'r')

def graphic(i,t,d):
    if i==0:
        text(d,89,925,'同样说回本',108,WHITE,'serif')
        if t>=1.4:
            text(d,88,1162,'怎么差',111)
            if t>=1.96:
                text(d,457,1145,'55',279,GOLD,'digits')
                text(d,696,1157,'天？',117,GOLD)
    elif i==1:
        if t<4.6:
            text(d,97,1160,'潮新闻    2025.04.14',43)
        elif t>=11: mark(d,'无人直播','还得招人？')
    elif i==2:
        rows=[('加盟费','98,000')]
        if t>=3.94:rows.append(('设备、场地、人员','110,000'))
        if t>=6.87:rows.append(('合计投入','208,000'))
        receipt(d,'李女士自述    /    金额（元）',rows)
    elif i==3:
        if 2.1<=t<5.6:mark(d,'据李女士回忆','每天至少 100 元' if t<4.22 else '三个月回本？')
        if t>=7:mark(d,'她提到的 100 元','成交额？' if t<9.98 else '还是净剩？')
    elif i==17:
        if t<2.1:return
        rows=[('成交额','1,000')]
        if t>=5.08:rows.append(('预计佣金  10%','100'))
        if t>=6.54:rows=[('扣除退货','1,000 - 200'),('成交净额','800')]
        if t>=8.96:rows[1]=('结算佣金  10%','80')
        if t>=11.29:rows.append(('投流费用','- 30'))
        if t>=13.14:rows.append(('房租人工未扣','50'))
        receipt(d,'举例    /    按成交净额计佣（元）',rows)
    elif i==4:
        if 1.82<=t<9.11:
            mark(d,'假设每天都播','20 个号' if t<4.54 else '20 × 100 元' if t<7.22 else '每天 2,000 元','扣除新增开销后' if t>=4.54 else '')
        elif t>=9.95:mark(d,'已计入投入的开销','只算一次')
    elif i==5:
        # A single scale for both definitions of payback.
        if t<1.84:return
        n,amt,tag=(49,'98,000','收回加盟费') if t<8.1 else ((90,'180,000','还差 28,000 元') if t<13.23 else (104,'208,000','收回全部投入'))
        text(d,95,879,'假设每天净剩 2,000 元',47)
        text(d,90,1046,f'第 {n} 天',130,GOLD)
        if t>=({49:3.3,90:9.77,104:13.23}[n]):
            text(d,96,1219,f'{amt} 元   /   {tag}',53)
        d.line((100,1332,923,1332),'#887c69',6)
        for k in (49,90,104):
            if k<=n:
                xx=100+int(823*k/104)
                d.line((100,1332,xx,1332),GOLD,8)
                d.ellipse((xx-12,1320,xx+12,1344),GOLD)
    elif i==6:
        if t>=2.4:mark(d,'多出的 11 万元','110,000 ÷ 2,000' if t<6.95 else '晚了 55 天','104 天 - 49 天' if t>=6.95 else '')
    elif i==7:
        if 1<=t<5:mark(d,'据李女士自述','20 个号反复被封' if t<3.29 else '有的 3 天，有的 7 天','',RED)
        if t>=10.48:mark(d,'缺少逐号开播和结算记录','实际盈亏未知')
    elif i==16:
        if 1.97<=t<10.1:
            text(d,98,882,'2025.03.17    抖音集团副总裁李亮',43)
            if t>=6.47:text(d,91,1046,'虚拟人直播',99)
            if t>=7.88:text(d,91,1205,'真人驱动，实时互动',85,GOLD)
            text(d,100,1337,'当时公开表态    /    据 IT 之家报道',34,WHITE,'normal')
        elif t>=11.93:mark(d,'镜头之外','谁来上班？')
    elif i==8:
        if t>=5.78:
            for j in range(20):
                x=100+164*(j%5);y=725+115*(j//5)
                c=RED if t>=15.52 else GOLD
                d.rounded_rectangle((x,y,x+138,y+90),11,outline=c,width=4)
                if t>=15.52:d.line((x+49,y+45,x+89,y+45),RED,7)
                else:d.polygon([(x+57,y+25),(x+57,y+65),(x+89,y+45)],c)
            text(d,95,1281,'20 家店' if t<7.38 else '同一串钥匙' if t<9.76 else '20 个号，共用一种方式' if t<15.52 else '也可能一起停',76,WHITE)
    elif i==9:
        if t<3.55:mark(d,'举例    /    少播 10 天','一个号' if t<2.31 else '少攒 1,000 元')
        elif t<6.64:mark(d,'20 个号，各少播 10 天','20 × 1,000' if t<5.17 else '少攒 2 万元')
        else:mark(d,'假设测算    /    90 天回本缺口','2.8 万元' if t<8.23 else '4.8 万元','2.8 万 + 2 万    /    并非实际亏损' if t>=8.23 else '',RED)
    elif i==10:
        if t<3.76:mark(d,'播不起来，谁兜底？')
        elif t<12.52:
            text(d,96,870,'公司负责人回应    /    潮新闻转引',41)
            for j,(a,s) in enumerate([(6.18,'否认夸大宣传'),(8.13,'称软件为一次性买断'),(10.23,'称培训会讲平台规则')]):
                if t>=a:text(d,93,980+143*j,s,80,GOLD if j==1 else WHITE,'serif')
        elif t>=17:mark(d,'交付软件那天','卖家可能已交货' if t<20.36 else '买家才刚开始')
    elif i==11:
        if 5.99<=t<13.5:
            text(d,94,908,'另一家企业，另一笔生意',60)
            if t>=7.51:text(d,93,1043,'新民晚报',112,GOLD,'serif')
            if t>=7.51:text(d,98,1167,'2024.03.26     第 9 版    /    帮侬忙',41)
            if t>=11.65:text(d,98,1294,'冯先生自述    /    年加盟费 6.5 万元',46)
        if t>=14.69:mark(d,'经销商大半年总收入','167.83 元' if t>=16.37 else '收入明细','据《新民晚报》报道')
    elif i==12:
        if t<10:
            rows=[('收入合计','167.83')]
            if t>=3.08:rows.append(('开户奖','100.00'))
            if t>=4.86:rows.append(('交易奖','43.00'))
            if t>=6.64:rows.append(('团购佣金' if t>=8.51 else '余下','24.83'))
            receipt(d,'冯先生提供的收入明细    /    元',rows)
        elif t<14:mark(d,'两个项目，收益不能互推')
        else:mark(d,'进账的钱，谁付的？')
    elif i==13:
        if t<5.29:
            if t>=3.01:mark(d,'先关掉最好的那个号')
        else:
            for n,(s,v) in enumerate([(5.29,'随机挑一个月'),(6.84,'看同一批开通的账号'),(9,'保留零成交账号'),(12.99,'单列退款和奖励')]):
                if t>=s:text(d,98,851+131*n,v,70,GOLD if n==3 else WHITE)
    elif i==14:
        for j in range(10):
            x,y=96+j%5*167,803+j//5*129
            d.rounded_rectangle((x,y,x+145,y+107),13,fill='#a66c2c' if j<2 and t>=1.31 else '#262c35')
            if (j<2 and t>=1.31) or (j>=2 and t>=2.91):
                text(d,x+72,y+53,'500' if j<2 else '0',51,WHITE if j<2 else '#bbc0c8','bold',135,'m')
        text(d,96,736,'假设    /    同一批 10 个号（元）',44)
        if t>=4.25:
            eq='1,000 ÷ 2' if t<7.61 else '1,000 ÷ 10'
            if t>=8.85:eq+=' = 100'
            elif 6.45<=t<7.61:eq+=' = 500'
            text(d,91,1167,eq,88,GOLD)
            text(d,96,1313,'只算出单的号' if t<7.61 else '全部账号都算' if t<14.1 else '平均值差了 5 倍',62)
    elif i in (18,19):
        if i==18 and t<5.12:mark(d,'如果你已经有一家店')
        elif i==18:
            rows=[('原来每天净剩','300')]
            if t>=9.9:rows.append(('使用后每天净剩','350'))
            if t>=11.06:rows.append(('一次性软件费','5,000'))
            receipt(d,'门店假设    /    金额（元）',rows)
        elif t<9.75:
            mark(d,'只算新增的那一笔','350 - 300' if t<4.92 else '每天多 50 元' if t<6.11 else '5,000 ÷ 50' if t<8.13 else '100 个开播日','假设每天稳定多赚 50 元' if t>=6.11 else '')
        elif t<15.03:mark(d,'同店，同款，相近时段' if t>=12.2 else '先做一组对照')
        else:mark(d,'省下的工时' if t<16.31 else '工时、投流和退货' if t>=17.68 else '多花的投流费')
    elif i==15 and t>=3.11:
        text(d,92,862,'如果软件能开，直播却停了',60)
        for j,(a,s) in enumerate([(6.02,'谁来处理？'),(6.94,'几天解决？'),(7.81,'解决不了退多少？')]):
            if t>=a:text(d,94,998+139*j,s,86,GOLD if j==2 else WHITE,'serif')

@lru_cache(6)
def overlay(i,slot,caption):
    t=slot/30+.00001
    im=Image.new('RGBA',(1080,1920))
    d=ImageDraw.Draw(im)
    d.rectangle((90,117,100,166),RED)
    text(d,121,141,'老雷拆暗账',40,WHITE,'serif')
    text(d,361,143,'EP.08',43,GOLD,'digits')
    text(d,926,143,'情景示意',32,WHITE,'normal',215,'r')
    if i!=0:text(d,92,223,chapters[i],38,WHITE,'normal')
    graphic(i,t,d)
    if i==1 and t<4.6:im.paste(film.news,(92,921))
    if caption:text(d,515,1472,caption,58,WHITE,'bold',860,'m')
    arr=np.array(im)
    alpha = arr[:,:,3].copy()
    edges = np.where((alpha>0)&(alpha<255))
    return cv2.cvtColor(arr,cv2.COLOR_RGBA2BGR),alpha,edges,alpha[edges][:,None].astype('f')/255

def frame(b,t,cam):
    i=b['scene']
    u=max(0,t-b['start'])
    cuts=shots[i]
    j=max(k for k,(start,_) in enumerate(cuts) if start<=u)
    if cam.get('j')!=j:
        length=(cuts[j+1][0] if j+1<len(cuts) else beats[beats.index(b)+1]['start']-b['start'])-cuts[j][0]
        cam.update(j=j,shot=Shot(i,j,length))
    frame=cam['shot'].read(u-cuts[j][0])
    cues=b['captions']
    at,s=next((a,s) for a,s in reversed(cues) if a<=u)
    if t>b['end']+.23:s=''
    # The pull quote may change partway through a subtitle.
    insert={0:[1.96],1:[11],7:[1],8:[15.52],14:[14.1],18:[9.90],19:[12.2]}
    slot=max([at]+[v for v in insert.get(i,[]) if v<=u])
    layer,mask,edges,a=overlay(i,math.ceil(slot*30),s)
    soft = frame[edges]*(1-a)+layer[edges]*a
    cv2.copyTo(layer,mask,frame)
    frame[edges]=soft
    return frame

def progress(frame,t):
    cv2.line(frame,(93,1578),(931,1578),(85,91,98),4)
    cv2.line(frame,(93,1578),(93+int(838*t/seconds),1578),(104,204,254),5)
    return frame

def cover():
    lens = cv2.VideoCapture(str(CACHE/'44076.mp4'))
    lens.set(1,int(lens.get(7)*.16))
    ok,im = lens.read()
    assert ok
    h,w=im.shape[:2]
    left=int(.54*w-.28125*h)
    img=cv2.resize(im[:,left:left+round(h*9/16)],(1080,1920))
    grad=np.interp(np.arange(1920),[0,200,710,910,1110,1360,1920],[.39,.90,1.18,.91,.40,.18,.34])
    art=Image.fromarray(np.clip(img[:,:,::-1]*grad[:,None,None]+[2,3,4],0,255).astype('uint8'))
    d=ImageDraw.Draw(art)
    d.rectangle((88,127,101,182),RED)
    text(d,124,152,'老雷拆暗账',51,WHITE,'serif')
    text(d,944,156,'EP.08',54,GOLD,'digits',200,'r')
    d.ellipse((89,797,116,824),fill=RED)
    text(d,145,810,'AI 无人直播',55)
    text(d,86,997,'同样算回本',151,WHITE,'bold')
    text(d,89,1276,'怎么差',126)
    text(d,500,1257,'55',341,GOLD,'digits')
    text(d,766,1280,'天？',114,GOLD,'bold',270)
    d.line((96,1454,917,1454),GOLD,4)
    text(d,94,1539,'9.8 万加盟费  /  20.8 万总投入',51,WHITE,'normal')
    art.save(ROOT/'cover_9x16.png')


def check():
    proof=Image.new('RGB',(6*191,7*340))
    for j,b in enumerate(beats[:20]):
        for k,dt in enumerate(([2.35,5.4] if j==0 else [b['captions'][len(b['captions'])//2][0]+.13,b['end']-b['start']-.15])):
            f=frame(b,b['start']+dt,{})
            proof.paste(Image.fromarray(cv2.resize(f,(191,340))[:,:,::-1]),(((2*j+k)%6)*191,((2*j+k)//6)*340))
    proof.save(CACHE/'qa.jpg',quality=93)

def render():
    base=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-',
          '-i',str(ROOT/'mixed_audio.m4a')]
    codec=['-map','0:v','-map','1:a','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart']
    master=['-preset','veryfast','-crf','20','-maxrate','2180k','-bufsize','4600k','-c:a','copy',str(ROOT/'output.mp4')]
    preview=['-vf','scale=720:1280:flags=fast_bilinear','-preset','veryfast','-b:v','493k','-maxrate','1040k','-bufsize','1800k',
             '-c:a','aac','-b:a','96k',str(ROOT/'preview.mp4')]
    with subprocess.Popen(base+codec+master+codec+preview,stdin=subprocess.PIPE) as enc:
        n=0
        for j,b in enumerate(beats[:20]):
            cam={}
            print(n,b['title'],flush=True)
            while n/fps<beats[j+1]['start']:
                t=n/fps
                enc.stdin.write(memoryview(progress(frame(b,t,cam),t)))
                n+=1
        # The approved pen/voice closer starts at 64.34 s in V3.
        tail=cv2.VideoCapture(str(ROOT.parent/'scheme_EP08_V3/output.mp4'))
        tail.set(1,int(tail.get(7))-(round(seconds*fps)-n))
        while n<round(seconds*fps):
            ok,img=tail.read()
            assert ok,n
            enc.stdin.write(memoryview(progress(img,n/fps)))
            n+=1
        enc.stdin.close()
        assert enc.wait()==0
    assert (ROOT/'preview.mp4').stat().st_size<25*1024*1024

if __name__=='__main__':
    cover()
    check() if '--check' in sys.argv else render()
