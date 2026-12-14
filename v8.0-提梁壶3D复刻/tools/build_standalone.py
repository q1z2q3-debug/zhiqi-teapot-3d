# -*- coding: utf-8 -*-
"""把 index.html + vendor + assets/_inline.js 打包成一个可 file:// 双击打开的单文件。
对照 AETHER ISLE 仓库 tools/build-standalone.mjs 的职责。"""
from pathlib import Path
import re, sys

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / "index.html").read_text(encoding="utf-8")
parts = {
    "vendor/three.min.js": (ROOT / "vendor/three.min.js").read_text(encoding="utf-8"),
    "assets/_inline.js": (ROOT / "assets/_inline.js").read_text(encoding="utf-8"),
    "assets/detail_data.js": (ROOT / "assets/detail_data.js").read_text(encoding="utf-8"),
}
for rel, src in parts.items():
    tag = f'<script src="{rel}"></script>'
    if tag in html:
        assert "</script" not in src.lower(), f"{rel} 含闭合标签，不能直接内联"
        html = html.replace(tag, "<script>\n" + src + "\n</script>")

# 静态自检：不允许残留外部引用（data: 除外）
refs = [u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', html) if not u.startswith("#")]
if refs:
    print("外部引用残留:", refs, file=sys.stderr); sys.exit(1)

out = ROOT / "提梁壶3D复刻.html"
out.write_text(html, encoding="utf-8")
print(f"OK {out}  {out.stat().st_size/1024/1024:.2f} MB  外部引用 0")
