# 五阶段证据闸门、视觉校验码审片与音画同步验收

`scripts/pack_gate.py` 用于防止制作过程中跳步、盲填审片结论、忽略 HDR 偏色或交付音画不同步的成片。

## 一、五阶段必留证据（`gate/` 目录）

| 阶段 | 必留文件 | 闸门校验内容 |
| --- | --- | --- |
| `1. plan` | `art-direction.json`、`gate/plan.md` | 锁定包装母版（`behind-keyword` / `pip-graph` / `stage-overlay`）与配色处方；明确四轨开头包、兑现点及封面 `≤4` 字分工 |
| `2. cut` | `_work/script.txt`、`public/cut_audio.wav`、`phrase-timeline.json`、`gate/proofread.md` | 词序无错漏；单行字宽 `≤11`、行首无「的了着地得」；响度达标；`proofread.md` 完成首末句核对与同音改字登记 |
| `3. preview` | `gate/user_confirmed_cut.txt` | 必须记录用户对气口预览的真实确认原话（或 `FULL_AUTO: <用户授权全自动原话>`）；拦截第三人称伪造确认与否定词 |
| `4. package` | `gate/storyboard.md`、`gate/qa_sheet.png`、`gate/review.md` | 抽帧联系表叠印随机 4 位视觉校验码；`review.md` 必须填对校验码、覆盖 6 项视觉检查，并为超软阈值的连续静止段引用台词写明留白理由 |
| `5. export` | `gate/user_confirmed_export.txt`、`out/final.mp4` | 用户导出授权核验通过；FFT 互相关音画偏移 `≤ 12ms`；FFmpeg 整片无报错解码 |

## 二、视觉校验码与静止段软阈值审片规则

1. 运行 `pack_gate.py sheet --video out/preview.mp4 --project <工程>`：
   - 按 `≤2 秒` 间隔对全片抽帧拼出 `gate/qa_sheet.png`，并在右上角用零字体依赖的数码管像素块绘制当轮随机 **4 位视觉校验码**（真值存于 `gate/.visual_token.json`）。
2. 实际打开并查看 `gate/qa_sheet.png`，逐格检查以下 6 项并写入 `gate/review.md`：
   - **版式与遮挡**：人后大字是否被头遮挡超过 `18%`、是否撞上片头 `7.5s` 标题；圆窗人脸是否跑偏、连线/胶囊是否压住节点名字；
   - **字号与字宽**：缩放到手机屏宽度时是否清晰，有无生僻字回退成异样字体；
   - **信息密度**：头顶区是否堆字（判断句应下沉到人后或胸下，上方只留真图与短标签），同屏是否超过一处高亮强调色；
   - **动效与静止段**：连续无视觉变化超过软阈值（`behind-keyword` 8 秒、`pip-graph` 7 秒、`stage-overlay` 12 秒）的时段，若属于情绪沉浸或关键长句讲述，必须在 `gate/review.md` 的 `## 静止段说明` 中**引用该段字幕原话**解释为何应当停住（禁止写“节奏需要 / 画面合理”等空话）；否则补充镜头推拉或证据卡；
   - **画质与色彩**：抠像时段与非抠像时段人物肤色明度是否一致（不一致通常是未转 SDR 的 HDR 原片）；
   - **字幕安全**：字幕有无被底部裁切、全角标点是否规范、双语字幕是否与最新中文一一对应。
3. 运行 `pack_gate.py verify-review --project <工程> --mode <模式>`，校验 4 位视觉校验码及上述审查项均合格后，方可请求或执行最终高清导出。

## 三、成片导出音画同步与解码复核

Remotion / Chromium 合成音视频偶发引入 `+30~50ms` 音频延迟。导出成片后必须依次执行：

```bash
# 1) 三窗口 FFT 互相关检测并在超 12ms 时无损平移音轨对齐
python3 "<skill-root>/scripts/pack_gate.py" av-sync --target out/final.mp4 --reference public/cut_audio.wav --fix

# 2) 整条成片完整解码复核（零报错退出）
ffmpeg -v error -i out/final.mp4 -f null -
```

没有实际人耳戴耳机复听切口时，必须在交付报告中如实注明“已完成波形波谷切刀与 FFT 互相关同步，连读切口待人工耳听终审”，不得谎称已完成人耳听审。
