## 确定性工具链与交付前必跑校验

本技能目录记为 `{baseDir}`。生产提示词工程包时，配合以下脚本确保结构零差错：

```bash
# 0. 定量反推节点整数时长（按角色台词字数、语速档位、错开旁白字数与动作缓冲反推 4–30s 时长与推荐镜头样式 S0-S5）
python3 {baseDir}/core/scripts/gala_prompt_builder.py calc-duration --dialogue-chars 28 --pace warm --narration-chars 0 --action-sec 12 --buffer-sec 2

# 1. 初始化项目资产 JSON（默认对齐 MAGI-2 4–30s）并按视觉画风 S1-S5 编译生图提示词
# 下例仅演示用户已确认 S1 的情况；其他风格替换 --style，不能据此默认选 S1。
python3 {baseDir}/core/scripts/gala_prompt_builder.py init --project "2027羊光之下" --plan B2 --style S1 --aspect 16:9 --out gala-pack.json
python3 {baseDir}/core/scripts/gala_prompt_builder.py render-prompts gala-pack.json --out 01-资产与生图提示词清单.md

# 1b. （多子镜头 / T>20s 长调度）生成 @场景地图（俯瞰圆形动线启动图：审稿带图例版 + 画布纯净视频版）及裁切已审移动连环格
python3 {baseDir}/core/scripts/blocking_map.py init --id D01 --scene-id s01_office --aspect 16:9 --out d01_blocking.json
python3 {baseDir}/core/scripts/blocking_map.py render d01_blocking.json --out-svg d01.svg --out-png d01_review.png --out-video-png d01_video_ref.png
python3 {baseDir}/core/scripts/blocking_map.py split-grid sh01_move_sheet.png --cols 3 --rows 1 --keep 1,3 --prefix SH01 --out-dir shots/

# 2. 写完手册后必跑 SOP 自动质检（校验 4<=T<=30 整数秒、总片长严格闭合、禁全片机械 15s 平分、S0-S5 样式匹配、纯空景禁挂人物、T>20s 时间轴分段锚点密度、refImages<=10 连续编号、台词/旁白折叠与错开、置顶本镜专属禁忌与 @场景地图 防污染禁令）
python3 {baseDir}/core/scripts/validate_gala_sop.py manual.md --speech-ledger speech-ledger.json --target-duration 60

# 3. （方案 A 获客 & 方案 B 成交 / 每轮改稿统一默认）校验节点时长闭合、生成版本对齐的 A4 审校与制作手册 PDF 三件套 + 全页缩略验收图
python3 {baseDir}/core/scripts/export_pdf_bible.py init --title "<片名>" --org "<客户名> · 2027 迎春年会" --theme editorial-warm --version v1.0 --target-duration 60 --out project-bible.json
python3 {baseDir}/core/scripts/export_pdf_bible.py build project-bible.json --speech-ledger speech-ledger.json \
  --out-pdf "<片名>_完整剧本与分镜脚本_v1.0.pdf" \
  --out-html "05_制作资料/<片名>_完整剧本与分镜脚本_v1.0.html" \
  --out-md "05_制作资料/<片名>_完整剧本与分镜脚本_v1.0.md" \
  --contact-sheet "/tmp/<片名>_v1.0_contact_sheet.jpg" --cols 4

# 4. （按需）将 Markdown 制作手册另导出为可编辑 .docx Word 文档
python3 {baseDir}/core/scripts/export_docx.py manual.md --out manual.docx
```

