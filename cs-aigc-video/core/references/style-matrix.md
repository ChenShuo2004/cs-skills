# 多视觉风格矩阵规范（Visual Style Matrix · S1–S6）

> **命名消歧提示**：本文件的 `S1–S6` 指**全片统一视觉画风矩阵**（`clay-pixar` ~ `warm-ccd`，对应 `gala_prompt_builder.py --style S1..S6`）；单个视频节点的时长与调度档位称为**镜头样式 `S0–S5`**（`4–30s`，见 [magi2-dynamic-nodes.md](magi2-dynamic-nodes.md)）。

不同获客项目可选不同画风，单片按已确认方案执行。未明确要求混合画风时，整片从角色设定图、空景、道具三视图到每个 MAGI-2 视频节点提示词 **100% 锁定同一套材质与光影语言**，严禁“皮克斯人物贴进写实照片背景”或跨幕画风漂移。

所有画风只共用内置模块 **[皮克斯 3D 风格与人物辨识设计](../styles/huichang-pixar/README.md)**（原 `huichang-skill`，锚点图与 `build_prompt.py` 位于 `core/styles/huichang-pixar/`）的人物辨识设计方法，不自动继承其默认皮克斯/毛毡材质或风格锚图：
1. 先定**差异化主剪影**（头身/肩腰/腿长反差，拒绝全员均码身材）；
2. 定 **2–3 个缩略图可辨的标志特征**（发型轮廓、眼镜框型、胡须/眉毛、耳饰或脸型）；
3. 定 **1 个可见性格表情**；
4. **服装设定按题材解耦**：上下双造型（日常工装 + 年会盛装礼服）`3:4 竖版上下双栏三视图`仅适用于企业年会换装项目（`packs/gala` 及年会类 `packs/leadgen`）；通用自定义题材与人物传记题材（`packs/biography`）按需采用单造型三视图或多年代服装锁定，不套用年会双造型。

---

## S1｜电影感细绒毛毡 3D（历史代号 clay-pixar）

仅明确选用时加载。视觉 S1 与空景镜头 S1 分开记录。毛毡描述表面材质，定格抽帧须另行确认。用户当次参考优先于旧锚图。

**角色**

电影感手工毛毡 3D，成人漫画造型，头部适度放大。按本人特征拉开脸宽、下颌、鼻形、肩宽和颈长，保留年龄感。脸部像压实的细密短绒，轮廓逆光处才显极细纤维，鼻尖、耳缘和面颊透暖红。眉弓有厚度，眼睑包住眼球，嘴角轻微不对称。头发成束起伏，卷梢有细丝。服装依款式呈现织物纹理，柔光塑形，避免幼态同脸、粗毛覆盖五官和塑料亮面。

**空景与道具**

电影感手工微缩布景，按物件区分材质：丝绒暗部吸光、缎面褶皱有宽柔亮带、金属边缘有清晰小高光。只表现现场已有物件。主光服从实际光源，保留接触阴影和前中远景层次，避免全场毛绒化。

**视频**

电影感细绒毛毡 3D，成人漫画剪影，短绒哑光面部与成束发卷稳定。视线先行，眉眼、嘴角和肩颈依次响应，群像错拍表演。保持手指接触与道具重量，避免绒毛闪烁、五官漂移和同步摆动。

**英文角色**

Cinematic handcrafted felt 3D, stylized adults with slightly enlarged heads and distinct jaws, noses, necks and shoulders. Preserve age and likeness. Dense matte short nap, tiny rim-lit fibers, warm cheeks, ear rims and nose tips. Sculpted brows, defined lids, asymmetric smiles, grouped curls with fine flyaways. Tailored fabric, soft modeling light. Avoid identical baby faces, shaggy facial fibers and glossy plastic.

### 颁奖群像参考的应用示例

宽幅平视中景，前景下缘少量虚焦红椅背，中景六位成年人错落站立，后景留安静的暖灰舞台与一点琥珀灯光。左侧圆脸宽肩与瘦高长颈形成反差，中间方下颌笑脸与短发闭眼微笑相邻，右侧蓬松卷发与利落盘发收尾。有人侧目看同伴，有人仰头得意，有人低头抿笑。每人一座金色奖杯，握柄或托底，杯沿不遮脸。酒红、午夜蓝、祖母绿丝绒与香槟色亮片分开读，脸部亮度优先，杯上只留零星星芒。

