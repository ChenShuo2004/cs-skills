# 项目管理与交付

涉及已有成片按[成片审片与返修](film-review.md)核验版本、逐镜回看和问题闭环。

接手先读项目根目录的 project.json、reviews.jsonl 和当前文件。以最近用户指令为准，核对旧记录是否仍适用。只查进度时运行 status 即止。单次小任务可直接交稿，不补建无关步骤。

## 项目建档

以下命令从 Skill 根目录执行，使用 Python 3.9+。已有项目只初始化缺失的配置，不覆盖源文件。

```bash
python3 core/scripts/project.py 项目目录 init 片名
python3 core/scripts/project.py 项目目录 status
```

按[项目模板](../templates/project.json)改 scope、version、stages 与 deliver。模板默认完整手册。只做剧本时保留 script，移除不相关依赖，按实际文件配置交付。仅做提示词草稿时使用 check 为 draft 的阶段，files 列齐四份输入 JSON 与 video-prompts.json，deliver 可为空。访谈、传记或客户项目按约定追加事实表、客户确认单、字幕等。不要为了通过检查删掉已承诺的产物。

- files 是相对项目根的非空文件，按依赖先后排阶段。沿用实际路径；检查 shots、assets、prompts、draft 需按[编译规范](video-production.md)使用根目录标准文件名。正式提示词与当前输入重新编译比对。仅登记的其他文件只查存在、大小和摘要。
- notes 写已确定风格、未决问题、当前授权批次、预算边界、返修理由及复现命令。不要写密码或客户敏感信息。备注不改变审核状态；影响成品的变更应进入相应源文件。
- 每轮改稿先保留旧稿，再按[手册版本规范](pdf-delivery-standard.md)递增版本，更新对应文件名。工具记录摘要，不自动备份源文件。已打包的版本不能覆盖。

## 审核与交接

```bash
python3 core/scripts/project.py 项目目录 review script checked "逐句对照原稿，L01 至 L08 已核对，待用户审阅"
python3 core/scripts/project.py 项目目录 status > 交接-v1.0.md
```

review 只登记已经发生的事实。checked 为实际自检；收到明确确认才用 approve，登记用户原话、范围、日期及版本；收到返修意见用 revise，注明具体场次和修改要求。不得把自动通过、部分确认或沉默记为整阶段批准。图片逐张意见先写资产清单，项目阶段意见不能替代逐图批准。未齐备阶段的反馈先写 notes 和对应资产记录。审核日志逐条追加，不代表授权调用模型或发送文件。

报告以磁盘现状重算。待审核、已自检、需返修、改后待复核、等待上游、未就绪均不可作为已批准交付。上游内容改变会影响依赖阶段；仅有备注变化不触发重审。若资产阶段提示改后待复核，逐图比对母版和衍生图，确认后再更新记录。交接时附上[报告示例](../templates/handoff-example.md)所示的未完成项、原因、下一步和文件位置；保存报告时用新文件名。

## 本地打包

实际打开交付稿核对排版、占位、隐私、真实嵌图和版本。外发用文档在工程副本中清理内部信息，保留原件。完整手册另跑 SOP 和 PDF 校验。审阅通过后运行：

```bash
python3 core/scripts/project.py 项目目录 pack
```

仅将 deliver 明列且已登记的成品放进 delivery-vX.Y.zip，回读 ZIP 目录和完整性。源工程、审核日志、客户问答和本机路径清单留在内部。文本路径筛查不能替代人工审读，尤其是 PDF、Word、嵌图和媒体。打包成功仅说明本地归档完成。单独报告可编辑文件、检查范围、未完成项和确实发生的外发或发布动作。

## 默认交付模式：A4 图文画册 PDF 三件套

完整项目、客户提案、每轮改稿确认与锁稿入画布前，**默认交付 A4 图文画册 PDF 三件套**（外发 `.pdf` + 离线内联 `.html` + 可复制 `.md` + `--contact-sheet` 整本缩略验收图），详见 [A4 PDF 交付规范](pdf-delivery-standard.md)：

```bash
# 1. 初始化项目手册 JSON（--pack 支持 general | biography | leadgen | gala，默认 general）
python3 core/scripts/export_pdf_bible.py init --pack general \
  --title "<片名>" --org "<客户或项目方>" --theme editorial-warm \
  --version v1.0 --target-duration 60 --out project-bible.json

# 2. 校验时长闭合、客户问答页与台词全文覆盖，并导出三件套 + 缩略验收图
python3 core/scripts/export_pdf_bible.py build project-bible.json \
  --speech-ledger speech-ledger.json \
  --out-pdf "<片名>_完整剧本与分镜脚本_v1.0.pdf" \
  --out-html "05_制作资料/<片名>_完整剧本与分镜脚本_v1.0.html" \
  --out-md "05_制作资料/<片名>_完整剧本与分镜脚本_v1.0.md" \
  --contact-sheet "/tmp/<片名>_v1.0_contact_sheet.jpg" --cols 4
```

未过审新图/改图不直接进 PDF（留空自动出占位框）；导出后须检查 `--contact-sheet` 缩略图确认无孤页、无芯片折行、无误裁切，并遵循非破坏性迭代（`v1.0 → v2.0 → vFinal`）。

## 轻量备选：通用纯文字手册

仅当剧情、纪实等项目只需要纯文字剧本、导演调度和逐节点提示词（不含嵌图、传记附件或客户问答页）时，可选用以下轻量入口：

```bash
python3 core/scripts/project.py 项目目录 init 片名 --text-manual
# 完成上游文件并取得真实审核确认后
python3 core/scripts/text_manual.py 项目目录
python3 core/scripts/project.py 项目目录 status
```

使用 Chrome 或 Chromium 打印 A4。导出来源为 script.md、director.md 和正式 video-prompts.json 的正文，图片绝对路径字段不写入交付稿。project-bible.json 在此模式是来源和三件套摘要索引，不能作为年会模板输入。若上游正文或交付文件变化，先保留旧版及索引，再更新版本、重新导出和审核。仅工具通过不代表版式、隐私与内容已确认。

复现模拟项目时运行 `python3 -m unittest discover -s core/scripts -p test_project.py -v`。检查 test_manual_roundtrip 是否显示 ok。模拟素材与审核事件只在临时目录使用，不写入真实客户记录。无浏览器时该项跳过。

附件字段与运行方式见[逐条审阅附件](shot-usage.md)。
