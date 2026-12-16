"""EP09 recut. Uses the original shots in ../scheme_EP09_DY/.preview/."""
import importlib.util
import json
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
original = ROOT.parent / 'scheme_EP09_DY'
spec = importlib.util.spec_from_file_location('ep09', original/'render.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
draft = json.loads((ROOT/'draft.json').read_text())
beats = v.beats = draft['beats']
v.duration = draft['duration']
v.timeline = [(round(b['start']*v.FPS) if j else 0,j) for j,b in enumerate(beats)]
v.edit = [
    [(0,796,3,.505),(2.37,43268,2,.60)],
    [(0,18264,1,.37),(1.88,4982,4,.46)],
    [(0,43268,5.1,.53),(1.43,18264,7,.43),(2.82,237,4,.55)],
    [(0,1744,8,.33)],
    [(0,41229,2,.54),(2.2,18264,4,.43),(4.6,4982,8,.48),(7.7,43935,2,.5)],
    [(0,4993,2,.55),(3.14,3573,2,.70),(5.7,810,25,.58)],
    [(0,3574,1,.55),(1.9,43270,1,.50)],
    [(0,3578,6.8,.55),(2.9,43940,1,.48)],
    [(0,1744,3,.33),(2.2,4982,9,.5)],
    [(0,43270,.8,.5)],
    [(0,43270,3.64,.5),(1.78,818,3.3,.496)],
]
assert len(v.edit)==len(beats)
assert all(a['end']+.60<=b['start'] for a,b in zip(beats,beats[1:]))
assert all(b['captions'][-1][0]<b['end']-b['start'] for b in beats)
assert all(v.shot_path(i).is_file() for row in v.edit for _,i,_,_ in row)
v.ROOT = ROOT
CACHE = ROOT/'.preview'
CACHE.mkdir(exist_ok=True)
if __name__=='__main__' and '--plates' in sys.argv:
    v.backplates(CACHE/'plates.mp4')
    sys.exit()

label, font, WHITE, GOLD = v.label, v.font, v.WHITE, v.GOLD

def overlay(j,t):
    im=Image.new('RGBA',(v.W,v.H))
    d=ImageDraw.Draw(im)
    b=beats[j]
    cap=next(s for a,s in reversed(b['captions']) if t>=a)
    outro=j==10 and t>=5.28
    if not outro:
        label(d,76,146,'老雷拆暗账',46,WHITE,'s',260,'lm',1)
        flag={2:'情景示意',3:'年报原文',7:'全球口径',8:'中国大陆星礼卡',
              9:'中国大陆星礼卡',10:'中国大陆星礼卡'}.get(j,'假设算例')
        if j:label(d,946,146,flag,39,WHITE,'n',338,'rm')
    if j==0:
        d.rectangle((75,572,719,667),fill=v.JADE)
        d.text((397,618),'星巴克储值卡  /  假设算例',font=font(49,'h'),anchor='mm',fill=WHITE)
        label(d,73,818,'你刷 9 元',149,WHITE,'h',860,'lm',3)
        label(d,73,1032,'店记收入 10 元',134,GOLD,'h',860,'lm',3)
        if t>=2.34:label(d,80,1270,'多的 1 元，谁付的？',83,WHITE,'h',854,'lm',1)
    elif j==1:
        if t<1.88:
            label(d,512,1042,'没人多付',151,GOLD,heavy=3)
        else:
            v.cards(im,506,846)
            label(d,514,1123,'这 1 元来自整批卡里',68)
            label(d,514,1242,'预计花不掉的余额',83,GOLD)
    elif j==2 and t>=2.82:
        label(d,514,1129,'老雷看储值，分两笔账',71,GOLD)
        label(d,515,1258,'你的余额  /  商家的收入',62)
    elif j==3:
        label(d,513,598,'星巴克 2026 财年年报',65)
        label(d,514,706,'Form 10-K   /   Stored Value Cards',43,WHITE,'n')
        label(d,511,888,'“in proportion to stored',68,GOLD)
        label(d,511,981,'value card redemptions”',68,GOLD)
        if t>=2.21:label(d,517,1192,'按实际兑换进度确认收入',65,WHITE,heavy=1)
    elif j==4:
        if t<4.6:
            label(d,512,1089,'10 人 × 100 元',103,GOLD,heavy=1)
            if t>=2.2:label(d,512,1240,'先欠着咖啡，充值时收入为零',58)
        else:
            rows=[('合计充值','1,000')]
            if t>=5.84:rows.append(('预计会用','900'))
            if t>=7.81:rows.append(('预计不用','100'))
            v.slip(im,t-4.6,rows,'同一批卡  /  假设算例（元）',595)
    elif j==5:
        rows=[('消费进度','9 / 900 = 1%')]
        if t>=3.18:rows.append(('同步确认','100 x 1% = 1'))
        v.slip(im,t,rows,'同一批卡  /  假设算例（元）',596)
        if t>=5.69:label(d,517,1242,'9 ＋ 1 ＝ 10 元',104,GOLD,heavy=2)
    elif j==6:
        label(d,515,1031,'店里记 10 元',109,WHITE,heavy=1)
        label(d,515,1214,'你的卡只扣 9 元',99,GOLD,heavy=2)
    elif j==7:
        if t<2.9:
            label(d,516,1084,'真实数据  /  全球',84,GOLD)
            label(d,516,1238,'星巴克 2026 财年',73)
        else:
            label(d,513,791,'全球储值卡未兑换收入',69)
            label(d,513,985,'2.222 亿美元',139,GOLD,heavy=2)
            label(d,512,1199,'星巴克 2026 财年年报  /  直营及授权',45)
    elif j==8:
        if t<2.2:v.cards(im,654,833)
        else:
            label(d,515,737,'中国大陆星礼卡',76)
            label(d,516,953,'到期自动延 3 年',113,GOLD,heavy=1)
            if t>=4.1:label(d,516,1114,'再到期，再延 3 年',59)
            label(d,516,1250,'来源  /  星巴克中国帮助中心',44)
    elif j==9 or (j==10 and t<1.78):
        label(d,515,782,'星礼卡查余额',93,GOLD,heavy=1)
        label(d,514,996,'已绑定，打开星巴克 App',66)
        label(d,514,1134,'到店消费时，请咖啡师查',66)
        label(d,514,1272,'星巴克中国  /  星礼卡常见问题 26',42)
    elif outro:
        label(d,519,1153,'老雷拆暗账',84,GOLD,'s',678,'mm',2)
    if j and t<b['end']-b['start']+.24 and not (j==1 and t<1.25) and not outro:
        v.caption(d,cap,cap in ['按比例','什么时候算收入？','三年前就有人请过你了'])
    return im

# The close-ups behind the quote and instructions need more contrast.
base_frame=v.frame
def frame(raw,j,t):
    if j in (0,3,9) or (j==2 and t>=2.82) or (j==10 and t<1.78):
        raw=cv2.convertScaleAbs(raw,alpha=.67 if j==0 else .47)
    return base_frame(raw,j,t)

v.frame=frame
v.overlay=overlay
v.keys=[[2.34],[1.88],[2.82],[2.21],[2.2,4.6,5.84,7.81],[3.18,5.69],[],[2.9],[2.2,4.1],[],[1.78,5.28]]
v.motion={4:(4.6,4.82),5:(0,.22)}
for j,(a,b) in v.motion.items():v.keys[j].append(b)
v.shot_path=lambda i: original/'.preview'/f'{i}.mp4'
v.CACHE=CACHE

def cover():
    img=Image.open(original/'cover_9x16.png').convert('RGB')
    d=ImageDraw.Draw(img)
    d.rectangle((73,224,779,314),fill=v.JADE)
    d.text((426,267),'星巴克储值卡  /  假设算例',font=font(52,'h'),anchor='mm',fill=WHITE)
    img.save(ROOT/'cover_9x16.png')

v.cover=cover
if __name__=='__main__':
    if '--check' not in sys.argv:
        v.main()
    else:
        cover()
        feed=cv2.VideoCapture(str(CACHE/'plates.mp4'))
        samples=[[0,2.75],[.36,2.8],[.6,2,3.3],[1,3,4.8],
                 [.64,3,5,6.65,8.7],[1,4.7,6],[.45,2.4],[1,3.6,5.66],
                 [1,3,5.6],[.6,2],[1,2.4,4.3,5.48]]
        sheet=[]
        for j,ts in enumerate(samples):
            for t in ts:
                feed.set(1,round((beats[j]['start']+t)*v.FPS))
                ok,raw=feed.read()
                assert ok
                sheet.append(cv2.resize(v.frame(raw,j,t),(184,327),interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(CACHE/'proof.jpg'),v.np.vstack([v.np.hstack(sheet[x:x+8])for x in range(0,len(sheet),8)]))
