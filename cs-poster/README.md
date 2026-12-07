# CS Poster · 通用海报 Skill

根据文案、素材与参考图设计海报、社媒组图和封面。支持限色印刷、编辑杂志和瑞士网格等设计方向，交付实际图片，并按制作方式保留源文件或生成提示词。

## 安装

在 CS Skills 仓库中按名称安装：

```bash
git clone https://github.com/ChenShuo2004/cs-skills.git
cd cs-skills
node scripts/install-skills.mjs --update cs-poster
node scripts/install-skills.mjs --check cs-poster
```

如果该目录已存在，先检查已有内容，避免覆盖本地修改。设置了 `CODEX_HOME` 时，使用该目录下的 `skills/cs-poster`。其他支持 Skills 的 Agent 可将仓库放到其技能目录，并读取 `SKILL.md`。

## 使用

```text
用 $cs-poster，根据这些文案、素材和参考图做一张 3:4 海报。
必须出现的文字：……
参考图主要参考：配色和构图。
交付 PNG 和可编辑文字源文件。
```

也可以这样调用：

```text
用 $cs-poster，把这篇文章做成 4 张瑞士网格风格的社媒组图。
用 $cs-poster，把这张照片做成蓝橙双色、网点印刷感的活动海报。
用 $cs-poster，把已有海报改为横版和方版，分别重排，保留原文。
```

## 工作方式

1. 识别用途、必须保留的文字、素材身份、尺寸与张数。
2. 根据内容和参考图选择视觉系统与版式。
3. 按需调用图片生成，或用 HTML/CSS、SVG、设计软件精确排版。
4. 查看实际导出图，检查文字、主体、尺寸和手机可读性。
5. 保存 PNG，并按实际制作方式交付源文件或提示词。

缺省输出位置为任务项目下的 `outputs/posters/`。任务生成物不放在 Skill 目录。

## 文件

- [SKILL.md](SKILL.md)：完整执行说明。
- [限色印刷模块](references/limited-ink.md)：墨色分工、网点质感与构图焦点。
- [社媒排版模块](references/social-layout.md)：内容拆页、版式选择与可复现导出契约。
- [参考来源](references/sources.md)：参考仓库、研究提交与适配范围。
- [agents/openai.yaml](agents/openai.yaml)：Codex 界面元数据。

## 依赖与验证状态

这是供 Agent 使用的技能说明，不是独立运行的海报应用。读取说明无需安装 npm 或 Python 依赖。实际制作需要所在环境提供图片生成、设计软件或本地排版与导出能力；本仓库不附带现成渲染器。

已完成 Skill 结构、界面元数据和本地文档链接检查；尚未完成真实海报任务的视觉验证。不能将提示词视为分层源文件，也不能将本地导出视为已发布。

## 参考

- [yanliudesign/mono-color-skill](https://github.com/yanliudesign/mono-color-skill)
- [op7418/guizang-social-card-skill](https://github.com/op7418/guizang-social-card-skill)

本仓库独立整理设计方法，没有内置两个参考仓库的脚本、模板或示例图片。
