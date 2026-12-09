# Oh My Cover Design 来源与适配记录

- 核对日期：2026-12-09。
- 来源项目：[hongfamonvAI/oh-my-cover-design](https://github.com/hongfamonvAI/oh-my-cover-design)。
- 研究提交：`cad6123f55ce7834ce13902c5aa207698f89eec0`。
- 已读取：[SKILL.md](https://github.com/hongfamonvAI/oh-my-cover-design/blob/cad6123f55ce7834ce13902c5aa207698f89eec0/SKILL.md)、[README.md](https://github.com/hongfamonvAI/oh-my-cover-design/blob/cad6123f55ce7834ce13902c5aa207698f89eec0/README.md)。
- 上游 Skill 内部名称为 `cover-design-open`；README 安装示例仍引用 `feitangyuan/oh-my-cover-design`。本次以实际读取的上述仓库与提交定位，未混用其他衍生版本。

## 吸收的设计方法

10 种构图的适用情境；人物姿势与道具互动的具体描述；前中后景与遮挡；身份图、风格图和产品素材的角色区分；封面短标题、字形与背景协同设计。

`cover-design.md` 为按当前宣传制作流程独立整理的决策模块，未复制上游完整提示词模板、示例图片或其他实现。保留原项目名称、来源和版本以便追溯；上游 README 标注 MIT。若未来直接分发上游原文件或资产，应另核实对应文件的许可声明并随附要求的版权及许可信息，本记录不代表样例图片获得再分发许可。

## 为本流程作出的调整

- 用户已给明确参考就直接使用，不继承强制逐一进行八轮提问。
- 不把第一张图固定当成人脸，按实际工具输入顺序映射参考角色。
- 真人为可选项；支持无人像、产品主体和用户指定的多人物设定。
- 构图是候选，当前画风与比例优先；不一律使用渐变、大字遮挡或光效。
- 封面短标题与发布标题分开，继续完成真实图片、发布正文、标签与本地交付。
- 不新增生图服务、订阅或模型依赖，不自动公开发布。