### 交付验收标准
- **台词全文覆盖**：交付同版本连续剧本与 `speech-ledger.json`；带清单校验须 `speech_coverage: verified`、0 Error，核对来稿全文无漏句、串角色、错序、重复与未确认删改。台词质量仍须朗读与人工内容审定。
- **`validate_gala_sop.py` 必须 0 Error 通过**（确认各节点 `4 <= T <= 30` 整数秒、无机械 15s 一刀切、`∑T_i == 目标片长` 严格闭合、`T > 20s` 满足 `K >= max(4, ceil(T/8))`）；若有 Warning 需核对合理性并在回复中说明。
- **方案 A / B 手册 PDF 均必过 4 道闸门**：① `sanity_checks` 正负正则校验与分镜总表节点时长闭合校验通过（改稿无旧片名、旧着装、被否决风格词残留；方案 A 须同步拦截硬导流违禁词）；② **本轮所有新增或修改的场景图/角色图均已由用户逐张过目确认（`approved`）**，未过审新图/改图不直接进 PDF；③ `export_pdf_bible.py` 导出无报错且文件体积建议 **≤ 10 MB**，并通过 `--contact-sheet` 生成整本缩略图读图核验，确认**无孤页、无芯片折行、无误裁切、页码交叉引用一致**；④ **非破坏性迭代**（`v1.0 → v2.0 → v2.1` 保留全部旧稿）。
- **文件落盘规范**：在当前工作区建立独立项目子目录（如 `年会获客-<热点或行业>-<画风>/` 或 `年会定制-<公司名>-<画风>/`），保存 `gala-pack.json` / `project-bible.json`、完整手册 `.md`、内联离线 `.html` 与外发 `.pdf`（及按需 `.docx`）。
- **回复自包含**：汇报本次方案类型、视觉画风与节点镜头样式（`S0–S5`）分布、各节点时长与总片长闭合结果、PDF 页数与体积、资产张数预估、生成文件绝对路径链接、自动校验与缩略图验收结果、**仍待甲方补齐/确认项**（注明自动检查不能替代人工内容与专业细节终审），以及下一步人工确认指引。

---

## 审稿通过后的「画布上墙」交接（严禁自动生成视频）

当用户（及甲方）**明确审定稿件**并要求将内容落入画布（如说出「审好了，放到画布里 / 连接画布导入」）时，按以下规则执行，**全程保持人控**：

1. **先锁定唯一输入源**：严格读取用户确认的最新定稿版本（如 `vFinal` / 指定版本号的 `.md` / `.json` 与已确认的本地图片文件），**不得混入历史旧稿，也不得擅自改写已审定文案、镜号与节点时长**。
2. **二选一执行入画布**（由用户指定或按当前环境已就绪能力选择）：
   - **方式 A｜连接画布（优先）**：若宿主已接入目标画布的 MCP / API / 插件，直接按结构化分幕创建画布分区，填入角色/场景/道具提示词（或已审定图片）及每个 MAGI-2 视频节点（按该节点 `4–30s` 动态整数时长与画幅设置参数）的 9+1 模块提示词卡片，并建立对应参考连接关系。
   - **方式 B｜操作电脑（浏览器 / 桌面自动化）**：若目标画布无直连接口，在用户指定的已打开、已登录画布窗口中，逐区摆放资产与分镜视频节点、配置 MAGI-2 对应时长与画幅、按本节点 `【参考素材】` 顺序上传 `@图1…@图N`（`N <= 10`，未出场角色与纯空景人物图绝不挂载，`@场景地图` 上传纯净视频版）并粘贴对应节点提示词。
3. **按已审场景图建立全能参考关系**：将角色、空景、道具、`@场景地图` 纯净版与人物入景图按本节点参考表接入多图全能参考槽位；缺少实际图片时标注资产 ID 与待补原因，不伪造文件或状态。回读确认**未启用首尾帧模式、未接尾帧接力边**，并逐节点核对 `起幅承接` 与 `结束画面`。
4. **台词独立回读**：按 `speech-ledger.json` 核对实际提示词及平台剧本/分镜对白字段（若平台提供），防止文本卡有词而实际对白字段为空。发现漏句或截断就修复并重读；无法回读时列为未完成项，详见 [台词生产规范](../../core/references/speech-production.md)。
5. **严格停机红线（只摆放，不生产）**：
   - **严禁自动点击「生成视频 / 批量运行 / 提交渲染 / 扣费确认」按钮**；
   - 遇登录校验、验证码、权限弹窗或画布结构与预期不符时，立即停手并汇报当前进度，交由用户接管；
   - 上墙完成后，截图或逐项列出「已入画布分区与视频节点清单（含每节点 S0–S5 样式与秒数）/ 对应定稿版本号 / 待补素材与审图状态」，**正式交回人工在画布中确认并自行触发视频生成**。
