# 动态分镜预演

沿用[导演手册五份输入](shot-usage.md)。需要 Python、Pillow、FFmpeg、ffprobe 和中文字体。以下命令在 Skill 根目录运行，项目目录替换为真实路径。每次使用新版本目录。

1. 每条视频先看多格构图。可先按授权出多格草图，使用 blocking_map.py split-grid 分离单格，再登记为 generated 或 self_checked。也可用已有候选分镜自动拼版。一次最多六格，超过自动分页。多格图只供审稿，禁止作为视频参考图。
2. 构图通过后制作独立高清无字图。复杂调度沿用已审空间和人物母版逐格生成。逐张确认后记录 review_note、approval_hash 和上游版本。未经批准的图片只可在内部 grid 看。
3. internal 按 shot-plan 的全片时间直切，按 speech-ledger 的片内时间显示说话人与原文。每条首帧从零开始计入全片，边界四舍五入到最近一帧，结束帧不含在本镜内。保留原比例，静帧按真实节奏停留，不模拟人物运动，不添加配音或音乐。检查说话时长、情绪停顿、角色出场、视线与动作衔接。实际口型与表演留待样片回看。
4. client 仅输出带预演标识的 MP4，所有使用的画面都需在 delivery.json 的 public_assets 中。对白会显示给客户，先确认文字可外发。客户文件夹不含内部图表、模型、风险和提示词。不自动发送。
5. 将客户对本版预演的确认记录在 delivery.json 的 P 阶段（D 仅记录静态分镜，旧记录须核对原话，不自动转签），保留版本、日期、确认人和原话。修改镜头、素材、时码或对白后，重新导出新版本并重审受影响内容。预演不能代替成片取证或视频生产授权。

```bash
python3 core/scripts/animatic.py 项目 --mode grid --out 项目/预演/v01/构图
python3 core/scripts/animatic.py 项目 --mode internal --out 项目/预演/v01/内部
python3 core/scripts/animatic.py 项目 --mode client --out 项目/预演/v01/客户
```

仅排节奏时可用 --mode draft。缺图或签核失效一律显示文字占位，不能代替真实分镜确认。示例命令如下。

```bash
python3 core/scripts/animatic.py core/templates --mode draft --out 预演测试/v01
```