迁移到其他场景时只沿用造型、细绒尺度和材质对比。人数、服装、奖杯、红椅、暖色灯光按剧本确定。检查缩略图能否分人，放大核对眼睑、发际、手指与杯底接触。

---

## S2｜好莱坞黑金商业实拍风（`blackgold-cinema` · 传统实业/大老板排面王牌）

> 年会示例采用商业实拍质感，是否适用取决于本次参考。

- **视频 `【整体设定】` 固定画风句**：
  `好莱坞商业电影实拍质感（ARRI Alexa 电影摄影），真实东亚职场人物面容与自然皮肤纹理，高反差电影布光（暗部层次通透不死黑，高光琥珀香槟暖金）。`
- **角色/场景中文风格锁（生图用）**：
  `画风：写实商业电影人物与空间摄影风格（ARRI Alexa 65 电影镜头质感）——真实自然的东亚职场人物面容与身材比例（拒绝网红锥子脸与过度磨皮硅胶感），清晰自然的皮肤微纹理与发丝光泽，高定服装剪裁挺括（可见羊绒大衣暗纹、丝绒青果领光泽、真丝缎面细节）；电影级立体光影造型，暗部保留丰富细节绝不死黑。`
- **English Style Lock**：
  `Style: High-end live-action commercial cinema photography shot on ARRI Alexa 65, authentic natural East Asian corporate faces and realistic proportions (no over-smoothed influencer look), fine natural skin texture, bespoke tailored luxury garments (cashmere coat, velvet tuxedo lapel, silk velvet gown), rich cinematic chiaroscuro lighting with clean shadow detail and warm champagne gold highlights.`
- **年会上下双造型变装示例（仅企业年会换装项目参考）**：
  - 上排（日常惨淡现实）：冷青白办公室日光灯感（`F01` `#D4DDD3`/`#557578`），微皱商务夹克/格子衬衫/普通针织卫衣 + 蓝色尼龙挂绳空白工牌。
  - 下排（盛典高定大片）：炭黑暗金羊绒大衣 / 午夜黑丝绒礼服西装+黑领结 / 深酒红拼香槟金高定丝绒晚礼服。
- **场景色彩锚点**：开场冷青灰惨白会议室白墙（`F01`）→ 破壁后《了不起的盖茨比》黑金大理石水晶长廊（`P04` `#281C22` × `#DEA45F`）→ 深钴蓝夜空摩天露台金色烟花（`P03` `#17233B` × `#F5D997`）。

---

## S3｜东方国潮神话武侠 3D 风（`guochao-epic` · 国货/餐饮/实体贺岁爆款）

> **定位**：追光动画《长安三万里》×《黑神话》级高精度国风 3D 电影质感。适合餐饮连锁、茶酒国货、国央企、喜欢“江湖侠气/三羊开泰祥瑞”的团队。

- **视频 `【整体设定】` 固定画风句**：
  `东方国潮神话武侠电影级3D动画质感，考究中式审美骨相、非遗织锦刺绣与鎏金甲胄纹理、朱红黑金与流云瑞气电影布光。`
- **角色/场景中文风格锁（生图用）**：
  `画风：东方国潮电影级 3D 动画渲染风格（追光动画高水准国风 3D 质感）——极具东方神韵与辨识度的立体角色造型，温润哑光次表面散射肌肤；极致精细的中式织物与金属微肌理（可见云锦暗纹、苏绣金线、羊脂玉佩、拉丝鎏金护腕与飘逸纱罗层次）；大气磅礴的中式电影布光，暖金祥云体积光与沉稳玄黑朱红暗部交相辉映。`
- **English Style Lock**：
  `Style: High-end Chinese mythological and wuxia 3D feature animation (Light Chaser Animation cinematic quality), distinctive Eastern character proportions and expressive features, warm matte SSS skin; intricate traditional micro-textures (cloud brocade, golden silk embroidery, brushed gilt armor accents, translucent flowing gauze, carved jade); epic Oriental cinematic lighting with warm golden volumetric clouds against deep vermilion and obsidian shadows.`
