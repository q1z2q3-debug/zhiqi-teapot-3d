# -*- coding: utf-8 -*-
"""P8 · 升级对照板：v3.6 线源 / v3.8 线相位升级 + 判据体检矩阵"""
import json,os
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
G=json.load(open(os.path.join(A,"line_v38_geom.json")));OV=G["overlay"];AU=G["phase_audit"]
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
W,H=1500,1000;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
d.text((30,16),"铸铁壶升级 · 相位能力回流对照板",font=f(30),fill=(25,25,25))
d.text((30,58),"主网格逐字节未动；升级＝相位体检扩容 + 线叠加层（藤编/挂环/肩孔/铭文）",font=f(17),fill=(90,88,82))
# 两栏图（直接用升级版四视 PNG 裁左半的正视格，与 v3.6 四视 PNG 同格并置）
p36=Image.open(os.path.join(A,"线源铸铁壶_完整拓扑线框四视图.png")).convert("RGB")
p38=Image.open(os.path.join(A,"线源铸铁壶_升级版_四视与叠加层.png")).convert("RGB")
for i,(img,title,sub) in enumerate([(p36,"v3.6 线源（主网格）","真源＝逐行边界点→折线→线性插值"),
                                     (p38,"v3.8 线相位升级（同网格 + 赭线）","相位能力回流：64 圈螺旋藤编等线叠加层")]):
    crop=img.crop((40,96,740,856)).resize((450,488))
    ox=30+i*740
    d.rectangle([ox,100,ox+460,610],fill=(251,249,242),outline=(217,210,192))
    im.paste(crop,(ox+5,110))
    d.text((ox+230,88),title,font=f(19),fill=(45,44,42),anchor="mm")
    d.text((ox+230,626),sub,font=f(15),fill=(90,88,82),anchor="mm")
# 判据矩阵
y=660;d.line([(30,y),(1470,y)],fill=(220,216,208),width=2)
d.text((30,y+12),"尺子体检：哪些读数分得清「等分 / 相位 / 定向」？",font=f(22),fill=(25,25,25))
rows=[("V / F / E / χ / 边界边",[str(G["V"]),str(G["F"]),str(G["E"]),str(G["chi"]),str(G["BND"])],"不判相位（旧尺子）"),
      ("分件可定向",[("%d"%sum(1 for q in AU if q["orient"]))+"/7"],"全部是 → 可定向装配"),
      ("边界回路",[str(sum(q["loops"] for q in AU))],"0 → 全封闭"),
      ("相位单值 cosτ",["+1 ×7"],"与莫比乌斯 −1 形成对照"),
      ("缝定向",["+1 ×7"],"闭合残差须带符号才有判别力"),
      ("弦长 CV（器身）",["0.535"],"视觉相的量，登记不判形制"),
      ("参数等分 CV",["%.1e"%AU[0]["param_cv"]],"线层判据（6 位小数舍入容差）"),
      ("藤编相位 CV",["%.1e"%OV["vine"]["phase_cv"]],"64 圈连续螺旋，走完回原")]
d.rectangle([30,y+50,1470,y+50+len(rows)*38],fill=(251,249,242),outline=(217,210,192))
for i,(n,v,note) in enumerate(rows):
    yy=y+58+i*38;col=(168,72,47) if i>=1 else (90,88,82)
    d.text((46,yy),n,font=f(16),fill=col)
    d.text((420,yy)," ".join(v),font=f(16),fill=col)
    d.text((760,yy),note,font=f(16),fill=col)
yy=y+50+len(rows)*38+16
d.text((30,yy),"裁决：升级不靠加曲面/加顶点，靠把 v3.7 测出的四件套判据接回分件账；叠加层全部是线，不进网格。",font=f(17),fill=(168,72,47))
d.text((30,yy+28),"三次尺子体检留痕：弦长 CV 属视觉相、椭圆/壶嘴截面平面口径、6 位小数舍入容差。",font=f(16),fill=(90,88,82))
OUT=os.path.join(A,"线源铸铁壶_升级对照板.png");im.save(OUT,"PNG",optimize=True)
print("V38_BOARD",OUT,os.path.getsize(OUT),"bytes")
