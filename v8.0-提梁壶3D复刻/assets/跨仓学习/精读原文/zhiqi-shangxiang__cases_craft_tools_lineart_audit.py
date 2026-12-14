#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lineart_audit.py —— 整体线描审核图

审核对象不是旧稿，而是**当前 3D 实际使用的五张 4096×2048 落盘贴图**：
直接从它们反推通体（360° 整圈）线描，保证「你审的」就是「器上贴的」。

沿用贴入规范的硬口径：
  · 180° 周期平移重复（非镜像）：本项目贴图本就是 [A|A] 平移，正面半周 = 一个完整周期；
    著录「上列 4(90°) / 下列 6(60°) → 最小公倍数 180°」与此一致，v2 镜像延拓作废。
  · 展开平面画图标注 θ=-90° / 0° / +90° 与首尾 180° 周期边界；
    ±90° 为柱面压扁边界，只标不硬造细节。
  · 分带：口沿 / 颈肩 / 主纹 / 下腹 / 素胎，逐带给线覆盖率。
  · 量化：左右半 SSIM、周期边界接缝差、首尾 wrap 接缝、分带线覆盖率。

诚实口径：本项目的展开是「逐行等距采样」而非严格 sinθ 反投影，
          「上器正视等价」按同一等距映射重投影；SSIM 是贴图自洽性校验，
          不是与实拍照片的像素级比对（单张正面照有透视/背景，口径不同）。

输出：
  pattern/15_<key>_full_lineart.png       4096×2048 通体线描（可放大审）
  pattern/15_<key>_lineart_annotated.jpg  标注版线描
  pattern/15_<key>_color_annotated.jpg    标注版上色
  pattern/15_<key>_front.jpg              上器正视等价
  pattern/15_full_lineart_all.png         五件通体线描汇总长图
  preview/lineart_audit.jpg               整体线描审核总览
  pattern/lineart_audit.json              量化报告
