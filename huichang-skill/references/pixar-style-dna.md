# 专属皮克斯风格 DNA（Huichang Pixar 3D Tactile Style）

本风格提炼自 6 组核心基准样本（见 `../assets/style-anchor-grid.jpg`），核心区分点在于**“大胆的几何体型剪影 + 可触摸的真实微缩织物肌理 + 温暖哑光次表面散射肌肤”**，彻底区别于普通廉价塑料感 3D 卡通。

## 1. 角色比例与几何剪影（Silhouette & Proportions）

- **拒绝平庸均码身材**：每个角色必须具备一眼可辨的几何轮廓张力（头身比随角色设计选择；可用约 `1:3.5` 至 `1:6`，不设统一比例）：
  - 梨形温厚体型（上窄下宽、圆润亲和）
  - 竹竿瘦高体型（小躯干、超细长腿占身高 60%+、大头大耳）
  - 矮胖敦实体型（宽胸腹、短腿、大圆下巴）
  - 纤细修长体型（高腰线、蓬松大轮廓发型平衡头重）
  - 倒三角型男体型（宽肩、夸张方下巴、修长双腿）
- **五官雕塑感**：灵动放大的双眼与清晰立体眼睑，圆润鼻头或性格鲜明的高鼻梁，嘴角弧度生动，耳廓结构饱满。

## 2. 材质与触感微肌理（Tactile Micro-Textures · 核心灵魂）

- **服装面料必须可见纤维肌理**：
  - 针织/毛衣：清晰可见罗纹针脚、粗棒麻花编织绒感（ribbed knit, chunky cable-knit wool）
  - 西装/裙装：羊毛呢、法兰绒、人字纹、细条纹织物颗粒感（brushed wool felt, tweed, pinstripe）
  - 礼服/配饰：压纹丝绒光泽过渡、缎面翻领、手工串珠流苏、金属搭扣与皮革鞋头柔和反光（crushed velvet, satin lapel, beaded fringe, matte leather with soft specular toe）
- **皮肤质感（Subsurface Scattering）**：
  - 温暖哑光桃米色/小麦色肌肤，带有细腻次表面散射透光感；脸颊、鼻尖、耳廓、指关节有自然暖粉血色或轻微雀斑；**严禁油腻高光与硅胶塑料感**。
- **发型质感（Sculpted Hair）**：
  - 成簇雕塑感块面卷发/短发（chunky sculpted clay-like locks），大块面中带有顺滑发丝凹槽与柔和各向异性哑光光泽，既非凌乱写实毛发，也非死板色块头盔。

## 3. 灯光与色彩体系（Studio Lighting & Palette）

- **影棚三点柔和布光**：正面大面积暖调柔光箱主光 + 柔和漫反射补光 + 清晰勾勒发丝与肩线的暖白边缘轮廓光（soft rim light），脚底带自然柔和接触投影（contact shadow）。
- **色彩克制高级**：偏爱低饱和大地色与浓郁宝石色（燕麦白、驼色、炭灰、深咖、芥末黄、祖母绿丝绒、酒红羊毛、藏青、香槟金），拒绝刺眼荧光色。

## 4. 固定风格注入词块（Style Lock Tokens）

- **中文风格锁**：
  > 画风：皮克斯 3D 动画风格（Pixar / Illumination 电影级 3D 角色设计）——夸张鲜明的几何体型剪影比例，灵动大眼与立体雕塑感五官；高触感真实织物微肌理（清晰可见羊毛呢、粗针织绒感、丝绒光泽与皮革纹理），温暖柔和的次表面散射（SSS）哑光肌肤（鼻尖、耳廓与脸颊带自然暖色血色，拒绝油腻塑料感），成簇雕塑块面感发丝；柔和均匀的三点式影棚布光与温润边缘轮廓光，高级克制暖调配色。

- **英文风格锁（English Style Lock）**：
  > Style: High-end Pixar and Illumination feature-film 3D character design, stylized appealing silhouette proportions, expressive oversized eyes and sculpted facial features; tactile miniature-craft fabric micro-textures (visible fuzzy wool felt, ribbed knitwear, velvet sheen, woven tweed, matte stitched leather), warm matte peach skin with soft subsurface scattering and subtle rosy blush on cheeks, nose, and ears (zero plastic shine); chunky sculpted hair locks with fine strand grooves; soft diffused studio three-point lighting with warm rim light and grounded floor contact shadows, rich harmonious muted color palette.

## 5. 负面规避项（Negative Constraints）

- 禁止：廉价塑料反光（glossy plastic skin）、恐怖谷写实毛孔、2D 扁平赛璐璐、日系二次元尖下巴、水墨/像素风漂移、杂乱文字水印、边框分割线、截断脚部。


## 6. 人物记忆点与风格优先级

**造型剪影 → 五官形状 → 性格表演 → 材质与灯光**。写出 Pixar 关键词并不能代替人物设计；微肌理不可把脸和头发推向写实摄影。

每个新角色先补齐以下特征表，并把具体内容而非空占位符传入生图：

```text
角色身份与性格：
主剪影与比例反差：
标志特征（2–3 个，具体形状/大小/位置）：
性格表情（可见的眉眼嘴动作）：
固定服装与配色：
跨视角/换装/分镜需锁定的特征：
```

用一个主形状配少量次要特征，不必把所有五官都放大。眼睛可以是明亮大眼，也可以是有表演力的半月笑眼；头发以大块雕塑形状为主，少量凹槽辅助，避免密集写真发丝。皮肤保持简化体块、暖色 SSS 与少量设计性皱纹，不追求摄影级毛孔。职业道具和服饰帮助识别身份，不能代替个人特征。

### 医院院长案例（本次风格迭代方向）

- 身份性格：约 60 岁中国男性院长，认真讲规矩，也愿意耐心听人说话。
- 主剪影：上窄下宽的圆腹梨形，短腿与大鞋形成比例反差，约 1:4 头身比。
- 核心记忆点：一撮向上翘的银灰额发；浓厚且一侧略挑的灰眉；圆鼻头与外展大耳朵形成辅助轮廓。
- 表情：圆眼镜低架、半月笑眼、嘴角轻微不对称，表现“看似严厉，实际慈祥”。
- 固定服装：暖白医生外套、藏青针织马甲、浅蓝衬衫与酒红领带。

这些是院长的实例，不是所有人物的固定母版。新角色应选择符合身份的其他剪影、特征和表情；复用已有角色则保留其身份，不重新设计。

### 验收

缩小图片后，仍能读出主剪影和核心特征；侧面鼻形、耳朵和体型，背面发型与体型应与正面对应。若只剩白大褂或职业服装可辨，应增强个人造型。检查成图而非仅检查提示词，不能把规则写入或脚本验证通过称为画风已验收。
