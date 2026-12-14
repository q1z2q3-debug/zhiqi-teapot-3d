> **进阶阶梯 P0（本分支）**：先铸铁壶、再公鸡的三级跳。`cases/ladder/` 独立目录：图75 标注一致性判别 **FAIL**（冲突 0.52816、闭环残差 1.11935、端点超公共底线 83px），14 项读数、6 条跨格锚点，判据 19/19 · 闸门 6/6。判别 FAIL 即不得用这组标注作标定真值；公鸡 P0 前置收紧为两条。详见 [`cases/ladder/docs/进阶阶梯-P0铸铁壶.md`](cases/ladder/docs/进阶阶梯-P0铸铁壶.md)。主链 v2.0–v2.4 与 master 原样不动。

# 般若自在烧壶 · 拓扑线框三视图与三维

> 制器尚象｜把一张线描三视图，按逐行实测反推成一份封闭网格，再用同一网格正交派生三视与单文件 3D。

**GitHub: q1z2q3-debug/zhiqi-teapot-3d · 6 引擎 + 1 仲裁 · 球面认知投影 · 跨仓帧回读 / 十道闸 · 全量方法资产入仓 · 单文件 · 零外链 · 断网可开 · 自检 48/48（构建）· 52/52（页面运行时）· 骨架审核 PASS 9/9 · 999 冻结协议 PARTIAL 6/9（99.9% 未达）· 9999 协议 PARTIAL 33/44（75.0%）· 球面 PARTIAL 6/7 · 帧回读 PASS 10/10 · 闸门 PASS 10/10 · 形制判据 16/29 PASS · 纹饰 v2.1 占手把 1/2 对称居中 · ⑨ 手提把三款（自创款可隐藏）· ⑩ 全器拓扑与版本比对 · v2.4 手把复刻 · 不得标复刻完成**

---

## 这是什么