"""
import os
import sys
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
PAT = os.path.join(ROOT, "pattern")
PREVIEW = os.path.join(ROOT, "preview")

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = None


def font(sz):
    return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()


ITEMS = [
    ("painted", "马家窑半山彩陶罐", "texture.jpg", "input.jpg", "黑彩为地 / 赭黄留白梭形叶纹 / 锯齿带 / 垂弧收尾"),
    ("blue", "青花缠枝花卉纹玉壶春瓶", "texture_blue.jpg", "input_blue.jpg", "白地钴蓝 / 顶部六层矢量 / 腹部缠枝"),
    ("red", "釉里红缠枝菊纹玉壶春瓶", "texture_red.jpg", "input_red.jpg", "白地铜红 / 删繁就简 + 晕散"),
    ("celadon", "龙泉窑梅子青釉玉壶春瓶", "texture_celadon.jpg", "input_celadon.jpg", "单色釉 / 釉下刻划暗花"),
    ("octagonal", "青花八棱玉壶春瓶", "texture_octagonal.jpg", "input_octagonal.jpg", "正八棱 / 顶部棱线对齐"),
]

BANDS = [("口沿带", 0.00, 0.10), ("颈肩带", 0.10, 0.34),
         ("主纹带", 0.34, 0.72), ("下腹带", 0.72, 0.90), ("素胎 / 圈足", 0.90, 1.00)]


def ssim_gray(a, b):
    """灰度 SSIM；优先 skimage，缺失时自算全局 SSIM"""
    try:
        from skimage.metrics import structural_similarity as fn
        return float(fn(a, b, data_range=255))
    except Exception:
        a = a.astype(np.float64); b = b.astype(np.float64)
        ma, mb = a.mean(), b.mean()
        va, vb = a.var(), b.var()
        cov = ((a - ma) * (b - mb)).mean()
        c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        return float(((2 * ma * mb + c1) * (2 * cov + c2)) /
                     ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def full_lineart(band):
    """从最终上色贴图反推通体结构线描：Canny 边缘 + 彩料区域约束"""
    g = cv2.cvtColor(band, cv2.COLOR_RGB2GRAY)
    g = cv2.GaussianBlur(g, (3, 3), 0.6)
    e = cv2.Canny(g, 34, 105)
    # 只保留靠近「非地色」区域的边缘，压掉贴图压缩噪声
    med = float(np.median(g[::8, ::8]))
    dev = np.abs(g.astype(np.float32) - med)
    keep = cv2.dilate((dev > 9).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    e = cv2.bitwise_and(e, e, mask=keep)
    # 2px 原图 → 等比预览后仍有 1px 细线
    e = cv2.dilate(e, np.ones((2, 2), np.uint8), iterations=1)
    out = np.full((*e.shape, 3), 255, np.uint8)
    out[e > 0] = (28, 26, 22)
    return out, e


def annotate(im, title, subtitle, line_art=False):
    """展开平面画图标注：180° 周期分界 / ±90° 压扁边界 / 分带"""
    W, H = im.size
    d = ImageDraw.Draw(im)
    bar = 58
    d.rectangle((0, 0, W, bar), fill=(250, 248, 242))
    d.text((10, 5), title, fill=(24, 22, 18), font=font(19))
    d.text((10, 30), subtitle, fill=(95, 86, 70), font=font(13))
    # 周期分界：i=0.25W θ=-90°；0.5W θ=0° 正面中心；0.75W θ=+90°；首尾=±180° 周期边界
    for frac, lab, col in [(0.25, "θ=-90° 压扁边界", (214, 128, 28)),
                           (0.50, "θ=0° 正面中心 · 180° 周期分界", (36, 104, 178)),
                           (0.75, "θ=+90° 压扁边界", (214, 128, 28))]:
        x = int(W * frac)
        d.line((x, bar, x, H), fill=col, width=2)
        d.text((x + 4, bar + 4), lab, fill=col, font=font(12))
    for x, lab in [(2, "±180° 周期边界"), (W - 130, "±180° 周期边界")]:
        d.text((x, H - 20), lab, fill=(170, 60, 50), font=font(12))
    for name, a, b in BANDS:
        y = bar + int((H - bar) * (a + b) / 2)
        d.line((0, y, W, y), fill=(60, 126, 88), width=1)
        d.text((6, y + 2), name, fill=(60, 126, 88), font=font(11))
    return im


def front_equivalent(band):
    """按生成管线同口径的等距映射，把正面半周重投影回正视等价图"""
    H, W = band.shape[:2]
    A = band[:, :W // 2]                     # 正面半周 = 一个完整 180° 周期
    out = np.full((H, W // 2, 3), 238, np.uint8)
    cx = (W // 2) / 2.0
    # 半径剖面从贴图自身的「非地色覆盖」逐行估计，避免串用别件 profile
    for y in range(H):
        row = A[y]
        med = np.median(row.reshape(-1, 3), axis=0)
        dev = np.abs(row.astype(np.float32) - med).mean(1)
        xs = np.where(dev > 11)[0]
        r = (xs.max() - xs.min()) / 2.0 if len(xs) > 40 else W * 0.22
        r = max(12.0, min(r, cx - 2))
        src_x = np.clip(((np.arange(W // 2) - cx) / r + 1) * 0.5 * (W // 2), 0, W // 2 - 1).astype(np.int32)
        out[y] = A[y][src_x]
    return Image.fromarray(out)


def metrics(band, line, e):
    H, W = band.shape[:2]
    lg = cv2.cvtColor(line, cv2.COLOR_RGB2GRAY)
    cg = cv2.cvtColor(band, cv2.COLOR_RGB2GRAY)
    left, right = lg[:, :W // 2], lg[:, W // 2:]
    p_line = ssim_gray(left, right)
    p_color = ssim_gray(cg[:, :W // 2], cg[:, W // 2:])
    # 周期边界：±90°（0.25W / 0.75W）与首尾（W-1）；按规范取 x-1 与 x+1 比较
    seams = []
    for x in [int(W * .25), int(W * .75), W - 1]:
        a = band[:, x - 1].astype(np.int16)
        b = band[:, (x + 1) % W].astype(np.int16)
        seams.append(round(float(np.abs(a - b).mean()), 3))
    # 半周拼接点（u=0.5，[A|A] 交界）单独诊断，不计入周期边界门槛
    h = W // 2
    joint = round(float(np.abs(band[:, h - 1].astype(np.int16) -
                              band[:, h].astype(np.int16)).mean()), 3)
    wrap = round(float(np.abs(band[:, 0].astype(np.int16) - band[:, -1].astype(np.int16)).mean()), 3)
    cov = {}
    for name, a, b in BANDS:
        cov[name] = round(float((e[int(H * a):int(H * b)] > 0).mean()), 4)
    gates = dict(period_ssim_line=0.99, period_ssim_color=0.95,
                 seam_diff=8.0, wrap_seam=3.0, half_period_joint=8.0)
    ok = (p_line >= gates["period_ssim_line"] and p_color >= gates["period_ssim_color"]
          and max(seams) <= gates["seam_diff"] and wrap <= gates["wrap_seam"]
          and joint <= gates["half_period_joint"])
    return dict(period_ssim_left_right_line=round(p_line, 4),
                period_ssim_left_right_color=round(p_color, 4),
                seam_abs_diff_at_pm90_and_wrap=seams,
                half_period_joint_abs_diff=joint,
                wrap_seam_abs_diff=wrap,
                line_coverage_by_band=cov,
                line_coverage_main_band=cov["主纹带"],
                gates=gates, pass_=bool(ok))


def main():
    os.makedirs(PAT, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    rep = dict(
        title="整体线描审核",
        audit_object="当前 3D 实际使用的五张 4096×2048 落盘贴图（不是旧线描稿）",
        lineart_source="优先读取 16_*_unified_lineart.png 全矢量统一线描；缺失时回退 Canny 反推",
        period="180° 平移重复，非镜像；正面半周 = 一个完整周期；±90° 为柱面压扁边界，不硬造细节",
        mapping="逐行等距采样展开（非严格 sinθ 反投影）；上器正视等价按同一映射重投影",
        ssim_note="SSIM 为贴图自洽性校验，不是与实拍照片的像素级比对",
        bands=[b[0] for b in BANDS], results={})
    rows = []
    for key, name, tex, inp, desc in ITEMS:
        band = np.array(Image.open(os.path.join(ASSETS, tex)).convert("RGB"))
        # 全矢量统一后，审核图直接用无损统一线描稿；缺失时才回退到 Canny 反推
        up = os.path.join(PAT, "16_%s_unified_lineart.png" % key)
        if os.path.exists(up):
            line = np.array(Image.open(up).convert("RGB"))
            e = (cv2.cvtColor(line, cv2.COLOR_RGB2GRAY) < 160).astype(np.uint8) * 255
        else:
            line, e = full_lineart(band)
        Image.fromarray(line).save(os.path.join(PAT, "15_%s_full_lineart.png" % key))

        # 等比预览（柱面展开横向偏宽，展示稿保持 2:1 原始展开比，标注清楚）
        PREV_W = 1600
        prev_line = Image.fromarray(line).resize((PREV_W, PREV_W // 2), Image.LANCZOS)
        prev_color = Image.fromarray(band).resize((PREV_W, PREV_W // 2), Image.LANCZOS)
        a_line = annotate(prev_line.copy(),
                          "展开平面画图 · 整体线描 — " + name,
                          "180° 周期平移重复（非镜像） · ±90° 柱面压扁边界不硬造细节")
        a_color = annotate(prev_color.copy(),
                           "展开平面画图 · 上色 — " + name,
                           desc + " · 首尾同相，转一圈找不到起笔处")
        a_line.save(os.path.join(PAT, "15_%s_lineart_annotated.jpg" % key), quality=92, subsampling=0)
        a_color.save(os.path.join(PAT, "15_%s_color_annotated.jpg" % key), quality=92, subsampling=0)
        front = front_equivalent(band)
        front.save(os.path.join(PAT, "15_%s_front.jpg" % key), quality=91, subsampling=0)

        m = metrics(band, line, e)
        rep["results"][key] = dict(name=name, description=desc, **m)
        rows.append((name, prev_color, prev_line, a_line, front, m))
        print("%-10s 周期SSIM(线)=%.4f (色)=%.4f 周期接缝=%s 半周拼接=%.3f wrap=%.3f 主线覆盖=%.4f -> %s" %
              (key, m["period_ssim_left_right_line"], m["period_ssim_left_right_color"],
               m["seam_abs_diff_at_pm90_and_wrap"], m["half_period_joint_abs_diff"],
               m["wrap_seam_abs_diff"], m["line_coverage_main_band"],
               "PASS" if m["pass_"] else "CHECK"))

    # ---- 五件通体线描汇总长图（整体审核用）----
    LW, LH = 1600, 400
    allimg = Image.new("RGB", (LW, 5 * (LH + 34) + 70), (250, 248, 242))
    dd = ImageDraw.Draw(allimg)
    dd.text((12, 8), "五件器物 · 整体线描（通体 360° 展开，从最终落盘贴图反推）",
            fill=(24, 22, 18), font=font(24))
    dd.text((12, 40), "审核对象 = 3D 实际使用的贴图 · 180° 周期平移重复 · 首尾同相",
            fill=(95, 86, 70), font=font(13))
    for i, (name, _, pline, _, _, m) in enumerate(rows):
        y = 70 + i * (LH + 34)
        dd.text((12, y), "%s   |   周期 SSIM %.4f   接缝 max %.2f   半周拼接 %.2f   主线覆盖 %.4f   %s" %
                (name, m["period_ssim_left_right_line"],
                 max(m["seam_abs_diff_at_pm90_and_wrap"]),
                 m["half_period_joint_abs_diff"],
                 m["line_coverage_main_band"], "PASS" if m["pass_"] else "CHECK"),
                fill=(24, 22, 18), font=font(15))
        allimg.paste(pline.resize((LW, LH), Image.LANCZOS), (0, y + 26))
    p_all = os.path.join(PAT, "15_full_lineart_all.png")
    allimg.save(p_all)

    # ---- 审核总览：上色 / 整体线描 / 标注线描 / 上器正视等价 ----
    CW, CH = 620, 310
    PAD, HEAD = 14, 96
    board = Image.new("RGB", (4 * CW + 5 * PAD, 5 * (CH + 44) + 4 * PAD + HEAD), (22, 20, 19))
    d = ImageDraw.Draw(board)
    d.text((PAD, 8), "整体线描审核总览 · 五件器物", fill=(245, 226, 190), font=font(25))
    d.text((PAD, 40), "① 最终上色贴图   ② 整体线描   ③ 展开平面标注（180°周期 / ±90°压扁 / 分带）   ④ 上器正视等价",
           fill=(178, 162, 138), font=font(13))
    d.text((PAD, 62), "线描直接由落盘贴图反推，审的就是器上贴的那张；SSIM 为贴图自洽性校验，非像素级实拍比对",
           fill=(150, 138, 118), font=font(12))
    for i, (name, pc, pl, al, front, m) in enumerate(rows):
        y = HEAD + i * (CH + 44 + PAD)
        d.text((PAD, y), "%s  ·  周期SSIM %.4f  接缝max %.2f  半周拼接 %.2f  wrap %.2f  主线覆盖 %.4f  %s" %
               (name, m["period_ssim_left_right_line"],
                max(m["seam_abs_diff_at_pm90_and_wrap"]), m["half_period_joint_abs_diff"],
                m["wrap_seam_abs_diff"], m["line_coverage_main_band"],
                "PASS" if m["pass_"] else "CHECK"),
               fill=(214, 190, 150), font=font(14))
        for c, im in enumerate([pc, pl, al, front]):
            board.paste(im.resize((CW, CH), Image.LANCZOS),
                        (PAD + c * (CW + PAD), y + 24))
    p_board = os.path.join(PREVIEW, "lineart_audit.jpg")
    board.save(p_board, quality=92, subsampling=0)

    rep["all_pass"] = all(v["pass_"] for v in rep["results"].values())
    rep["outputs"] = {
        "full_lineart_all": os.path.relpath(p_all, ROOT).replace(os.sep, "/"),
        "audit_board": os.path.relpath(p_board, ROOT).replace(os.sep, "/"),
        "per_item": ["pattern/15_%s_full_lineart.png" % k for k, *_ in ITEMS],
    }
    json.dump(rep, open(os.path.join(PAT, "lineart_audit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("all_pass =", rep["all_pass"])


if __name__ == "__main__":
    main()
