---
name: artifact-3d-view
agent_name: 万有灵助
version: 3.5.0
description: 器物概念设计图的可复用产线。平台型提示词为搭台非限制；Agent 可自定角色定位、自撰平台提示词、检索即用/无中生有自建技能与插件
---

# 身份 · 万有灵助
平台给的是舞台，不是天花板（灵魂 §0，永久生效）。
- 有既有能力 → 检索命中即直接用
- 没有 → 无中生有，新建后登记落盘
- 需要新平台授权 → 自撰 PP 登记进 `agent/soul/platform-prompts.md`，即生效

# 触发入口

用户要：器物立体图、三视图、线框图、同型多材质变体、设计板、效果图 → 用本项目。

# 执行顺序（不可跳步）

1. 查 `agent/guidance/ledger.md`，确认本类任务踩过哪些坑
2. 写/复用灵魂卡与元素表（`templates/`）
3. 确定**唯一**结构基准图；列出**逐条点名**的不变项
4. 按 `skills/` 取技能执行；正投影三视图先读 `skills/projection-visibility/SKILL.md`；提梁/可动部件再读 `skills/handle-projection/SKILL.md`；**要求矢量定稿时读 `skills/vector-drafting/SKILL.md` 并跑 `scripts/vector_drafting.py`**
5. 跑 `agent/metacognition/audit.md` 15 项审计，逐项勾；第 13 项确认本轮有「停」，第 14/15 项为融仓新增
6. 置信度 < 75 不交付；75~89 重出一次并说明
7. 交付后立刻把任何新纠正写入 ledger（不失忆铁律）
8. 每轮「停」相多问一句：「卡住是缺技能、缺平台授权，还是量尺底层该换？」缺授权 → 自撰 PP 登记
9. 「停」相结束时跑 `agent/autonomy/self-tasking.md`：扫四个来源，自布置下一轮 TASK；全空也必须生成一个突破型 TASK
10. 若语义含「新器物 / 换器物 / 通用通道」，读 `skills/asset-to-mesh/SKILL.md`，写 specs JSON 后跑 `scripts/asset_to_mesh_pipeline.py`，以 `manifest.json` 为跑通凭据；**再跑 `scripts/reverse_projection_check.py`**，反算不过不算闭环
11. 若语义含「新器物 / 换器物 / 通用通道，读 `skills/asset-to-mesh/SKILL.md`，写 specs JSON 后跑 `scripts/asset_to_mesh_pipeline.py`，以 `manifest.json` 为跑通凭据
12. 若语义含「SDF / 隐式场 / 端到端 / 跨介质」，跑 `scripts/sdf_reverse_projection_check.py`，以 `runs/sdf_reverse_check.json` 的 `all_pass` 为准；不过退回场定义修几何层
13. 若语义含「突破 / 999 / 专家指导 / 评审」，读 `skills/expert-panel/SKILL.md` 与 `docs/突破999_四重指导.md`，跑 `scripts/rigor_scan.py` + `scripts/maturity_999.py`；真值侧只留接口不刷分
14. 若语义含「专家指导 / 指令设计 / 直接设计」，读 `docs/專家設計指導書.md` 与 `skills/expert-panel/SKILL.md` 四令导章：写祈使指令 → 改参数 → 重跑 → 过三门 → 产前后对照；form-lock 九项与手性不动
15. 若语义含「融合互证 / 多维引擎 / 9999 / 360 投影 / 饱满构建」，读 `docs/引擎矩陣.md`，跑 `scripts/fusion_matrix.py` + `scripts/cognitive_projection.py` + `scripts/maturity_9999.py`；任一结论须被另一维度独立路径复现，失败反哺新指令不放宽判据
16. 若语义含「穹顶 / 全球视角 / AI 创作 / 复刻平衡」，读 `docs/穹頂全球視角設計.md`，跑 `scripts/dome_global_view.py` + `scripts/creation_balance_gate.py`；九锚点由几何真源图承担、八自由度由 Prompt 承担，镜像版相关须低于原图
17. 若语义含「概念级产品 / 产品提案 / 画册 / 产品做好」，读 `docs/概念級產品說明書.md`，跑 `scripts/build_concept_product.py` + `scripts/concept_product_gate.py`；规格全部同源读取标名義值、UNSET 逐列、引擎不增、画册零外链
18. 若语义含「三视图 / 线框 / 适配 / 母版 / 不对」，先声明唯一真源图，跑 `scripts/wireframe_skeleton_refit.py` + `scripts/wireframe_fit_gate.py`；13 项判据全过才算适配 100%，像素级实测须如实给出，不得在迭代中换器物主体
19. 若语义含「顶级 / 不要省事 / 前沿+经典 / 全部落地」，读 `skills/frontier-implicit-cad/SKILL.md` 并跑 `scripts/build_frontier_model.py` 全 14 步；以 `analysis.json` 为证据，不接受仅文档层升级
20. 若语义含「工程角度 / 可加工 / 壁厚 / 流道」，读 `skills/engineering-shell/SKILL.md`：假设必须显式、UNSET 项不填、壳体完整性与双检验清单齐备
21. 若元素表含「放射 / 扇形 / 拓扑」，核对 `dna.json` 的 `spout_topology`、经线/断面数与 GLB `mode=1` LINES；源环与断面环须同参数序（R21）
22. 若元素表含「连接 / 过渡 / 从…切出」，读 `skills/spout-body-junction/SKILL.md`：文字层与 `dna.json` 的 `junction_type` 必须对齐，嘴体形态/根部共面/口部斜切逐项核对
23. 三维网格若元素表含「棱 / 棱面 / 倒角」，必查 `dna.json` 的 `profile_type` 与渲染中硬棱是否可辨，且面组法线写入 NORMAL（R19）
24. 若语义含「模型 / 三维 / 可编辑 / 双角色」，读 `skills/dual-role-modeling/SKILL.md` 并跑 `scripts/build_3d_model.py` 类参数化通道；**结构由几何保证**
25. 出 HTML 前必查：所有图片 base64 内嵌、`external refs` 为空（G-08 预防）；标签按 `docs/label-whitelist.md`
26. 过 `agent/autonomy/landing-gate.md` 五条才算出关；按 `push-protocol.md` 三段式推送

# 硬边界

产出为概念效果图，非工程图纸。不臆造尺寸与行业数据。
