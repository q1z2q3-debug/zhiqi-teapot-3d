# -*- coding: utf-8 -*-
"""项目根路径解析：让构建脚本 clone 后即可运行，不依赖本机绝对路径。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
REF = ROOT / "reference"
REF_IMG = REF / "参考图"
SHOTS = DOCS / "screenshots"
ARCHIVE = ROOT / "archive"

# 中文字体：优先系统文泉驿，缺失时回退（不影响 HTML 产物，只影响 PNG 出图）
FONT_CANDIDATES = [
    Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]

def font_path():
    for p in FONT_CANDIDATES:
        if p.exists():
            return str(p)
    raise RuntimeError("未找到中文字体，请安装 fonts-wqy-microhei 或 noto-cjk")

def ensure_dirs():
    for d in (ASSETS, SHOTS):
        d.mkdir(parents=True, exist_ok=True)