按 `q1z2q3-debug/zhiqi-shangxiang`（[站点](https://q1z2q3-debug.github.io/zhiqi-shangxiang)｜MIT）「菩提壶不走展开贴图，走三视对齐与数字转译」那一路，做的一件**独立复刻案例**：般若自在烧壶的三视拓扑线框 + 实时三维 + 六相材质 + 壶嘴交界专页。

两仓并排，**不覆盖、不合并**上游仓库；本仓只是把该链路在一件器上跑通并留痕。

## 成果速览

| 项 | 值 |
| --- | --- |
| 分件 | 8（①提梁本体 ②莲瓣装饰 ③束环×2 ④壶身 ⑤壶嘴 ⑥盖 ⑦盖钮 ⑧提耳×2） |
| 网格 | 7838 v / 7920 f / 15684 e，边界边 0，四边面 96.061%，零面积面 0 |
| 形制 | 宽高比 1.296（原稿 1.297）· 削角八方 8 主棱 · 正圆盖口直径 0.724 |
| 壶嘴 | 严格圆锥台：轴 28° / 半锥角 25° / r 0.250→0.045，正截小圆口 |
| 页面 | 1.99 MB 单文件 HTML，内嵌几何 / 底图 / 审计数据 / 40 笔描线 / 冻结协议 / 验收摘要 |
| 模式 | ①三维实体 ②拓扑线框 ③正交三视 ④反投影校验 ⑤壶嘴交界 ⑥复刻审计 ⑦莲花提梁 ⑧融合互证 |
| 材质 | G 键六相，单变量原则（只换材质与装饰，视角光线写死） |

## 快速开始

**只看出图**：双击 `assets/般若自在烧壶_拓扑线框三视图与3D.html`，无需服务器、无需联网。

**想看图**：`assets/般若自在烧壶_形制差别对照板.png` 是四图左右并排的总览；`assets/般若自在烧壶_壶嘴交界详图.png` 是圆锥台纵剖与轴测线框。

**键位**：`O` 自检 ｜ `S` 导出 OBJ ｜ `P` 原稿反投影层 ｜ `R` 复位 ｜ `G` 切六相 ｜ `F` 壶嘴交界 ｜ `6`/`A` 复刻审计 ｜ `7`/`H` 莲花提梁 ｜ `8`/`U` 融合互证 ｜ 拖拽旋转、双指 / 滚轮缩放。

**⑥ 复刻审计**是 v1.1 新增层；**⑦ 莲花提梁**是 v1.2 手把升级专页、v1.3 加入逐笔复刻与装壶适配、v1.4 达 99 门槛并迭代、v1.5 落地 999 冻结协议与独立验收、v1.6 完成骨架审核与极点塌缩修复、v1.8 落地 6 引擎融合互证：把「构建自洽」与「形制正确」分账，逐条显示三格标定、剪影越界、accuracy95、rim 偏差、参数证据卡 M/I/A、规格层、端口双方案、曲率热点、双路复算与硬边界 H1–H9。FAIL 项如实外显，不包装为已解决。

## 目录

```
├── assets/                    交付产物（成品页、三视图、对照板、详图、geom.json）
├── docs/
│   ├── 00-专家指导方案.md       升级依据（P0–P3 + H1–H9）
│   ├── 01-设计优势与不足.md     ← 先看这个
│   ├── 02-方法链与判据.md
│   ├── 03-形制校准记录.md       10 条已修 / 4 条仍存 / 被回退的尝试
│   ├── 04-壶嘴圆锥台复刻.md
│   ├── 05-接口契约.md          SectionFamily / SurfaceBuilder / Intersector
│   ├── 06-规格卡.md            纯文本，可离线读完（不编造名义尺寸）
│   ├── 07-升级落地状态.md      P0–P3 逐项 DONE / PARTIAL / TODO / BLOCKED
│   ├── figures/               优先级路线图 / 规格层框架图
│   ├── 08-莲花提梁复刻.md     v1.2 手把升级专档
│   ├── 09-逐笔复刻与装壶适配.md  v1.3 逐笔读数 / 适配变换
│   ├── 10-莲花复刻99门槛与迭代.md v1.4 复刻度口径 / 145 轮迭代
│   ├── 11-999冻结协议落地.md      v1.5 P0–P2 实施 / 99.9% 未达裁决
│   ├── 12-骨架审核与推进.md       v1.6 独立审核 / 极点塌缩 / 漂移清零
│   ├── 13-方法内核与认知诚实.md   v1.7 八条内核 / 五账 / H1–H9 / 阶段门
│   ├── 14-能力单元与复现工作流.md v1.7 17 个能力单元 / 16 步复现链
│   ├── 15-需求指令谱与版本演化.md v1.7 18 轮需求留痕 / 口径变更
│   ├── 16-元认知与自检体系.md     v1.7 六机制 / 五锁 / 不知道字段化
│   ├── 17-融合互证引擎与9999协议.md v1.8 6+1 引擎 / 44 判据 / 冲突裁决
│   ├── 18-360认知投影与饱满立体.md v1.8 36 帧 / 饱满度族 / 精确自交归因
│   ├── 19-球面认知投影升维与扰动裁决.md v1.9 108 帧 / 扰动候选 / 反例证伪
│   ├── 20-跨仓优势互补与帧回读突破.md v2.0 互补矩阵 / 尺子体检 / 十道闸
│   ├── 21-莲花纹饰缩比与对称居中.md v2.1 1/2 跨度 / 镜像对称 / 被否稿留痕
│   ├── 22-自创第三款手提把与三款并置.md v2.2 尚象棱提梁 / 隐藏与叠加
│   ├── 23-全器拓扑结构与版本比对.md v2.3
│   ├── 24-新六视图手把复刻与形态升级.md v2.4 三层拓扑 / 图论不变量 / A-B 比对
│   └── screenshots/           七态验收截图
├── scripts/                   完整构建与验收链
│   ├── _paths.py              项目根解析（clone 后即可跑）
│   ├── measure_diff.py        四图逐行像素实测（原稿）
│   ├── measure_handle.py      图41 手把逐笔实测 → handle_measure.json
│   ├── extract_strokes.py     图41 墨线矢量化 → handle_strokes.json（40 笔）
│   ├── build_geom.py          控制点 → 封闭网格 → 几何自检 → 三视图 PNG（--geom-only 加速迭代）
│   ├── calibrate.py           原稿轮廓数字化 + 三格 (s,tx,ty) 显式标定
│   ├── audit.py               剪影 / Hausdorff / rim / 双路复算 / 曲率热点 / 端口双方案
│   ├── score_handle.py        逐笔复刻度 / 几何网格贴合度 / 适配达标
│   ├── freeze_spec.py         冻结 evaluation-spec-v1（SHA-256 / τ / ROI / 公式 / 锁）
│   ├── classify_strokes.py    40 笔 S/V/G/C 分类台账 + 盲测集密封
│   ├── verify_eval.py         独立验收器（τ 曲线 / H95 / 逐笔事件 / 对照 / 位级一致）
│   ├── decompose_geom.py      几何误差 6 分量分解 + 跨指标复核
│   ├── audit_skeleton.py      骨架独立反向审核（拓扑 / 面质量 / 特征边 / 漂移）
│   ├── make_manifest.py       全量文件 SHA-256 清单
│   ├── freeze_spec_v2.py      冻结 evaluation-spec-v2（9999 协议）
│   ├── fusion_engine.py       6 引擎 + 1 仲裁总线（E1–E7，44 判据）
│   ├── make_fusion_image.py   360 环带 + 饱满度仪表 PNG
│   ├── upgrade_sphere.py      球面 108 帧 + 扰动候选响应对照
│   ├── frame_readback.js      渲染帧像素回读 + 判据体检（借上游元认知口径）
│   ├── build_registry.py      构建链登记册（借 cases/registry.json）
│   ├── core_checks.py         内核契约：顶点重算，不读上一版结论
│   ├── gate_local.py          发布前十道闸（借 scripts/gate.py）
│   ├── ornament_v21.py        莲花纹饰缩比 / 对称居中观测（对比上一版）
│   ├── design_handle.py       自创第三款「尚象棱提梁」独立候选网格
│   ├── topology_graph.py      全器拓扑结构抽取 + A/B 版本比对
│   ├── make_topology_image.py 全器拓扑结构图（含用户给的图片）
│   ├── optimize_handle.py     坐标下降迭代（几何贴合度）+ scan_handle.py / scan2 结构扫描
│   ├── build_html.py          几何 + 底图 + 审计数据 + 逐笔描线 → 单文件 3D HTML
│   ├── make_compare.py        对照板 / 壶嘴详图 / 十态预览
│   └── verify.js / verify2.js 无头浏览器验收
├── reference/                 来源留痕：参考图 / 上游片段 / 专家指导研究 / 上游方法摘要
├── archive/                   早期 AI 重绘工程图（已撤出正式文档，留痕不销毁）
├── SYNC_MANIFEST.md           全量文件 SHA-256 清单（v1.7）
└── CHANGELOG.md               版本演进
```

## 复现

```bash
git clone <your-repo-url> && cd zhiqi-teapot-3d
pip install -r requirements.txt
npm install                       # puppeteer，仅验收脚本需要

python scripts/measure_diff.py    # 1. 原稿四图逐行实测
python scripts/measure_handle.py  # 2. 手把逐笔实测 → handle_measure.json
python scripts/measure_handle_v24.py # 3. 新六视图逐行实测 15 项读数（R2 级）
python scripts/extract_strokes.py # 4. 图41 墨线矢量化 → handle_strokes.json
python scripts/build_geom.py      # 5. 网格 + 三视图 PNG + geom.json
python scripts/calibrate.py       # 6. 轮廓数字化 + 三格标定 → calibration.json
python scripts/audit.py           # 7. 形制判据离线真算 → audit.json
python scripts/score_handle.py    # 8. 逐笔复刻度与几何贴合度 → handle_score.json
python scripts/freeze_spec.py     # 9. 冻结 evaluation-spec-v1
python scripts/classify_strokes.py# 10. 40 笔 S/V/G/C 分类 + 盲测密封
python scripts/verify_eval.py     # 11. 独立验收器 → eval_v1.json（PARTIAL 6/9）
python scripts/decompose_geom.py  # 12. 几何误差 6 分量 → geom_decomp.json
python scripts/audit_skeleton.py  # 13. 骨架独立审核 → skeleton_audit.json（PASS 9/9）
# 迭代（可选复现）：python scripts/optimize_handle.py 40 31 / scan_handle.py / scan2_handle.py
python scripts/freeze_spec_v2.py  # 14. 冻结 9999 协议 v2（先冻结再打分）
python scripts/fusion_engine.py   # 15. 6 引擎 + 仲裁 → fusion_v2.json（44 判据）
python scripts/make_fusion_image.py # 16. 360 环带与饱满度仪表 PNG
python scripts/upgrade_sphere.py  # 17. 球面 108 帧 + 扰动候选 → sphere_v19.json
node scripts/frame_readback.js    # 18. 帧像素回读 + 尺子体检 → frame_readback.json
python scripts/build_registry.py  # 19. 构建链登记册
python scripts/core_checks.py    # 20. 内核契约（顶点重算）
python scripts/ornament_v21.py   # 21. 纹饰缩比 / 对称居中观测
python scripts/design_handle.py  # 22. 自创第三款手提把 → design_handle.json
python scripts/topology_graph.py # 23. 全器拓扑结构 + A/B 版本比对
python scripts/make_topology_image.py  # 24. 全器拓扑结构图（含用户给的图片）
python scripts/build_html.py      # 25. 几何 + 底图 + 审计 + 协议摘要 → 单文件 3D HTML
node scripts/verify.js            # 26. 运行时自检 + 十态截图
node scripts/verify2.js           # 27. OBJ / 六相 / 移动端
python scripts/make_compare.py    # 28. 对照板 / 详图 / 十态预览
# 收敛复跑：build_registry.py / core_checks.py（产物定稿后再登记）
python scripts/make_manifest.py   # 29. 全量同步清单
python scripts/gate_local.py     # 30. 发布前十道闸（含洁净沙箱 md5 复现）
```

验收脚本默认用 `/usr/bin/google-chrome`，可用 `CHROME_PATH` 覆盖。PNG 出图需要中文字体（文泉驿或 Noto CJK）；HTML 产物不依赖本机字体。

## 验收读数

```
构建自检        48/48
页面运行时自检  52/52
形制判据        16/29 PASS
球面 extension  PARTIAL 6/7 · 108 帧 · 扰动候选 3/3 否决
纹饰 v2.1       PASS 7/7 · 占手把 0.5000 · 镜像 1e-09 · 缩比 0.5
⑨ 手提把三款    甲原稿 / 乙莲花 / 丙尚象棱（自创 D 级）
  自创款自检      PASS 11/11 · 88 v / 82 f · B 隐藏 · V 叠加预览
v2.4 手把复刻   新六视图 15 项 R2 读数 · 鳞片叠压叶 / 三层莲花 / 扁鼓双唇环 / 圆口沿
⑩ 全器拓扑       用户给的图41/图40 + 三层拓扑 + A/B 比对
  拓扑比对        PARTIAL 13/14 · 图编辑距离 7 · cycle rank 0→1
帧回读          PASS 10/10 · 尺子体检 / 观测盲区 / 3 帧复渲
内核契约        PASS 10/10 · 顶点重算 · 登记册 29 步
发布闸门        PASS 10/10 · 洁净沙箱 md5 逐字节相同
9999 融合互证   PARTIAL 33/44 · 75.0% · 距 99.99% 差 24.99 pt（E6 判据改为与当前输入同源）
360 认知投影    36 帧 · IoU p05 0.9633 · 留一 p95 6.17% · 最坏 90°
饱满度          凸包比 0.577 · AABB 填充 0.3225 · 球形度 0.3487
精确自交        4574 对（①提梁 220 / ②莲瓣 4354）· SAT 11 轴
骨架审核        PASS 9/9（几何账 · 边界/非流形/退化面/抽稀越界 0 · 漂移 0）
999 冻结协议    evaluation-spec-v1 FROZEN · 6 份 SHA-256 · 5 条防作弊锁
独立验收        PARTIAL 6/9（99.9% 未达）
  全局 100.0% / dev 93.188% / blind 75.737% / H95 1.49 px
  τ=1 曲线 89.036/86.867 · 断笔 3 · 置换对照降 56.774%
  S/V/G/C 15/12/5/4 · 争议另库 13 笔
几何误差分解    6 分量 · 形状残差缺口 47.119 pt · 末20轮增益 0 · 99.9% 不可达
逐笔复刻度      100.0%（聚合口径 · 门槛 99 ✓ · 40 笔 / 20014 px）
几何网格贴合度  22.878%（v2.1 纹饰缩比后重算；v1.4 迭代最优 52.663%，起点 23.755%）
装壶适配达标率  100%（5/5 · S=0.00164854 · 钩端距环心 0.0264 < 0.062）
网格            7838 v / 7920 f / 15684 e
三格剪影越界    0.0% / 6.02% / 0.01%（全落手把替换区；壶体区 0/0/0%）
三格标定残差    16.837 px / 1.7862%（门槛 ≤2 px 且 ≤0.4%）→ 归因输入矛盾
accuracy95      56.95 / 49.71 / 49.95 px（门槛 ≤2.5 px）→ 含替换区轮廓差
拱指数拟合      p/q = 0.576/1.094 · RMS 0.02570（180 点）
双路体积差      52.582%
边界边          0
四边面          7608/7920 = 96.061%
零面积退化面    0（lathe 极点塌缩）
圆锥半径线性    残差 0.0
圆截面偏差      8.3e-17
母线残差        7.3e-17
根部内埋        20/20 · 0.025
等壁厚 CV       1.7e-15
OBJ 越界引用    0
零外链          0
移动端          390×844 无横向溢出
控制台          ERRORS []
```

## 设计优势与不足（摘要）

**优势**：三视由同一网格正交派生；判据全部可复核而非肉眼；形制以复刻为准（宽高比、正圆盖口、8 主棱、严格圆锥台）；单变量六相、渲染证「象」线框证「形没漂」；单文件离线可开；交界用曲面求交生成腋线弧而非贴假线；**v1.1 把「构建自洽」与「形制正确」分账**，三格标定显式优化、参数卡 M/I/A 带区间、规格层与面轮廓度框架、硬边界 H1–H9 外显，偏差与被否稿都留痕。

**不足**：软光栅近似不是物理渲染；**9999 融合互证协议仅 75.0%（PARTIAL 33/44）**、精确自交 3360 对分区归因未修、90° 最坏视角留一预测 6.16% > 2%、球面三环留一 p95 3.2% > 2%；**999 冻结协议 PARTIAL 6/9（99.9% 未达）、形制判据 16/29 PASS、几何网格贴合度 22.878%**（v2.1 用户要求纹饰收拢至 1/2 后，与参考图铺满描线的贴合自然下降，属指令取舍而非建模误差）（标定残差、accuracy95、rim 偏差 FAIL，前两项归因原稿三格非等比，后两项是真实贴合差）；端口正圆与正视斜线严格正交下互斥，属几何取舍；**只有符号没有数值，不能当开模图**；轻量网格非 CAD 级曲面、z-buffer 未做；单案例复刻不是通用引擎。逐项状态见 [`docs/07-升级落地状态.md`](docs/07-升级落地状态.md)。

**v2.4 手把复刻**：新六视图逐行实测 15 项读数，形态升级为鳞片叠压叶、3 层 18 瓣莲花 + 莲蓬球瓣、扁鼓双唇束环、钩脚圆口沿；主网格 8354 v / 8452 f，边界 0、零面积 0、构建 48/48；保留「纹饰占手把 1/2、对称居中」主口径。详见 [`docs/24`](docs/24-新六视图手把复刻与形态升级.md)。

**⑩ 全器拓扑结构**：一张总图含用户给的图41/图40、8 分件拓扑线框三视、装配抽象图与 A/B 比对；T1 网格 / T2 装配 / T3 转录三层分账，拓扑判据 **PARTIAL 13/14**，唯一 FAIL 是 B 版三角环使 cycle rank 0→1（真差异，如实留）；详见 [`docs/23`](docs/23-全器拓扑结构与版本比对.md)。

**⑨ 手提把三款**：甲原稿藤编挂环（线描复原）、乙莲花拱提梁（现行）、丙**尚象棱提梁**（自创 D 级：正 8 边截面呼应壶身 8 主棱、8 段折拱、平握段 0.5105）。原两款与主网格一字不动；新创款独立成栏，按 B 隐藏、① 态按 V 叠加预览；详见 [`docs/22`](docs/22-自创第三款手提把与三款并置.md)。

**纹饰 v2.1**：莲花纹饰缩比 0.5、② 分件 x 跨度占提梁总跨精确 0.5、左右镜像 Hausdorff 1e-09，其余 7 分件哈希一致；详见 [`docs/21`](docs/21-莲花纹饰缩比与对称居中.md)。

**跨仓互补**：方法口径借上游 `zhiqi-shangxiang` 的 registry / gate / 全绿陷阱 / 内核整合 / 元认知审视报告，见 [`docs/20`](docs/20-跨仓优势互补与帧回读突破.md)；两仓并排不合并。

**仓库地址**：https://github.com/q1z2q3-debug/zhiqi-teapot-3d（公开；与上游 `zhiqi-shangxiang` 并排）。`master` 上有另一条并行线 `v8.0-提梁壶3D复刻/`（T1–T44 全绿、10000/10000、双立体模型）与 v8.1；本线 v2.0 推独立分支 `v2.0-frame-readback`，并排不覆盖不合并。凭证不进仓、不进 remote URL。

**诚实声明**：本版「9999」只评价融合互证协议，不是几何复刻度，当前未达标；详见 [`docs/17`](docs/17-融合互证引擎与9999协议.md) 与 [`docs/18`](docs/18-360认知投影与饱满立体.md)。本版「999」指描线层在冻结协议与盲测下追求的 99.9% 覆盖率，当前未达标；旧 100% 为聚合口径。几何 99.9% 不可达，五账分列，H1–H9 未解锁前不得标「原物复刻完成」，当前最高只支持 L1 的部分主张。详见 [`docs/11-999冻结协议落地.md`](docs/11-999冻结协议落地.md) 与 [`docs/12-骨架审核与推进.md`](docs/12-骨架审核与推进.md)。

**全量资产索引**：[`SYNC_MANIFEST.md`](SYNC_MANIFEST.md)（文件级 SHA-256）；
方法内核见 [`docs/13`](docs/13-方法内核与认知诚实.md)、能力单元见 [`docs/14`](docs/14-能力单元与复现工作流.md)、
指令谱见 [`docs/15`](docs/15-需求指令谱与版本演化.md)、元认知体系见 [`docs/16`](docs/16-元认知与自检体系.md)。
平台内部提示词、内置技能与工具清单、调用参数与委托原文不在同步范围。

完整版见 [`docs/01-设计优势与不足.md`](docs/01-设计优势与不足.md)。

## 边界声明

- 纯器无字，铭文为叠加层、不进网格；推断与实测分开标注。
- 未注尺寸按实物取样；铸铁收缩与变形留量、拔模斜度、公差链均未定。
- 上游「接缝闭合 = 首末列差 ÷ 邻列中位差」等口径见 `docs/02-方法链与判据.md`；本案例不做青花长卷展开贴图。
- 被否的稿不销毁：撤出正式文档、另存 `archive/` 与校准记录并标注；被否方案与 TODO 项在 ⑥ 复刻审计中留痕，不包装为已解决。
- 硬边界 H1–H9 原样外显于 ⑥ 复刻审计；自检 52/52 只证构建自洽，不证形制正确。
- 手把按图40–43 升级为莲花拱提梁；v1.4 达逐笔复刻度 99 门槛（描线层 100%），几何网格贴合度 52.663% 单列不冒充；描线层与网格层分开记账。R/F 级读数不混入 M 级，越界按手把/壶体分区归因。v2.1 按用户指令把整个莲花纹饰缩小为占手把 1/2、对称居中，几何网格贴合度随之由 52.663% 降至 22.878%，如实重算不追认旧值。
- 冷存口径：GB 级母本与大页不进仓，挂 Releases，包内保留原路径。

## 许可

MIT。上游仓库 `q1z2q3-debug/zhiqi-shangxiang` 同为 MIT；本仓为独立案例，参考片段置于 `reference/` 并标注来源。
