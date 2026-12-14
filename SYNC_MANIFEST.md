# 全量同步清单（v2.0）

> 由 `scripts/make_manifest.py` 生成；文件级 SHA-256 供第三方核对完整性。
> 共 **129** 个文件、**17.08 MB**。

## 分类汇总

| 类别 | 文件数 | 字节 |
| --- | --- | --- |
| 产物 / 只读数据 | 26 | 5615733 |
| 代码 / 能力单元 | 30 | 2331481 |
| 存疑另库 | 7 | 5243846 |
| 方法文档 | 21 | 158367 |
| 来源留痕 | 26 | 1207873 |
| 根配置 / 清单 | 6 | 38641 |
| 验收截图 | 13 | 3312605 |

## 同步范围

**纳入**：本项目自建脚本与能力单元（含 6 引擎 + 1 仲裁、帧回读、内核契约、发布闸门）；方法内核 / 元认知 / 自检体系文档；用户侧需求指令谱与版本演化；专家指导研究成果；上游方法摘要与来源标注；全部产物、验收截图、存疑另库留痕；根配置与依赖清单。

**不纳入**：平台系统提示词、内置技能与工具清单、调用参数与委托原文、内部规则与架构不在同步范围。

## 文件清单

| 路径 | 字节 | SHA-256 | 类别 |
| --- | --- | --- | --- |
| `.gitignore` | 181 | `bf19fa7dd95eccc8…` | 根配置 / 清单 |
| `CHANGELOG.md` | 20086 | `3d598b288ae2ad3d…` | 根配置 / 清单 |
| `LICENSE` | 1246 | `7a4f3c48149d7b41…` | 根配置 / 清单 |
| `README.md` | 16757 | `855a1d4bba8532a4…` | 根配置 / 清单 |
| `archive/README.md` | 951 | `33e7790d8fdff56f…` | 存疑另库 |
| `archive/draw_engineering.py` | 6885 | `04f4562a0015b2d7…` | 存疑另库 |
| `archive/draw_lid_detail.py` | 8690 | `83eb48b313e4d77e…` | 存疑另库 |
| `archive/早期工程图/提梁结构工程图.png` | 2818931 | `b321875283a1c3ad…` | 存疑另库 |
| `archive/早期工程图/烧壶分件工程总图.png` | 966137 | `14e3c9926ce20a3b…` | 存疑另库 |
| `archive/早期工程图/盖子与壶体匹配详图.png` | 985085 | `20eb69f39bc811e0…` | 存疑另库 |
| `archive/早期工程图/般若自在烧壶_五态预览.png` | 457167 | `bdd4c9252ef40056…` | 存疑另库 |
| `assets/audit.json` | 4459 | `be683c659cf09b92…` | 产物 / 只读数据 |
| `assets/calibration.json` | 77447 | `827d0484cc5ea01d…` | 产物 / 只读数据 |
| `assets/chain_registry.json` | 8752 | `389d1d61fa533d28…` | 产物 / 只读数据 |
| `assets/core_checks.json` | 1733 | `2c500c5c955a10fe…` | 产物 / 只读数据 |
| `assets/eval_v1.json` | 2311 | `be9022770ec14e98…` | 产物 / 只读数据 |
| `assets/evaluation-spec-v1.json` | 4799 | `f0902d416b5f5652…` | 产物 / 只读数据 |
| `assets/evaluation-spec-v2.json` | 4344 | `307a1f832a253c4b…` | 产物 / 只读数据 |
| `assets/frame_readback.json` | 5257 | `9981bb04e8d3e07d…` | 产物 / 只读数据 |
| `assets/fusion_v2.json` | 15551 | `f7e6336620c7be66…` | 产物 / 只读数据 |
| `assets/geom.json` | 1087742 | `c898cd35f38fedb1…` | 产物 / 只读数据 |
| `assets/geom_decomp.json` | 1469 | `f1a034caf307d939…` | 产物 / 只读数据 |
| `assets/handle_measure.json` | 11732 | `35f18cff754ee0c4…` | 产物 / 只读数据 |
| `assets/handle_opt_log.json` | 15734 | `8baf8f30eacbe2b2…` | 产物 / 只读数据 |
| `assets/handle_params.json` | 571 | `713134d3fb243932…` | 产物 / 只读数据 |
| `assets/handle_score.json` | 1703 | `b3a65093b5563928…` | 产物 / 只读数据 |
| `assets/handle_strokes.json` | 244766 | `108404cfe012ea2c…` | 产物 / 只读数据 |
| `assets/skeleton_audit.json` | 6387 | `e66a1318a9aee7aa…` | 产物 / 只读数据 |
| `assets/sphere_v19.json` | 17938 | `e1503f0a824795c9…` | 产物 / 只读数据 |
| `assets/stroke_disputed.json` | 3473 | `50020d032b66f5ac…` | 产物 / 只读数据 |
| `assets/stroke_ledger.json` | 8332 | `efeaab8facce8287…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_八态预览.png` | 970630 | `882efe9832951daa…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_壶嘴交界详图.png` | 167879 | `0c609c3454cee53f…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_形制差别对照板.png` | 562776 | `9069375263cb3c70…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_拓扑线框三视图.png` | 230105 | `22741b50a62ddb71…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_拓扑线框三视图与3D.html` | 1992742 | `023d0c877cf9028e…` | 产物 / 只读数据 |
| `assets/般若自在烧壶_融合互证360环带.png` | 167101 | `aaa9a1575ef023aa…` | 产物 / 只读数据 |
| `docs/00-专家指导方案.md` | 43586 | `bc4ae583d601d4b8…` | 方法文档 |
| `docs/01-设计优势与不足.md` | 8759 | `3c873b87d19b9725…` | 方法文档 |
| `docs/02-方法链与判据.md` | 2527 | `b6d1715b1917268f…` | 方法文档 |
| `docs/03-形制校准记录.md` | 4023 | `2190d491ad12b271…` | 方法文档 |
| `docs/04-壶嘴圆锥台复刻.md` | 1961 | `fde3bb1630584d43…` | 方法文档 |
| `docs/05-接口契约.md` | 2191 | `bc8243e38f57687a…` | 方法文档 |
| `docs/06-规格卡.md` | 3618 | `065fe999e50da9b1…` | 方法文档 |
| `docs/07-升级落地状态.md` | 12578 | `4961be814743b3ce…` | 方法文档 |
| `docs/08-莲花提梁复刻.md` | 4856 | `80e8948005dcab57…` | 方法文档 |
| `docs/09-逐笔复刻与装壶适配.md` | 7014 | `50fb40750af78e77…` | 方法文档 |
| `docs/10-莲花复刻99门槛与迭代.md` | 6461 | `a73d0710f26859d4…` | 方法文档 |
| `docs/11-999冻结协议落地.md` | 7588 | `119bd40b3e017be3…` | 方法文档 |
| `docs/12-骨架审核与推进.md` | 6173 | `8b7ea2bc8ae92603…` | 方法文档 |
| `docs/13-方法内核与认知诚实.md` | 5384 | `70af18faf8c4e86b…` | 方法文档 |
| `docs/14-能力单元与复现工作流.md` | 6930 | `94b2cde45e27d3c7…` | 方法文档 |
| `docs/15-需求指令谱与版本演化.md` | 5323 | `fa6f677c1bbc8165…` | 方法文档 |
| `docs/16-元认知与自检体系.md` | 5144 | `719ebc27a649fc45…` | 方法文档 |
| `docs/17-融合互证引擎与9999协议.md` | 7495 | `a2b4a2ca73ea4bcb…` | 方法文档 |
| `docs/18-360认知投影与饱满立体.md` | 4470 | `a352295c08ffb5c5…` | 方法文档 |
| `docs/19-球面认知投影升维与扰动裁决.md` | 5043 | `61fcc5c0dc5c1804…` | 方法文档 |
| `docs/20-跨仓优势互补与帧回读突破.md` | 7243 | `2540aa3734fac2de…` | 方法文档 |
| `docs/figures/fig_roadmap.png` | 244162 | `23e082c584056c21…` | 验收截图 |
| `docs/figures/fig_speclayer.png` | 169571 | `ba16299a419ed8a0…` | 验收截图 |
| `docs/screenshots/shot_audit.png` | 311415 | `ab941edeabf45f04…` | 验收截图 |
| `docs/screenshots/shot_back.png` | 366358 | `5093e1821e00cc12…` | 验收截图 |
| `docs/screenshots/shot_eval999.png` | 339881 | `f5cd946b874dffa5…` | 验收截图 |
| `docs/screenshots/shot_fusion.png` | 255353 | `d6f6416ad75302c8…` | 验收截图 |
| `docs/screenshots/shot_handle.png` | 315421 | `bcbccb3949fd3b12…` | 验收截图 |
| `docs/screenshots/shot_mobile.png` | 228578 | `acbe3df01324e3a8…` | 验收截图 |
| `docs/screenshots/shot_skeleton.png` | 293002 | `f319386efab15ec1…` | 验收截图 |
| `docs/screenshots/shot_solid.png` | 184427 | `20f55d86c11b71bc…` | 验收截图 |
| `docs/screenshots/shot_spout.png` | 204126 | `81577e05a3d2af88…` | 验收截图 |
| `docs/screenshots/shot_views.png` | 210814 | `d28cd1f82cc1845c…` | 验收截图 |
| `docs/screenshots/shot_wire.png` | 189497 | `804213f3ce001d29…` | 验收截图 |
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
| `requirements.txt` | 24 | `48bfe14efbd39394…` | 根配置 / 清单 |
| `scripts/_check.js` | 1986343 | `44d23bdcf3d2e682…` | 代码 / 能力单元 |
| `scripts/_paths.py` | 953 | `74bcfee028bb290a…` | 代码 / 能力单元 |
| `scripts/audit.py` | 15847 | `70d7c57da5505cc8…` | 代码 / 能力单元 |
| `scripts/audit_skeleton.py` | 13050 | `ea43df2d94fe69e7…` | 代码 / 能力单元 |
| `scripts/build_geom.py` | 55871 | `2a47bd91393ec17a…` | 代码 / 能力单元 |
| `scripts/build_html.py` | 90069 | `f45426111a610bcd…` | 代码 / 能力单元 |
| `scripts/build_registry.py` | 6184 | `02397f4176402c55…` | 代码 / 能力单元 |
| `scripts/calibrate.py` | 7399 | `968d21fcc4229795…` | 代码 / 能力单元 |
| `scripts/classify_strokes.py` | 5111 | `4eddaba7c0fb8fd3…` | 代码 / 能力单元 |
| `scripts/core_checks.py` | 4944 | `2e9963acf5f269d4…` | 代码 / 能力单元 |
| `scripts/decompose_geom.py` | 7627 | `9c0483b4f8983dae…` | 代码 / 能力单元 |
| `scripts/extract_strokes.py` | 3551 | `d280e495275536a2…` | 代码 / 能力单元 |
| `scripts/frame_readback.js` | 9607 | `c8dde56c2181238e…` | 代码 / 能力单元 |
| `scripts/freeze_spec.py` | 6060 | `a672018f8b96add2…` | 代码 / 能力单元 |
| `scripts/freeze_spec_v2.py` | 5195 | `4af53e4c415f5b1b…` | 代码 / 能力单元 |
| `scripts/fusion_engine.py` | 25680 | `827d1c4d8d78668b…` | 代码 / 能力单元 |
| `scripts/gate_local.py` | 8603 | `4057e8547e8c0e83…` | 代码 / 能力单元 |
| `scripts/make_compare.py` | 8409 | `5d5528a8e4ee8ad6…` | 代码 / 能力单元 |
| `scripts/make_fusion_image.py` | 6775 | `08e9f96df7614802…` | 代码 / 能力单元 |
| `scripts/make_manifest.py` | 4502 | `c8ce16763d507c29…` | 代码 / 能力单元 |
| `scripts/measure_diff.py` | 3380 | `d3ce1b17dbd28fce…` | 代码 / 能力单元 |
| `scripts/measure_handle.py` | 12178 | `66f7554106a3e1a5…` | 代码 / 能力单元 |
| `scripts/optimize_handle.py` | 4573 | `7fbc0274738093ee…` | 代码 / 能力单元 |
| `scripts/scan2_handle.py` | 1088 | `44fc231a1a4b8541…` | 代码 / 能力单元 |
| `scripts/scan_handle.py` | 1461 | `c107cb35c1223b6b…` | 代码 / 能力单元 |
| `scripts/score_handle.py` | 9607 | `da1de3969460b377…` | 代码 / 能力单元 |
| `scripts/upgrade_sphere.py` | 10449 | `28fde43199546049…` | 代码 / 能力单元 |
| `scripts/verify.js` | 3487 | `42c994efb09e5dc4…` | 代码 / 能力单元 |
| `scripts/verify2.js` | 2709 | `d6bffcbb672375df…` | 代码 / 能力单元 |
| `scripts/verify_eval.py` | 10769 | `55bdd1adf3e5f500…` | 代码 / 能力单元 |

## 复现

```bash
python scripts/make_manifest.py   # 24. 重算全量清单
git status --short               # 应为空（清单自洽）
```

完整哈希见 `assets/sync_manifest.json`。
