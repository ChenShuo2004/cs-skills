# Huichang Skill 提示词模板库

所有模板已内置**专属皮克斯 3D 风格锁**。

含人物的提示词必须额外写入已确定的【主剪影与比例反差】【2–3 个具体标志特征】【性格表情】；先按 `pixar-style-dna.md` 第 6 节补齐，不能原样发送占位符。已有角色沿用固定特征，所有视角、换装及场景保持一致。造型与表演优先于写实细节。使用时只需替换 `【...】` 内的角色或画面变量。

---

## 模板 1：标准专业角色设定图（默认 · 16:9 横版 · 左40%肖像 + 右60%三视图）

### 中文完整版（直接生图可用）

```text
请为【角色描述：性别、年龄、主剪影与比例反差、标志特征、性格表情、发型、脸部特征、服装款式与面料、配色、身份或气质】制作一张专业角色设定图。

画面采用横向排版（16:9），纯白或浅暖灰无接缝背景，布局清晰整洁：

- 左侧约占画面 40%：角色头部与肩部的大尺寸肖像，正面看向镜头，清楚展示五官、发型和表情。
- 右侧约占画面 60%：同一角色的三视图，按从左到右依次排列：正面全身、侧面全身、背面全身。
- 三视图人物站立自然，双脚完整入画，姿势中性放松，手臂自然下垂，不遮挡服装结构。
- 肖像与三视图必须是同一个角色：脸型、五官、发型、体型、服装、配饰、颜色和材质完全一致。
- 三视图严格表现对应角度；侧面为标准 90 度侧身，背面完整展示后脑、服装背部和配饰位置。
- 角色比例准确，轮廓清楚，服装结构和材质细节可辨认，光线均匀，采用专业角色设计稿与动画制作设定图风格。
- 画面留白充足，人物之间不重叠、不裁切，不添加其他人物、道具、装饰或复杂背景。
- 不要文字、标题、标签、水印、边框或分隔线。

画风：皮克斯 3D 动画风格（Pixar / Illumination 电影级 3D 角色设计）——夸张鲜明的几何体型剪影比例，有表演力的眉眼与立体雕塑感五官；高触感真实织物微肌理（清晰可见羊毛呢、粗针织绒感、棉麻纹理与哑光皮革细节），温暖柔和的次表面散射（SSS）哑光肌肤（脸颊、鼻尖与耳廓带自然暖粉血色，无塑料油光），成簇雕塑块面感发丝；柔和均匀的三点式影棚布光与温润边缘轮廓光，脚下带轻微柔和接触投影。
```

### 英文高精度版（适合 GPT-Image / Imagen / Midjourney `--ar 16:9`）

```text
A professional horizontal 16:9 3D character model sheet for [CHARACTER: gender, age, distinct body silhouette and proportion contrast, 2–3 concrete signature features, personality expressed through brows/eyes/mouth, hairstyle, facial features, outfit with specific fabric materials, color palette, role/personality], set against a clean seamless pure off-white or light warm grey studio background (#F4F3F0) with generous whitespace:

- Left 40% of canvas: Large head-and-shoulders bust portrait facing directly toward the camera, clearly showcasing facial features, hairstyle, expression, and collar details.
- Right 60% of canvas: Full-body 3-view turnaround of the exact same character arranged left to right: front view, strict 90-degree side profile view, and back view.
- Neutral relaxed standing pose in all 3 full-body views, arms hanging naturally at sides without blocking clothing structure, both feet fully visible in frame.
- 100% identity consistency between portrait and all turnaround views: identical face shape, features, hair sculpt, body proportions, garments, accessories, colors, and textures.
- No overlapping, no cropping, no extra props, no text, no labels, no titles, no watermarks, no borders, and no divider lines.

Style: High-end Pixar and Illumination feature-film 3D character design, stylized appealing proportions, expressive eyes and sculpted facial features; tactile fabric micro-textures (visible wool felt, knitwear weave, woven cloth, matte leather), warm matte skin with soft subsurface scattering and natural rosy blush on cheeks, nose, and ears (no plastic shine); chunky sculpted hair locks with fine strand grooves; even diffused three-point studio lighting with soft rim light and subtle floor contact shadows.
```

---

## 模板 2：双装换装对比设定图（3:4 竖版 · 上下双栏日常装 vs 盛装）

```text
请制作一张 3:4 竖版上下双栏角色换装三视图设定稿，背景为无缝柔和暖灰褐影棚背景（#AEA09B），上下两排展示完全相同的同一个角色【角色核心身份：性别、年龄、主剪影与比例反差、2–3 个标志特征、发型、五官与性格表情】：

- 上排（从左到右：正面全身、侧面全身、背面全身）：身穿【日常/职场服装、材质、配色与随身小配饰】。
- 下排（从左到右：正面全身、侧面全身、背面全身）：同一角色换穿【晚宴礼服/盛装第二套造型、材质、配色与鞋履配饰】，脸型、五官、发型雕塑结构与身体比例与上排 100% 一致。
- 全身完整入画，双脚清晰着地带柔和接触投影，不要任何文字、标签或水印。

画风：皮克斯 3D 动画风格（Pixar / Illumination 电影级 3D 角色设计），夸张鲜明的体型剪影，高触感毛呢/针织/丝绒/珠片真实微肌理，温暖次表面散射哑光肌肤，成簇雕塑感发丝，柔和三点影棚轮廓光。
```

---

## 模板 3：通用皮克斯风格画面（单人立绘 / 场景叙事 / 海报分镜）

```text
【画面主体与动作：角色既定剪影与标志特征、服装材质配色、性格表情、正在做的动作】+【环境与构图：景别、镜头角度、环境道具与氛围光影】。不要文字与水印。

画风：皮克斯 3D 动画电影静帧风格（Pixar / Illumination feature animation still）——鲜明生动的角色剪影比例与传神微表情，高触感微缩织物与环境材质肌理（羊毛呢、针织纤维、木纹、哑光金属），温暖次表面散射（SSS）哑光肌肤（鼻尖脸颊自然血色，拒绝塑料油光），成簇雕塑块面感发丝，电影级景深与柔和温暖的体积轮廓光，色彩温润高级。
```
