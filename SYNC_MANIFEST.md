# 全量同步清单（v2.4）

> 由 `scripts/make_manifest.py` 生成；文件级 SHA-256 供第三方核对完整性。
> 共 **149** 个文件、**18.86 MB**。

## 分类汇总

| 类别 | 文件数 | 字节 |
| --- | --- | --- |
| 产物 / 只读数据 | 31 | 7346511 |
| 代码 / 能力单元 | 34 | 420963 |
| 存疑另库 | 8 | 6332055 |
| 方法文档 | 25 | 186345 |
| 来源留痕 | 28 | 1535646 |
| 根配置 / 清单 | 6 | 50638 |
| 验收截图 | 17 | 3903776 |

## 同步范围

**纳入**：本项目自建脚本与能力单元（含 6 引擎 + 1 仲裁、帧回读、内核契约、发布闸门、自创手提把、全器拓扑比对、新六视图手把实测）；方法内核 / 元认知 / 自检体系文档；用户侧需求指令谱与版本演化；专家指导研究成果；上游方法摘要与来源标注；全部产物、验收截图、存疑另库留痕；根配置与依赖清单。

**不纳入**：平台系统提示词、内置技能与工具清单、调用参数与委托原文、内部规则与架构不在同步范围。

## 文件清单

| 路径 | 字节 | SHA-256 | 类别 |
| --- | --- | --- | --- |
| `.gitignore` | 181 | `bf19fa7dd95eccc8…` | 根配置 / 清单 |
| `CHANGELOG.md` | 28304 | `d4f0e2a8cb5352cc…` | 根配置 / 清单 |
| `LICENSE` | 1246 | `7a4f3c48149d7b41…` | 根配置 / 清单 |
| `README.md` | 20536 | `0ab849465a0416bc…` | 根配置 / 清单 |
| `archive/README.md` | 1418 | `e72699db24fd855b…` | 存疑另库 |
| `archive/draw_engineering.py` | 6885 | `04f4562a0015b2d7…` | 存疑另库 |
| `archive/draw_lid_detail.py` | 8690 | `83eb48b313e4d77e…` | 存疑另库 |
| `archive/上一版_纹饰占满_v2.0_geom.json` | 1087742 | `c898cd35f38fedb1…` | 存疑另库 |
| `archive/早期工程图/提梁结构工程图.png` | 2818931 | `b321875283a1c3ad…` | 存疑另库 |
| `archive/早期工程图/烧壶分件工程总图.png` | 966137 | `14e3c9926ce20a3b…` | 存疑另库 |
| `archive/早期工程图/盖子与壶体匹配详图.png` | 985085 | `20eb69f39bc811e0…` | 存疑另库 |
| `archive/早期工程图/般若自在烧壶_五态预览.png` | 457167 | `bdd4c9252ef40056…` | 存疑另库 |
| `assets/audit.json` | 4460 | `e73f8f05f7de2978…` | 产物 / 只读数据 |
| `assets/calibration.json` | 77447 | `827d0484cc5ea01d…` | 产物 / 只读数据 |
| `assets/chain_registry.json` | 11242 | `b90181c37c93f69a…` | 产物 / 只读数据 |
| `assets/core_checks.json` | 1733 | `60f069ee13505f9c…` | 产物 / 只读数据 |
| `assets/design_handle.json` | 7245 | `b8e93c9d5ba2babe…` | 产物 / 只读数据 |
| `assets/eval_v1.json` | 2311 | `be9022770ec14e98…` | 产物 / 只读数据 |
| `assets/evaluation-spec-v1.json` | 4799 | `5817a8a2e5d4e22d…` | 产物 / 只读数据 |
| `assets/evaluation-spec-v2.json` | 4344 | `fcd63cf09ad027c9…` | 产物 / 只读数据 |
| `assets/frame_readback.json` | 5337 | `10817837fd78daac…` | 产物 / 只读数据 |
| `assets/fusion_v2.json` | 15604 | `eb34bf84c5937148…` | 产物 / 只读数据 |
| `assets/geom.json` | 1187703 | `eaed35a99b98f0ec…` | 产物 / 只读数据 |
| `assets/geom_decomp.json` | 1473 | `e99a72947bc67466…` | 产物 / 只读数据 |
| `assets/handle_measure.json` | 11732 | `35f18cff754ee0c4…` | 产物 / 只读数据 |
| `assets/handle_measure_v24.json` | 2945 | `759cc4e177c26cdd…` | 产物 / 只读数据 |
| `assets/handle_opt_log.json` | 15734 | `8baf8f30eacbe2b2…` | 产物 / 只读数据 |
| `assets/handle_params.json` | 1777 | `c788b20638a35dc4…` | 产物 / 只读数据 |
| `assets/handle_score.json` | 1704 | `ba079ff9fef629b6…` | 产物 / 只读数据 |
| `assets/handle_strokes.json` | 244766 | `108404cfe012ea2c…` | 产物 / 只读数据 |
| `assets/ornament_v21.json` | 2262 | `f675edb60d3e91a8…` | 产物 / 只读数据 |
| `assets/skeleton_audit.json` | 6358 | `e70a3182dc57ed0d…` | 产物 / 只读数据 |
| `assets/sphere_v19.json` | 17833 | `89bb0e783a535ab5…` | 产物 / 只读数据 |
| `assets/stroke_disputed.json` | 3473 | `50020d032b66f5ac…` | 产物 / 只读数据 |
| `assets/stroke_ledger.json` | 8332 | `efeaab8facce8287…` | 产物 / 只读数据 |
| `assets/topology_graph.json` | 9047 | `51fad7cfb2bcf643…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_全器拓扑结构图.png` | 587495 | `b1ef35e16f20331d…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_十态预览.png` | 1144050 | `391c2f31dee5cc3d…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_壶嘴交界详图.png` | 174741 | `558156a82e5137a2…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_形制差别对照板.png` | 526646 | `6473853b35b37a2d…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_拓扑线框三视图.png` | 213038 | `b9a0559b54fb9606…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_拓扑线框三视图与3D.html` | 2881456 | `6de9ea18c85ebbd3…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_融合互证360环带.png` | 169424 | `97e6811f719e06e5…` | 产物 / 只读数据 |
| `docs/00-专家指导方案.md` | 43586 | `bc4ae583d601d4b8…` | 方法文档 |
| `docs/01-设计优势与不足.md` | 8759 | `3c873b87d19b9725…` | 方法文档 |
| `docs/02-方法链与判据.md` | 2527 | `b6d1715b1917268f…` | 方法文档 |
| `docs/03-形制校准记录.md` | 4023 | `2190d491ad12b271…` | 方法文档 |
| `docs/04-壶嘴圆锥台复刻.md` | 1961 | `fde3bb1630584d43…` | 方法文档 |
| `docs/05-接口契约.md` | 2191 | `bc8243e38f57687a…` | 方法文档 |
| `docs/06-规格卡.md` | 3618 | `065fe999e50da9b1…` | 方法文档 |
| `docs/07-升级落地状态.md` | 15793 | `5cf17c65907e2920…` | 方法文档 |
| `docs/08-莲花提梁复刻.md` | 4856 | `80e8948005dcab57…` | 方法文档 |
| `docs/09-逐笔复刻与装壶适配.md` | 7014 | `50fb40750af78e77…` | 方法文档 |
| `docs/10-莲花复刻99门槛与迭代.md` | 6461 | `a73d0710f26859d4…` | 方法文档 |
| `docs/11-999冻结协议落地.md` | 7588 | `119bd40b3e017be3…` | 方法文档 |
| `docs/12-骨架审核与推进.md` | 6173 | `8b7ea2bc8ae92603…` | 方法文档 |
| `docs/13-方法内核与认知诚实.md` | 5384 | `70af18faf8c4e86b…` | 方法文档 |
| `docs/14-能力单元与复现工作流.md` | 8057 | `1c54fc8e019f4d48…` | 方法文档 |
| `docs/15-需求指令谱与版本演化.md` | 6328 | `0e0705bed0281204…` | 方法文档 |
| `docs/16-元认知与自检体系.md` | 5144 | `719ebc27a649fc45…` | 方法文档 |
| `docs/17-融合互证引擎与9999协议.md` | 7495 | `a2b4a2ca73ea4bcb…` | 方法文档 |
| `docs/18-360认知投影与饱满立体.md` | 4470 | `a352295c08ffb5c5…` | 方法文档 |
| `docs/19-球面认知投影升维与扰动裁决.md` | 5043 | `61fcc5c0dc5c1804…` | 方法文档 |
| `docs/20-跨仓优势互补与帧回读突破.md` | 8838 | `6db056b9ab18dbf4…` | 方法文档 |
| `docs/21-莲花纹饰缩比与对称居中.md` | 5211 | `fff772cad10bef2c…` | 方法文档 |
| `docs/22-自创第三款手提把与三款并置.md` | 5414 | `f2b6b60f8abbc26c…` | 方法文档 |
| `docs/23-全器拓扑结构与版本比对.md` | 5406 | `0446e64b074b8cbd…` | 方法文档 |
| `docs/24-新六视图手把复刻与形态升级.md` | 5005 | `2e3ca0cc9e89ab11…` | 方法文档 |
| `docs/figures/fig_roadmap.png` | 244162 | `23e082c584056c21…` | 验收截图 |
| `docs/figures/fig_speclayer.png` | 169571 | `ba16299a419ed8a0…` | 验收截图 |
| `docs/screenshots/shot_audit.png` | 313332 | `798914acfb3d8c87…` | 验收截图 |
| `docs/screenshots/shot_back.png` | 356183 | `c68d4c43408ebab8…` | 验收截图 |
| `docs/screenshots/shot_design_overlay.png` | 145474 | `07769b0ff455d6ee…` | 验收截图 |
| `docs/screenshots/shot_eval999.png` | 335743 | `3cd5e23a725e37ff…` | 验收截图 |
| `docs/screenshots/shot_fusion.png` | 269159 | `4ac30fd8e8a8b2f0…` | 验收截图 |
| `docs/screenshots/shot_handle.png` | 260509 | `c5dd88bd073daab5…` | 验收截图 |
| `docs/screenshots/shot_handles.png` | 201665 | `77cae9770955f0f5…` | 验收截图 |
| `docs/screenshots/shot_handles_hidden.png` | 206528 | `9376c0356d8446ee…` | 验收截图 |
| `docs/screenshots/shot_mobile.png` | 208312 | `8830f6a64502382d…` | 验收截图 |
| `docs/screenshots/shot_skeleton.png` | 293136 | `d6e477887463b45e…` | 验收截图 |
| `docs/screenshots/shot_solid.png` | 138947 | `fa7f319314e294b3…` | 验收截图 |
| `docs/screenshots/shot_spout.png` | 209750 | `6666e646217e0fa9…` | 验收截图 |
| `docs/screenshots/shot_topology.png` | 206085 | `ec83d4d8f9ce3c9d…` | 验收截图 |
| `docs/screenshots/shot_views.png` | 190404 | `9ed1776391e95b5e…` | 验收截图 |
| `docs/screenshots/shot_wire.png` | 154816 | `cc7897b169a68137…` | 验收截图 |
| `package.json` | 347 | `8ac4356b7cdb6d44…` | 根配置 / 清单 |
| `reference/README.md` | 2451 | `c084e5851b18e95e…` | 来源留痕 |
| `reference/cases__bodhi__README.md` | 8879 | `a79fd7139cc49bfb…` | 来源留痕 |
| `reference/cases__bodhi__报告__05_TEA01形制对齐报告.md` | 8493 | `651a76d47d603783…` | 来源留痕 |
| `reference/cases__bodhi__报告__07_比例核对报告.md` | 7210 | `2a0224e5d10cfd87…` | 来源留痕 |
| `reference/cases__bodhi__报告__08_资料口径与边界.md` | 1913 | `e154499619253ca5…` | 来源留痕 |
| `reference/cases__registry.json` | 7999 | `2fee39045cb9759b…` | 来源留痕 |
| `reference/docs__10-六相与材质维度.md` | 4213 | `2e38229333c89558…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__dimension-discipline__SKILL.md` | 1150 | `9440943184b1c2cf…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__form-lock__SKILL.md` | 759 | `e612188639df44e9…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__material-region__SKILL.md` | 545 | `5b90e6660166437b…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__orthographic-views__SKILL.md` | 1017 | `69df6b32491caf74…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__review-gate__SKILL.md` | 737 | `e5c9db52bbfab325…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__style-anchor__SKILL.md` | 961 | `35015da6fc66b6b9…` | 来源留痕 |
| `reference/playbook__六相工作流__skills__wireframe-coord__SKILL.md` | 1384 | `e6fcea417e452742…` | 来源留痕 |
| `reference/上游-制器尚象-方法摘要.md` | 2714 | `54a3ee0eca5101cc…` | 来源留痕 |
| `reference/专家指导-999突破方案.md` | 47417 | `9c030beceb837cf8…` | 来源留痕 |
| `reference/专家指导-形制复刻突破方案.md` | 43638 | `1f9a35c3ef0462b1…` | 来源留痕 |
| `reference/参考图/CMP_20261212065456825_4d7c5e68.png` | 88503 | `ffd6bf0d6a01bd6e…` | 来源留痕 |
| `reference/参考图/CMP_20261212070945777_1e9de57a.png` | 106425 | `07d5e1f85dc5c760…` | 来源留痕 |
| `reference/参考图/CMP_20261212072523403_b3e82d30.png` | 83429 | `2eba452db96239f2…` | 来源留痕 |
| `reference/参考图/CMP_20261212072524103_633e01ee.png` | 123671 | `5584774c39008831…` | 来源留痕 |
| `reference/参考图/CMP_20261212110757187_75c49cbd.png` | 157327 | `1d18a8353d9d0d89…` | 来源留痕 |
| `reference/参考图/CMP_20261214004312569_678a13dd.jpeg` | 120580 | `bb91ed1c35499014…` | 来源留痕 |
| `reference/参考图/CMP_20261214004528841_b5f84d83.png` | 120034 | `e98c955be16b40ce…` | 来源留痕 |
| `reference/参考图/CMP_20261214004529243_57f54007.png` | 76210 | `83838e0ab44cbeb2…` | 来源留痕 |
| `reference/参考图/CMP_20261214004529608_358cfa92.png` | 190214 | `2c0dc9cf9e4e64d9…` | 来源留痕 |
| `reference/参考图/CMP_20261214190914956_bc3238e2.png` | 211548 | `67022c293b132667…` | 来源留痕 |
| `reference/参考图/CMP_20261214190916985_74d2718a.png` | 116225 | `75d69ddd7999af6d…` | 来源留痕 |
| `requirements.txt` | 24 | `48bfe14efbd39394…` | 根配置 / 清单 |
| `scripts/_paths.py` | 953 | `74bcfee028bb290a…` | 代码 / 能力单元 |
| `scripts/audit.py` | 15847 | `70d7c57da5505cc8…` | 代码 / 能力单元 |
| `scripts/audit_skeleton.py` | 13050 | `ea43df2d94fe69e7…` | 代码 / 能力单元 |
| `scripts/build_geom.py` | 62024 | `87add08dd7607daa…` | 代码 / 能力单元 |
| `scripts/build_html.py` | 103662 | `3a500fb2d5e7d6f4…` | 代码 / 能力单元 |
| `scripts/build_registry.py` | 7530 | `4ce5eae2b92a7e0a…` | 代码 / 能力单元 |
| `scripts/calibrate.py` | 7399 | `968d21fcc4229795…` | 代码 / 能力单元 |
| `scripts/classify_strokes.py` | 5111 | `4eddaba7c0fb8fd3…` | 代码 / 能力单元 |
| `scripts/core_checks.py` | 4944 | `2e9963acf5f269d4…` | 代码 / 能力单元 |
| `scripts/decompose_geom.py` | 7627 | `9c0483b4f8983dae…` | 代码 / 能力单元 |
| `scripts/design_handle.py` | 9118 | `10dd8fbf55854167…` | 代码 / 能力单元 |
| `scripts/extract_strokes.py` | 3551 | `d280e495275536a2…` | 代码 / 能力单元 |
| `scripts/frame_readback.js` | 9710 | `2bd7505c3b2b6f3a…` | 代码 / 能力单元 |
| `scripts/freeze_spec.py` | 6060 | `a672018f8b96add2…` | 代码 / 能力单元 |
| `scripts/freeze_spec_v2.py` | 5195 | `4af53e4c415f5b1b…` | 代码 / 能力单元 |
| `scripts/fusion_engine.py` | 25852 | `bd8e4cc500557e0d…` | 代码 / 能力单元 |
| `scripts/gate_local.py` | 8983 | `e048de8c96ec09a3…` | 代码 / 能力单元 |
| `scripts/make_compare.py` | 9222 | `6f6ae7f044d90cf2…` | 代码 / 能力单元 |
| `scripts/make_fusion_image.py` | 6775 | `08e9f96df7614802…` | 代码 / 能力单元 |
| `scripts/make_manifest.py` | 4568 | `13538fe0e6044b26…` | 代码 / 能力单元 |
| `scripts/make_topology_image.py` | 12231 | `b72f8fc3ffa6d112…` | 代码 / 能力单元 |
| `scripts/measure_diff.py` | 3380 | `d3ce1b17dbd28fce…` | 代码 / 能力单元 |
| `scripts/measure_handle.py` | 12178 | `66f7554106a3e1a5…` | 代码 / 能力单元 |
| `scripts/measure_handle_v24.py` | 9538 | `ad07e4db1c309cd5…` | 代码 / 能力单元 |
| `scripts/optimize_handle.py` | 4573 | `7fbc0274738093ee…` | 代码 / 能力单元 |
| `scripts/ornament_v21.py` | 6510 | `e36c1dfe8f7e438f…` | 代码 / 能力单元 |
| `scripts/scan2_handle.py` | 1088 | `44fc231a1a4b8541…` | 代码 / 能力单元 |
| `scripts/scan_handle.py` | 1461 | `c107cb35c1223b6b…` | 代码 / 能力单元 |
| `scripts/score_handle.py` | 9607 | `da1de3969460b377…` | 代码 / 能力单元 |
| `scripts/topology_graph.py` | 15313 | `46f49fd0f861dbf3…` | 代码 / 能力单元 |
| `scripts/upgrade_sphere.py` | 10449 | `28fde43199546049…` | 代码 / 能力单元 |
| `scripts/verify.js` | 3976 | `a56407ec5072e03e…` | 代码 / 能力单元 |
| `scripts/verify2.js` | 2709 | `d6bffcbb672375df…` | 代码 / 能力单元 |
| `scripts/verify_eval.py` | 10769 | `55bdd1adf3e5f500…` | 代码 / 能力单元 |

## 复现

```bash
python scripts/make_manifest.py   # 29. 重算全量清单
git status --short               # 应为空（清单自洽）
```

完整哈希见 `assets/sync_manifest.json`。
