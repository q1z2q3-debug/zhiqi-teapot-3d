# -*- coding: utf-8 -*-
"""生成 SYNC_MANIFEST.md / assets/sync_manifest.json：全量文件 SHA-256 清单。

用途：第三方从清单核对「全部同步」是否完整；任何文件变更会改变对应哈希。
不参与建模、不参与页面，只在发布前跑一次。
"""
import os, sys, json, hashlib, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_MD = os.path.join(ROOT, "SYNC_MANIFEST.md")
OUT_JSON = str(ASSETS / "sync_manifest.json")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def classify(rel):
    if rel.startswith("scripts/"): return "代码 / 能力单元"
    if rel.startswith("docs/screenshots/") or rel.startswith("docs/figures/"): return "验收截图"
    if rel.startswith("docs/"): return "方法文档"
    if rel.startswith("assets/"): return "产物 / 只读数据"
    if rel.startswith("reference/"): return "来源留痕"
    if rel.startswith("archive/"): return "存疑另库"
    return "根配置 / 清单"


def main():
    rows = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")]
        for fn in sorted(files):
            p = os.path.join(base, fn)
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if rel in ("SYNC_MANIFEST.md", "assets/sync_manifest.json", "assets/gate_v20.json"): continue
            rows.append(dict(path=rel, bytes=os.path.getsize(p), sha256=sha(p),
                             kind=classify(rel)))
    rows.sort(key=lambda r: r["path"])
    total = sum(r["bytes"] for r in rows)
    by_kind = {}
    for r in rows:
        k = r["kind"]; by_kind[k] = by_kind.get(k, [0, 0]); by_kind[k][0] += 1; by_kind[k][1] += r["bytes"]
    man = dict(
        project="zhiqi-teapot-3d", version="v2.4",
        note="全量同步清单；文件级 SHA-256，任何改动都会改变对应哈希。"
             "自指文件（清单 / sync_manifest.json / gate_v20.json）除外，避免发布前闸门循环",
        generated_by="scripts/make_manifest.py",
        file_count=len(rows), total_bytes=total,
        by_kind={k: dict(count=v[0], bytes=v[1]) for k, v in by_kind.items()},
        scope=dict(
            included=["本项目自建脚本与能力单元（含 6 引擎 + 1 仲裁、帧回读、内核契约、发布闸门、自创手提把、全器拓扑比对、新六视图手把实测）", "方法内核 / 元认知 / 自检体系文档",
                      "用户侧需求指令谱与版本演化", "专家指导研究成果", "上游方法摘要与来源标注",
                      "全部产物、验收截图、存疑另库留痕", "根配置与依赖清单"],
            excluded="平台系统提示词、内置技能与工具清单、调用参数与委托原文、内部规则与架构不在同步范围",
        ),
        files=rows,
    )
    json.dump(man, open(OUT_JSON, "w"), ensure_ascii=False, separators=(",", ":"))

    L = ["# 全量同步清单（v2.4）", "",
         "> 由 `scripts/make_manifest.py` 生成；文件级 SHA-256 供第三方核对完整性。",
         f"> 共 **{len(rows)}** 个文件、**{total/1024/1024:.2f} MB**。", "",
         "## 分类汇总", "", "| 类别 | 文件数 | 字节 |", "| --- | --- | --- |"]
    for k, v in sorted(by_kind.items()):
        L.append(f"| {k} | {v[0]} | {v[1]} |")
    L += ["", "## 同步范围", "",
          "**纳入**：" + "；".join(man["scope"]["included"]) + "。", "",
          "**不纳入**：" + man["scope"]["excluded"] + "。", "",
          "## 文件清单", "", "| 路径 | 字节 | SHA-256 | 类别 |", "| --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| `{r['path']}` | {r['bytes']} | `{r['sha256'][:16]}…` | {r['kind']} |")
    L += ["", "## 复现", "",
          "```bash", "python scripts/make_manifest.py   # 29. 重算全量清单", "git status --short               # 应为空（清单自洽）", "```", "",
          "完整哈希见 `assets/sync_manifest.json`。", ""]
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L))
    print("MANIFEST", OUT_MD, os.path.getsize(OUT_MD), "bytes ·", len(rows), "files ·",
          f"{total/1024/1024:.2f} MB")
    for k, v in sorted(by_kind.items()): print(" ", k, v[0], "files")
    return man


if __name__ == "__main__":
    main()
