# 多角色一致性与跨镜头记忆

记忆保存在项目文件。先读已确认的人物母版、真实姓名或角色称谓、台词账本及最新审核记录。缺少资料时列待核项，不凭名字猜职业、年龄或声音。首次设计给每人选择两处缩略图可辨的差异，群像不要复用同一套脸型和身材。只做文字规划时明确标注拟设定。

## 建档与回放

[《合影》可编辑档案](../templates/character-memory.json)是独立录入模板。把以下命令放在 Skill 根目录执行，项目已有分镜、导演稿、账本和资产清单。示例写到新目录，原件不变。

```bash
demo=$(mktemp -d)
cp core/templates/{shot-plan,asset-manifest,speech-ledger}.json "$demo/"
python3 core/scripts/character_memory.py core/templates --memory core/templates/character-memory.json --out "$demo/video-direction.json"
python3 core/scripts/preflight_video.py "$demo"
python3 core/scripts/compile_video.py "$demo" --draft --out "$demo/video-prompts.json"
```

真实项目把 core/templates 换成源项目目录，--memory 指向本项目角色档案。先回放再输出到新版本。正式读取的是 video-direction.json 内嵌的 character_memory，单独编辑录入模板不会自动改变成稿。已有内嵌档案可直接运行 `python3 core/scripts/character_memory.py 项目目录`。历史项目未启用时仍按原流程执行，不能宣称已做角色回放。

## 谁保持不变，什么可以变

| 层次 | 写法 | 工作要求 |
|---|---|---|
| 本人 | profiles 按 C 资产编号建卡，person 默认同编号，name、identity 为固定称谓和辨识点，aliases 仅收录同一人的其他说法 | 换装母版 C01_work、C01_gala 共用 person C01，固定描述保持相同。不同角色不能互借身份 |
| 初始 | initial 至少有 outfit、voice，可加 position、pose、gaze、emotion、left、right | 声线写语种、音色、语速。台词只从账本取，嘴型和发言时间不靠情绪推断 |
| 入镜 | shots 下按 SH、C 编号写 start，只填与上次不同的字段 | 先继承上次出镜的末态，哪怕隔着空镜或换了节点。切反打应区分物理站位和画面左右，变化写 reason |
| 离镜 | end 只写有变化的字段，普通动作和情绪可自然演进 | 服装、声线、持物变化与跨镜跳变要写 reason，注明具体节拍或剧本证据。换新服装母版时明确 start.outfit |
| 道具 | 左右手以演员自身为准。写 P01:握柄、P01:托底 或 空手 | 仅单人独占物件登记在根层 exclusive_props 数组。交出时一方清空、另一方接手。离场仍记持有，离画前先记交还。共享物件另看接触面和承重 |

## 实际交接

每镜先核对“上次出现 → 本镜进入 → 本镜结束”。《合影》SH01 同伴右肩后撤，SH02 沿用迟疑和未停稳的姿势，B03 才左掌托底。C01 的右手始终握柄。空镜不写入离场人物的外貌或动作，重新出现时再恢复。

回放发现冲突返回 1，结构错误返回 2。预检保留原稿，正式编译阻止未解决的结构化冲突。编译后的 character_history 供接手人逐镜回读，提示词只在每镜第一拍前交代该镜角色起始与落点。变更早期状态后应重跑全片，对照下一次实际登场及受影响的入景图，已有项目检查会比较重新编译结果。

复核导演稿 assets、角色卡、镜头动作和真实参考图是否互相支持。程序不判断 reason 是否合理，不自动理解自由文本中的左右手，不识别成片五官、声纹或手指接触。发现冲突先修对应源字段，不添加虚假理由，也不自动换图或提交视频。
