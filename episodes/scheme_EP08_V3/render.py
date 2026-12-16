"""Render the approved EP08 closing cut with the footage directory used by EP08_V2."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("documentary", ROOT.parent/'scheme_EP08_V2/render.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)
draft = json.loads((ROOT/'draft.json').read_text())
film.duration = duration = draft['duration']
assert (130-100)*20*80 == 208000-20*80*100 == 48000
assert [b['start'] for b in draft['beats'][9:]] == [55.76,64.34,69.05,77.97]
film.captions = [(a,s) for a,s in film.captions if a<55.52]+[(55.3,"")]
film.CUTS = [cut for cut in film.CUTS if cut[0]<55.52]+[
    (55.70,101549,0,.535,1.1),(58.38,914,8,.44,1.35),(59.8,3650,3,.5,1.3),
    (61.12,41646,1,.58,1.1),(64.24,30011,5,.48,1.15),(67.1,241,5,.365,1.15),
    (68.95,44076,7,.52,.91),(71.10,241,6,.4,1)]
subs = [(55.7,'一个号一天'),(57.1,'就差三十块'),(58.38,'可二十个号'),(59.80,'八十天'),
        (61.12,'离回本，还差'),(62.15,'四万八！'),(63.72,''),(64.24,'所以下回再有人跟你说'),
        (65.68,'三个月回本'),(67.10,'你就问他一句'),(68.35,''),(68.95,'回的是哪个本？'),
        (71.10,'是你收我的'),(72.75,'九万八'),(74.24,'还是我掏出去的'),(76.02,'二十万八？'),
        (77.18,''),(77.91,'我是老雷'),(78.86,'专拆那些'),(79.86,'没人给你算的账'),(81.32,'')]

# Reconstructed prop. Amounts are on the paper plane, with moving light and focus.
def paper():
    rng = np.random.default_rng(8)
    y,x = np.mgrid[:2100,:1440]
    grain = rng.normal(0,4.2,x.shape)+cv2.resize(rng.normal(0,2,(450,310)),(1440,2100))
    fibers = cv2.resize(rng.normal(0,9,(52,720)),(1440,2100))
    table = 43+fibers+grain*.57+np.sin(x/14+y/42)*3
    sheet = np.dstack([table*1.22,table*.78,table*.57])
    sheet[:,78:1362] *= .48
    sheet[90:2020,92:1348] = (np.array([242,235,215])+grain[90:2020,92:1348,None])
    img = Image.fromarray(np.clip(sheet,0,255).astype('uint8'))
    d = ImageDraw.Draw(img)
    def print_at(x,y,s,sz,style='normal',color='#293138',align='l'):
        d.text((x,y),s,fill=color,font=film.face(sz,style),anchor=align+'m')
    print_at(265,312,'项目报价单',88,'serif')
    print_at(1174,320,'NO.  008',60,'digits','#90352c','r')
    d.line((200,404,1230,404),'#202c31',6)
    d.line((200,418,1230,418),'#202c31',2)
    print_at(250,498,'项目名称     /     数字人直播',42)
    print_at(1215,498,'情景示意',36,'normal','#71685f','r')
    for pos in (600,908,1235,1580):
        d.line((200,pos,1230,pos),'#746d64',2)
    print_at(222,755,'加盟费',75,'bold')
    print_at(222,1075,'总投入',75,'bold')
    print_at(216,1650,'另计项目',42)
    print_at(1206,1650,'设备   ·   场地   ·   人员',45,'normal','#534d47','r')
    print_at(211,1720,'据当事人自述整理，非原始凭证',36,'normal','#655c56')
    print_at(217,1820,'老雷拆暗账     /     第 08 期',38,'serif')
    blank = np.array(img)
    print_at(1141,756,'9.8 万',153,'bold','#202629','r')
    return blank,np.array(img)

def loop(x,y,w,h,tilt=0):
    theta = np.linspace(-1.19,5.3,45)
    return np.column_stack((x+w*np.cos(theta)-tilt*np.sin(theta),y+h*np.sin(theta)))

# Red rollerball strokes in page coordinates, with a pen lift between characters.
strokes = [
    (75.25,75.69,[(645,1034),(650,1016),(664,996),(686,986),(710,988),(721,1002),
                   (720,1021),(704,1046),(631,1134),(677,1121),(720,1111)]),
    (75.74,76.08,loop(800,1057,45,72,20)),
    (76.11,76.16,loop(868,1113,5,5)),
    (76.18,76.61,[(956+45*np.sin(2*s)+19*np.cos(s),1049-73*np.cos(s))
                  for s in np.linspace(0,6.4,78)]),
    (76.65,76.79,[(1040,994),(1122,979),(1213,971)]),
    (76.82,76.99,[(1122,986),(1101,1042),(1080,1078),(1051,1107),(1018,1136)]),
    (77.01,77.21,[(1108,1038),(1175,1026),(1156,1088),(1130,1126),(1107,1100)]),
    (77.25,77.54,[(609,1182),(798,1163),(1042,1154),(1236,1156)])]

def ink(sheet,t):
    tip = None
    for a,b,path in strokes:
        if t<a:
            if tip is not None:
                tip += (np.array(path[0])-tip)*film.ease((t-end)/(a-end))
            break
        end = b
        pts = np.asarray(path,'f')
        lengths = np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        dist = min(1,(t-a)/(b-a))*lengths[-1]
        tip = np.array([np.interp(dist,lengths,col) for col in pts.T])
        line = np.vstack([pts[lengths<dist],tip]).astype('int32')
        cv2.polylines(sheet,[line],False,(166,33,18),12,cv2.LINE_AA)
        cv2.polylines(sheet,[line],False,(194,45,21),6,cv2.LINE_AA)
    return tip

def rollerball():
    # Metallic cone, brushed ferrule and lacquer barrel. The nib points down-left.
    y,x = np.mgrid[:1280,:1280].astype('f')
    u = (.78*x+.626*(1280-y))
    v = (.626*x-.78*(1280-y))
    radius = np.interp(u,[0,6,31,35,42,223,232,240,252,258,420,1500],
                         [3,7,9,15,16,68,69,67,71,72,77,86])
    z = v/radius
    shine = np.interp(z,[-1,-.93,-.86,-.58,-.51,-.48,-.39,-.19,0,.36,.54,.59,.65,.79,.96,1],
                     [24,178,76,55,231,255,223,134,93,37,9,63,80,42,175,29])
    metal = np.dstack([shine*1.07,shine*.99,shine*.87])
    tube = metal*.17+np.array([16,14,13])
    body = np.where(((u<233)|((u>245)&(u<256))|((u>470)&(u<491)))[:,:,None],metal,tube)
    body[(u<6)] = [110,24,12]
    sprite = np.dstack([body,np.clip((radius-abs(v))*255,0,255)])
    sprite[u>340] = cv2.GaussianBlur(sprite,(21,21),6)[u>340]
    return np.clip(sprite,0,255).astype('uint8')

def pen(scene,tip,t):
    if t<74.91 or t>=77.88:
        return
    if tip is None:
        tip = np.array([645.,1034.])
    lift = (1-film.ease((t-74.91)/.34))+max(0,(t-77.54)/.34)**2
    x,y = (tip+np.array([810,-680])*lift).astype(int)
    if x>=1440 or y<1:
        return
    mask = np.zeros((525,360),np.uint8)
    cv2.line(mask,(x//4,y//4+5),(x//4+208,y//4-41),145,17,cv2.LINE_AA)
    shadow = cv2.resize(cv2.GaussianBlur(mask,(43,43),10),(1440,2100))
    scene[:] = scene*(1-shadow[:,:,None]/255.)
    h,w = min(y,1280),min(1440-x,1280)
    region = scene[y-h:y,x:x+w]
    brush = sprite[-h:,:w]
    alpha = brush[:,:,3:]/255.
    region[:] = region*(1-alpha)+brush[:,:,:3]*alpha

def invoice(t):
    sheet = papers[int(t>=72.75)].copy()
    tip = ink(sheet,t)
    pen(sheet,tip,t)
    if t>=77.91:
        sheet = seal(sheet)
    # Push in toward the question, then pull back to reveal the total and signature.
    f = film.ease((t-71.1)/2)
    g = film.ease((t-73.82)/1.22)
    h = film.ease((t-77.91)/3.69)
    target = np.float32([[97,52],[1290,39],[1382,2060],[51,2048]])
    target -= [722,792+f*28+g*160+h*128]
    target *= .766+.063*f-.042*g-.086*h
    target = target@cv2.getRotationMatrix2D((0,0),4-1*f+3*g-2*h,1)[:,:2].T
    target += [539-26*g+8*np.sin(t*2),830+6*np.cos(t*3)]
    mat = cv2.getPerspectiveTransform(np.float32([[92,90],[1348,90],[1348,2020],[92,2020]]),target.astype('f'))
    arr = cv2.warpPerspective(sheet,mat,(1080,1920),borderMode=cv2.BORDER_REPLICATE)
    focus = 810+g*85+h*114
    falloff = np.clip((np.abs(Y-focus)-230)/330,0,1)
    blur = cv2.resize(cv2.GaussianBlur(cv2.resize(arr,(270,480)),(13,13),2.2),(1080,1920))
    light = np.interp(Y,[0,180,370,570,875,1110,1240,1440,1600,1920],
                      [.17,.39,.65,.89,.99,.94,.83,.21,.15,.06])
    light *= 1-.33*((X-485)/610)**2
    light *= 1-.37*np.clip((X*.52-Y+145+75*np.sin(t*.9))/200,0,1)
    tint = cv2.resize(np.float32(np.dstack((light,light*.978,light*.936))),(1080,1920))
    blurmix = cv2.resize(np.float32(falloff),(1080,1920))[:,:,None]
    return Image.fromarray(np.uint8((arr*(1-blurmix)+blur*blurmix)*tint))

def seal(sheet):
    stamp = Image.new('L',(630,166))
    d = ImageDraw.Draw(stamp)
    d.rounded_rectangle((10,9,620,155),12,outline=246,width=8)
    d.text((315,80),'老雷拆暗账',font=film.face(105,'serif'),anchor='mm',fill=255,stroke_width=1)
    alpha = np.array(stamp.rotate(-6,expand=True))/255.
    alpha *= np.random.default_rng(88).uniform(.64,1,alpha.shape)
    area = sheet[1300:1300+alpha.shape[0],530:530+alpha.shape[1]]
    area[:] = area*(1-alpha[:,:,None])+np.array([164,33,12])*alpha[:,:,None]
    return sheet

def frame(foot,t):
    if t<55.7:
        return film.frame(foot,t)
    im = invoice(t) if t>=71.1 else foot.at(t)
    d = ImageDraw.Draw(im)
    def txt(x,y,s,n,c=film.WHITE,style='bold'):
        film.text(d,x,y,s,n,c,style,stroke=int(n>84))
    d.rectangle((90,123,100,169),film.RED)
    txt(121,143,'老雷拆暗账',38,film.WHITE,'serif')
    txt(358,147,'EP.08',41,film.GOLD,'digits')
    film.text(d,930,146,'情景示意' if t<71.1 else '报价单示意',30,film.WHITE,'normal',align='r')
    if t<64.24:
        d.rectangle((96,819,104,852),film.RED)
        txt(127,835,'假设每号每天净剩 100 元',41)
        if t<58.38:
            txt(90,1010,'130 - 100',140)
            if t>=57.1:
                txt(90,1218,'差 30 元',130,film.GOLD)
        elif t<61.12:
            txt(90,990,'30 元 × 20 个号',98,film.GOLD)
            if t>=59.8:
                txt(90,1190,'× 80 天',119)
        else:
            txt(90,972,'离回本还差',84)
            if t>=62.15:
                txt(88,1170,'48,000',270,film.RED,'digits')
                txt(671,1224,'元',63,film.RED)
                txt(94,1346,'20.8 万投入 - 16 万净收益',42)
            else:
                txt(90,1208,'20.8 万 - 16 万',89,film.GOLD)
    elif 68.95<=t<71.1:
        txt(92,938,'回的是',114,film.WHITE,'serif')
        txt(85,1154,'哪个本？',186,film.GOLD,'serif')
    sub = next(s for a,s in reversed(subs) if t>=a)
    if sub and not 68.95<=t<71.1:
        film.text(d,515,1470,sub,58,film.WHITE,'bold',850,'m',1)
    d.rectangle((93,1576,931,1579),'#655F55')
    d.rectangle((93,1575,93+int(t/duration*838),1580),film.GOLD)
    return im

if __name__=='__main__':
    foot = film.Footage(Path(sys.argv[1]))
    Y,X = np.mgrid[:1920:5,:1080:5].astype('f')
    papers,sprite = paper(),rollerball()
    if '--check' in sys.argv:
        samples = [54,57.5,60,63,65,67.5,70,71.8,73.4,75.38,75.97,76.6,77.32,77.7,78.1,81]
        proof = Image.new('RGB',(1080,1920))
        for i,t in enumerate(samples):
            proof.paste(frame(foot,t).resize((270,480)),(270*(i%4),480*(i//4)))
        proof.save(Path(sys.argv[1])/'qa3.jpg',quality=94)
        sys.exit()
    film.frame(foot,1.95,cover=True).save(ROOT/'cover_9x16.png')
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30',
           '-i','-','-i',str(ROOT/'mixed_audio.m4a'),'-c:v','libx264','-crf','20','-preset','veryfast',
           '-maxrate','2500k','-bufsize','5000k','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',
           str(ROOT/'output.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for i in range(round(duration*30)):
            enc.stdin.write(frame(foot,i/30).tobytes())
        enc.stdin.close()
        assert enc.wait()==0