- **年会上下双造型变装示例（仅企业年会换装项目参考）**：
  - 上排（现代职场装）：保持同款 3D 国风建模五官，穿现代日常办公衬衫/卫衣/西装挂工牌。
  - 下排（国潮盛装/侠客仙班装）：老板穿玄黑鎏金云纹大氅 / 技术穿墨青机巧剑客长衫 / 销售穿绯红锦衣飞鱼华服 / 女高管与设计财务穿流金凤尾马面裙或敦煌织金披帛礼服。
- **场景色彩锚点**：现代灰调办公间 → 画卷撕裂/毛笔挥墨转场 → 云顶鎏金飞檐天宫阙台 / 竹林剑影 / 万家灯火孔明灯盛典舞台。

---

## S4｜硬核科幻星际领航风（`cyber-future` · AI/科技/新能源制造专属）

> **定位**：《流浪地球》× 苹果发布会级硬核工业科幻质感。专攻 AI 公司、软件 SaaS、半导体硬件、新能源车企、高端智造工厂。

- **视频 `【整体设定】` 固定画风句**：
  `IMAX硬核科幻商业大片质感（写实高精度3D CGI），精密工业材质纹理、冷冽星际深蓝与琥珀引擎暖金冷暖对比电影光影。`
- **角色/场景中文风格锁（生图用）**：
  `画风：硬核科幻电影级高精度 3D CGI 渲染风格——干练鲜明的角色轮廓与真实细腻五官，无任何国旗臂章与杂乱字母的极简未来工业设计；清晰可见航空级哑光碳纤维、阳极氧化钛金属、高透防反射球形面罩与发光能量导流线细节；冷峻太空深蓝环境光搭配头盔内暖金面部照明与太阳翼金色边缘逆光。`
- **English Style Lock**：
  `Style: Blockbuster hard sci-fi 3D CGI cinema aesthetic, sharp distinctive character silhouettes and realistic facial sculpts, clean minimalist industrial futuristic costume design (zero flags, zero random text/logos); visible matte carbon fiber, anodized titanium alloy, crystal-clear anti-reflective helmet visor with warm interior face lighting, glowing amber energy conduits against deep cosmic cobalt blue rim light.`
- **年会上下双造型变装示例（仅企业年会换装项目参考）**：
  - 上排（地球研发日常）：极客卫衣/格子衫/白大褂/商务极简黑T + 工牌 + 电脑/芯片晶圆/机械卡尺。
  - 下排（星际领航礼服/太空装甲）：老板穿深空黑金舰长礼服大衣 / 团队穿流线型白金舱外宇航服（高透面罩清晰露正脸与口型）或银黑机甲晚礼服。
- **场景色彩锚点**：深夜亮着代码屏的办公室 → 全息数据流重构转场 → 近地轨道空间站全景舰桥 / 蓝色地球金色日出大气层光弧舞台。

---

## S5｜复古摩登港风贺岁喜剧风（`retro-funk` · 小红书/新消费审美破圈利器）

> **定位**：90 年代《家有喜事》港产贺岁片 × 韦斯·安德森高审美对称复古胶片风。色彩浓郁高级、自带喜剧张力，公域发小红书和抖音极易靠高审美出圈。

- **视频 `【整体设定】` 固定画风句**：
  `复古摩登胶片贺岁喜剧电影质感（35mm柯达胶片颗粒与韦斯·安德森对称美学），浓郁复古红金与祖母绿撞色、戏剧化冷幽默表演与暖调钨丝灯布光。`
- **角色/场景中文风格锁（生图用）**：
  `画风：复古摩登 35mm 胶片贺岁电影美学（融合 90 年代港风摩登与韦斯·安德森高饱和对称构图）——极具戏剧张力的人物造型与复古发型，真实细腻胶片肤质与柔和颗粒感；考究复古服装面料（灯芯绒、粗花呢、丝绒垫肩西装、复古亮片旗袍礼服、琥珀玳瑁眼镜）；温暖浓郁的复古钨丝灯暖黄与丝绒酒红、祖母绿高级撞色。`
- **English Style Lock**：
  `Style: Vintage modern 35mm Kodak film holiday comedy aesthetic blending 90s Hong Kong gala glamour with Wes Anderson symmetrical production design; charismatic expressive characters, subtle authentic film grain, tactile vintage fabrics (corduroy, tweed, padded-shoulder velvet blazer, sequined retro qipao gown, tortoiseshell glasses); rich warm tungsten lighting with saturated crimson, emerald green, and champagne gold palette.`
