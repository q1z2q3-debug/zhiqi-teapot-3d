# -*- coding: utf-8 -*-
"""细节深度优化：产出 4 张局部特写 + 1 张模数标注图，并生成可内联的 detail_data.js。

细节清单来自用户上传 TEA-02 自检面板里 5 项「待校」：
  缠绳节距 / 耳环穿孔 / 盖子口深度 / 流根喇叭 / 铭牌位置
本脚本只负责「看得见」的对照证据，数值验收在 tools/复刻自检.py 的 T10–T14。
"""
import base64, io, json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS, A = ROOT / "shots", ROOT / "assets"
SINGLE = ROOT / "提梁壶3D复刻.html"
TEA_DETAIL = Path("/data/workspace/_diag/TEA02_detail.png")
VW, VH = 720, 1280

# 机位：特写靠拉近 radius + 调整 target（用 setAngle 后手动改 target 不行，
# 这里用页面暴露的 setAngle 加较小 radius，配 setView 保证自由视角）
# (标题, 焦点 x,y,z, 环向 theta, 俯仰 phi, 距离)
SPEC = [
    ("提梁缠绳与环耳", 0.0, 4.05, 0.0, 0.06, 1.36, 4.6, 0),
    ("盖子口与同心圆", 0.0, 3.18, 0.0, 0.35, 0.72, 3.9, 300),
    ("流根喇叭与方嘴", 2.18, 2.22, 0.0, 0.02, 1.5708, 5.6, 240),
    ("铭牌与方中寓圆", -1.05, 1.26, 1.90, 0.06, 1.48, 4.2, 400),
]
out = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/local/bin/chromium", headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-webgl",
              "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": VW, "height": VH})
    pg.goto(SINGLE.as_uri(), wait_until="load", timeout=90000)
    pg.wait_for_function("window.AETHER && window.AETHER.ready===true", timeout=60000)
    pg.evaluate("""()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);
      A.setView('free');A.setWire(0);A.setStep('素坯');A.setSeal(true);A.toggleClean();}""")
    for tag, tx, ty, tz, th, ph, rr, cy in SPEC:
        pg.evaluate(f"window.AETHER.setFocus({tx},{ty},{tz},{th},{ph},{rr})")
        im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
        # 按部件在画面中的位置裁方形特写（避开 HUD 与底栏）
        cw = 620
        crop = im.crop(((VW-cw)//2, cy, (VW+cw)//2, cy+cw))
        p = SHOTS / f"detail_{tag}.png"
        crop.save(p)
        jpg = io.BytesIO(); crop.save(jpg, "JPEG", quality=86)
        out[tag] = "data:image/jpeg;base64," + base64.b64encode(jpg.getvalue()).decode()
        print("→", p.name, f"{len(jpg.getvalue())/1024:.0f} KB")
    b.close()

# 模数标注图（TEA-02 携带的 H=12U=120mm / 口=10U=100mm / 底径 / 流长 标注版）
if TEA_DETAIL.exists():
    im = Image.open(TEA_DETAIL).convert("RGB")
    im.thumbnail((1100, 1100), Image.LANCZOS)
    jpg = io.BytesIO(); im.save(jpg, "JPEG", quality=84)
    out["模数标注三视图"] = "data:image/jpeg;base64," + base64.b64encode(jpg.getvalue()).decode()
    im.save(SHOTS / "detail_模数标注三视图.png")
    print("→ detail_模数标注三视图.png", f"{len(jpg.getvalue())/1024:.0f} KB")

js = "window.__DETAILS__=" + json.dumps(out, ensure_ascii=False) + ";\n"
(A / "detail_data.js").write_text(js, encoding="utf-8")
print("→ assets/detail_data.js %.2f MB" % ((A/'detail_data.js').stat().st_size/1024/1024))
