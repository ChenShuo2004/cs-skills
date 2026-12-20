# 视频提示词工作台

多人或跨镜项目按[角色记忆工作台](character-memory.md)复用同一人档案，核对入镜状态、台词归属和离镜状态。

只编译文字和本地引用清单。写提示词、素材审核、导入画布、提交视频是不同操作。不得调用生成服务。只提供文字时先写可读草稿，列缺项，不虚构文件或审核记录。

## 先把表演写清楚

1. 每个节点只保留一个主要变化。先写观众要看到的结果，再倒推可见的起因和反应。例：奖杯停在胸前 → 同伴先看杯再抬眼 → 左手托底，原持杯人不松手。别用“温情感人、电影感运镜”替代具体表演。
2. 区分机位变化和演员动作。写景别、视点、启动信号、方向与停点。镜头内换节拍沿用同一 SH，真正切镜才换 SH。跨节点沿用已记录的视线、重心、持物手、光向和余音，不把参考图当起止帧。
3. 场景和角色写本节点真正看见的内容。每张图只说明用途与允许变化，双造型标明采用半区。地图只约束走位，连环格先裁切。核对图序、实际图像与描述。多镜、长于 20 秒或复杂走位需地图，后者显式设 requires_map 为 true。
4. 用试读或[语速估算](magi2-dynamic-nodes.md)预留停顿、反应与拟音。超时沿话轮或动作落点拆分，原句按字切入 parts，不重复开头。对白、旁白错开，其他角色自然倾听。音乐让位给人声，写明声源与出入点。
5. 每段先列本镜最可能发生的错误与正确动作，再写通用限制。所有排除项放正文【限制】。只改发生问题的字段，回读相邻镜和引用图。逐节点展示可复制正文，另列挂图顺序、待补素材与待人工复核项。

## 本地编译

在 Skill 根目录运行以下示例。实际项目把 core/templates 换成项目输入目录，输出文件需使用新版本名。

```bash
python3 core/scripts/compile_video.py core/templates --draft
python3 core/scripts/compile_video.py 项目目录 --out 视频提示词-v1.json
```

- [shot-plan.json](../templates/shot-plan.json) 使用全片绝对秒。跨镜台词在所有覆盖镜头 lines 中标相同编号，每段只播一次。
- [asset-manifest.json](../templates/asset-manifest.json) 遵循[图片资产工作台](asset-production.md)。草稿可使用 planned 清单，refImages 始终为空。正式编译需全部依赖通过记录检查，使用本地绝对路径，地图只取独立视频版。
- [video-direction.json](../templates/video-direction.json) 写已选画幅、风格、资产用途与逐节点调度。timeline 从节点 0 秒开始逐段写 end，时间连续，末段抵达节点时长。大于 20 秒至少四段。多节点分别从零计时。
- [speech-ledger.json](../templates/speech-ledger.json) 独立来自原稿。dialogue 增填 character 对应 C 编号；narration 的 speaker 为旁白。parts 使用节点局部秒。全片无人声保留 script_version 与空 lines。

该 JSON 是本地创作交接文件。年会长版 Markdown 手册另按[手册模板](../templates/magi2-node-prompt.md)填写并走 SOP 校验。程序不检查图像内容、人物实际音色、试读时长、艺术质量或服务端兼容性。检查通过仍需人工复核。

## 导演字段与时码

旧稿仍可只用 camera、action 和 sound。新稿按需添加以下字段，完整示例见[《合影》导演稿](../templates/video-direction.json)和[编译结果](../templates/video-draft.md)。

| 位置 | 字段 | 写法 |
|---|---|---|
| timeline 每拍 | move | trigger 写触发事件，path 写方向、速度和构图，stop 写停机信号。不动就省略 |
| timeline 每拍 | acting | 用本镜 C 编号映射可见反应。action 只写共同动作，不重复对白 |
| 新 SH 第一拍 | transition | from 为前一 SH 编号，cue 写切法及两侧匹配点。同一 SH 内的节拍变化不能切 |
| 节点 | audio_events | 数组，每项 layer 取 ambience、foley、effect、music 或 pause，start/end 为节点局部秒，cue 写声源和变化。配乐覆盖人声时自动补让位指令 |
| 节点 | edit | 后期执行说明，使用全片时间。单独保存在节点 JSON 和通用文字手册，不混入 prompt |

正式编译前执行[风险预检与修复](video-stability.md)。先查声画矛盾，例如 sound 写无配乐却安排 music，或 camera 写锁机却又要求移动。程序检查结构、引用、时码和部分明确的中文冲突，仍须逐镜审读。跨镜音桥用同一音源。仅当动作与节奏需要时才增加镜头或声效。