- **年会上下双造型变装示例（仅企业年会换装项目参考）**：
  - 上排（复古格子间）：90 年代复古卡其工装夹克、条纹衬衫、针织背心、厚框眼镜、大哥大/复古键盘账本。
  - 下排（摩登百乐门/红馆盛装）：复古白西装黑领结、酒红丝绒双排扣礼服、翡翠绿/香槟金港风复古丝绒晚礼服配珍珠耳环。
- **场景色彩锚点**：复古暖绿老式办公室 → 霓虹灯牌闪烁/老式电梯门开合遮挡转场 → 摩登复古金色大剧院歌舞厅。

---

## S6｜暖阳 CCD 漫画写真

代号 `warm-ccd`。参考《第四十个人》B 版。有授权参考片时先看原片，缺片时按下列风格词执行。只复用光影、妆感与镜头语言，人物、职业、服装、场地和时长按新剧本确定。

**人物**　画风：暖阳 CCD 漫画写真。保留本人骨相、年龄与皮肤纹理，眼睛适度圆亮，睫毛分明，鼻梁至两颊透粉。发丝逆光，织物高光柔和，真实摄影中带漫画妆感，避免塑料皮肤和统一大眼脸。

**空景和道具**　画风：暖阳 CCD 漫画写真。近距离广角，前景实物、中景留表演空间、远景清晰有层次。暖斜光投下长影，局部高光轻溢，暗绿衬蜜金，细颗粒、边角极淡彩虹眩光。室内夜景用暖色实景灯延续色彩关系。

**视频**　暖阳 CCD 漫画写真。真实环境中保留人物辨识度，眼神明亮，淡粉腮红。近距离固定广角，窗边斜阳勾出发丝，暗绿阴影与蜜金高光，细颗粒、轻泛光。用视线、停顿和小动作传情。若有手绘银幕，动作匹配后拉远揭示，屏外保持摄影质感。

**可选转场**　原例从桌面双人同框开始，推照片、停笔、抬眼，最后举手比耶。切到银幕内同一人物的手绘近景，发夹方向、衣领、手势一致。镜头拉远露出深青幕布、金色灯光和台下真人侧脸。只有银幕内容转为手绘。纯写真项目可全程保留摄影质感。

**审看**　脸与手势清楚，窗光不过曝五官，背景有细节。按原片风格交付时保留干净画面与原声，文字留给用户输入，不自动叠加字幕、代码特效、音乐或品牌片尾。

---

## 附录：企业年会双造型三视图生图提示词组装公式（适配视觉画风 S1–S6）

> **适用范围声明**：以下「上下双造型（日常工装 + 年会盛装礼服）」三视图结构**仅适用于企业年会换装项目**；通用自定义题材或人物传记题材请按需采用单造型三视图或多年代服装锁定，切勿机械套用双造型。

年会换装项目生成角色母版时，可套用以下 `3:4 双造型三视图` 结构（保证可直接喂入 MAGI-2 多图全能参考按上下半区精准调用）：

```text
请制作一张 3:4 竖版上下双栏角色换装三视图设定稿，背景为无缝柔和暖灰褐影棚纯色背景（#AEA09B），上下两排展示完全相同的同一个角色【角色身份：性别、年龄、主剪影与头身腿比例反差、2–3 个标志特征、发型、五官与性格表情】：

- 上排（从左到右依次为：正面全身、标准 90 度侧面全身、背面全身）：身穿【日常办公装款式、面料肌理、配色、空白工牌与手持/随身职业小道具】，展示日常职场状态，完整双脚入画。
- 下排（从左到右依次为：正面全身、标准 90 度侧面全身、背面全身）：同一角色换穿【年会盛装礼服款式、面料肌理、配色与鞋履配饰】，脸型、五官、发型结构与身体比例与上排 100% 锁定一致，完整双脚入画。
- 上下两排排布整齐，人物之间留白充足、不重叠、不裁切；严禁出现任何文字、姓名、标签、边框、分隔线或水印。

【在此处拼入所选 S1–S6 对应的中文风格锁】
```
