# 导演手册与逐轮交付

从 Skill 根目录运行。Python 3.9+、Chrome 和 Pillow 用于印刷与缩图，整本缩略图使用 macOS Swift。示例使用模板内的虚构项目，不能当作真实签认。

```bash
python3 core/scripts/export_pdf_bible.py director core/templates --draft --out 预览/v01 --contact-sheets
python3 core/scripts/blocking_map.py phases core/templates --out 调度/v01
python3 -m unittest discover -s core/scripts
```

## 输入与归档

新项目保留原有四份制作数据，另复制 [delivery.json](../templates/delivery.json) 到项目目录，清除示例轮次、文案及节点。将命令中的 core/templates 换成项目目录。director 输出包括内部资料，绝不整目录发给客户。导出新版本用新目录。旧版 project-bible 仍走 build，旧附件 clips 仅由 shot_review.py 回读，不再维护双份时码。

| 唯一来源 | 填写内容 |
|---|---|
| shot-plan.json | 直切成片秒数、节点、镜号、台词号、资产、in/out 接戏。每次切镜或独立关键姿态建一格，不要求实际切断连续动作。人物画面用 SH 编号，未选作视频参考的格加 board=true，重新生成清单时保留已有审批。纯空景沿用 S。 |
| video-direction.json | 按节点写片内秒、镜号、表演、运镜、声点及后期。节点 ID 与其他输入完全一致。 |
| speech-ledger.json | 原稿全文、说话人、分段与片内时码。缺句或重叠先修订，不能靠缩短台词过关。 |
| asset-manifest.json | 绝对路径、版本、上游、审图记录。D 的 file 为审阅图，video_ref_file 为独立模型参考图。 |
| delivery.json | 项目标题、创意、订单条款、阶段确认、展示许可、调度分段、单条审片及逐轮反馈。 |

## 操作顺序

1. 确认订单、风格、台词和人物事实。每次签认追加 confirmations 记录，字段 stage、version、date、by、quote。A 需求，B 剧本，C 美术，D 静态分镜与走位，P 动态预演，E 成片。D、P 独立取证。每次阶段或轮次确认后按当前版本执行导出，早期缺少五份输入时按 PDF 规范单独导出该阶段确认书，不编造后续数据。未签认不视为同意。疑点沿用 client_qa 和原有需求页。
2. 将每条视频的 title、level、maps 写入 nodes。L1 微动按需，L2 平移、L3 转角纵深至少一图，L4 交叉群像至少两阶段。多镜、明确 move、超过 20 秒或 requires_map 也必须有图。每阶段 id 对应 D 资产和 maps/D编号.json，end 为递增的片内结束秒，note 说明方向、停顿、视线及机位。各阶段沿用同一俯瞰底图。参考 [D01](../templates/maps/D01.json)。phases 一次输出每阶段两套 SVG 与 PNG。未审地图不嵌入。
3. 逐张展示并取得真实确认。草案输出的 检查与影响.json 中 signatures 为素材版本和内容指纹。仅在核对已审文件一致后把相应值记入资产 approval_hash，保留 approved、review_note、source_versions。每次改图升版，复查所有下游，不能自动重签。public_assets 只列允许客户看到的已审图片编号。文字中的创意、场景、人物描述、动作、台词和声音也会出现在客户册，内部备注放 owner、evidence 或 sample.review。
4. 执行 director，用 --draft 可导出缺图草案。去掉该参数时执行正式素材与提示词检查，仍须人工验收。检查与影响.json 的 impact、affected_shots 分别列受影响视频与分镜。内部提示词.json 保留精确原文与实际挂载顺序。图册嵌入压缩预览，原始全彩无字图单独归档。
5. 单条实际视频回填节点 sample，字段 file（项目相对路径）、version、sha256、signature（制作时检查报告 nodes 下对应值）、review（逐条观看结论）。原片或制作输入改变则提醒重审。完整成片按 film-review.md 取证，delivery.review 填 review/vXX/review.json。没有成片可以出制作手册，不可称作完成审片。
6. 每轮 rounds 追加 id、stage、source 及 items，保留历史版本。每项 id 唯一，target 用资产、分镜或节点编号，request 保留客户原话，change 写处理方案，owner 写责任人。type 可用制作错误、常规调整、已确认资产返工、重大需求变更。state 按待确认、已确认范围、修改中、内部复核、客户复审、已关闭记录。已关闭需 evidence。before、after 可填独立的已审对照资产编号，双方展示均需许可。不要覆盖历史图片。每轮单独导出确认单及可复制回复，费用、次数、工期遵从订单。
7. 如需接入 project.json，增加 check 为 director 的阶段，files 包含上表五份文件和需要核验的版本产物，depends 引用已登记阶段。核对 PDF 总览与实际页面后，按订单分别交付，归档原始工程、已审图、签认与送达证据。
