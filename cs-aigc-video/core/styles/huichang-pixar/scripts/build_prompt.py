#!/usr/bin/env python3
"""组装 Huichang 专属皮克斯 3D 风格提示词（支持 sheet / dual / scene 三种模式）。"""

import argparse
import json

STYLE_ZH = (
    "画风：皮克斯 3D 动画风格（Pixar / Illumination 电影级 3D 角色设计）——"
    "夸张鲜明的几何体型剪影比例，有表演力的眉眼与立体雕塑感五官；"
    "高触感真实织物微肌理（清晰可见羊毛呢、粗针织绒感、丝绒光泽、棉麻纹理与哑光皮革细节），"
    "温暖柔和的次表面散射（SSS）哑光肌肤（脸颊、鼻尖与耳廓带自然暖粉血色，拒绝塑料油光），"
    "成簇雕塑块面感发丝；柔和均匀的三点式影棚布光与温润边缘轮廓光，脚下带轻微柔和接触投影。"
)

STYLE_EN = (
    "Style: High-end Pixar and Illumination feature-film 3D character design, "
    "stylized appealing silhouette proportions, expressive eyes with deliberate shape design and sculpted facial features; "
    "tactile fabric micro-textures (visible wool felt, ribbed knitwear, velvet sheen, woven cloth, matte stitched leather), "
    "warm matte skin with soft subsurface scattering and natural rosy blush on cheeks, nose, and ears (zero plastic shine); "
    "chunky sculpted hair locks with fine strand grooves; even diffused three-point studio lighting with warm rim light "
    "and subtle floor contact shadows."
)


CHARACTER_RULE_ZH = (
    "人物设计优先于材质：对每个新角色确定一个主剪影与头身/躯干/腿比例反差，"
    "两到三个具体标志特征（眉、鼻、耳、发型、脸型或配饰的形状/大小/位置），"
    "以及一个通过眉眼嘴动作体现的性格表情，并清楚呈现在成图中。"
    "已有角色沿用已确认的造型与身份，跨视角、换装和场景保持一致；"
    "多人分别设计，不给所有角色套同一五官或体型；无人物画面不添加人物。"
    "保持动画雕塑体块与简化皮肤，避免用写实毛孔和密集发丝代替角色设计。"
)


def add_character_features(result: dict, features: str) -> dict:
    block = CHARACTER_RULE_ZH
    if features.strip():
        block += "\n本次固定人物特征：" + features.strip()
    result["prompt_zh"] += "\n\n" + block
    result["character_features"] = features.strip()
    return result


def build_sheet_prompt(desc: str) -> dict:
    zh = f"""请为【{desc}】制作一张专业角色设定图。

画面采用横向排版，纯白或浅灰背景，布局清晰整洁：

- 左侧约占画面 40%：角色头部与肩部的大尺寸肖像，正面看向镜头，清楚展示五官、发型和表情。
- 右侧约占画面 60%：同一角色的三视图，按从左到右依次排列：正面全身、侧面全身、背面全身。
- 三视图人物站立自然，双脚完整入画，姿势中性放松，手臂自然下垂，不遮挡服装结构。
- 肖像与三视图必须是同一个角色：脸型、五官、发型、体型、服装、配饰、颜色和材质完全一致。
- 右侧每排严格三列等宽等高，同排头顶与脚底对齐。正面0°，纯侧90°鼻尖朝画面左，背面180°不回头，头肩胯足同向。固定平视正交机位与中性站姿，禁止斜视角、镜像凑数、配饰换边。侧面为标准 90 度侧身，背面完整展示后脑、服装背部和配饰位置。
- 角色比例准确，轮廓清楚，服装结构和材质细节可辨认，光线均匀，采用专业角色设计稿与动画制作设定图风格。
- 画面留白充足，人物之间不重叠、不裁切，不添加其他人物、道具、装饰或复杂背景。
- 不要文字、标题、标签、水印、边框或分隔线。

{STYLE_ZH}"""
    return {"mode": "sheet", "aspect_ratio": "16:9", "prompt_zh": zh, "style_en": STYLE_EN}


def build_dual_prompt(desc: str, second_outfit: str) -> dict:
    zh = f"""请为【{desc}】制作一张 3:4 竖版上下双栏角色换装三视图设定稿，背景为无缝柔和暖灰褐影棚背景（#AEA09B）：

- 上排（从左到右：正面全身、侧面全身、背面全身）：展示角色日常/初始造型，完整双脚入画。
- 下排（从左到右：正面全身、侧面全身、背面全身）：同一角色换穿【{second_outfit}】，脸型、五官、发型与体型比例与上排 100% 一致。
- 每排严格三列等宽等高，同排头顶与脚底对齐。正面0°，纯侧90°鼻尖朝画面左，背面180°不回头，头肩胯足同向。固定平视正交机位与中性站姿，禁止斜视角、镜像凑数、配饰换边。
- 不要文字、标题、标签、水印或多余装饰。

{STYLE_ZH}"""
    return {"mode": "dual", "aspect_ratio": "3:4", "prompt_zh": zh, "style_en": STYLE_EN}


def build_scene_prompt(desc: str, aspect: str) -> dict:
    zh = f"""{desc}

不要任何文字、水印或边框。

{STYLE_ZH}"""
    return {"mode": "scene", "aspect_ratio": aspect, "prompt_zh": zh, "style_en": STYLE_EN}


def main() -> None:
    parser = argparse.ArgumentParser(description="生成锁定皮克斯风格的生图提示词")
    parser.add_argument("description", help="角色描述或画面描述")
    parser.add_argument("--mode", choices=["sheet", "dual", "scene"], default="sheet", help="出图模式（默认 sheet 横版设定图）")
    parser.add_argument("--second-outfit", default="隆重得体的晚宴礼服造型", help="dual 模式的下排第二套服装")
    parser.add_argument("--aspect", default="16:9", help="scene 模式的画幅比例")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--character-features", default="", help="固定人物记忆点：主剪影、2–3 个标志特征与性格表情；已有角色填其既定特征")
    args = parser.parse_args()

    if args.mode == "sheet":
        result = build_sheet_prompt(args.description)
    elif args.mode == "dual":
        result = build_dual_prompt(args.description, args.second_outfit)
    else:
        result = build_scene_prompt(args.description, args.aspect)

    result = add_character_features(result, args.character_features)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["prompt_zh"])


if __name__ == "__main__":
    main()
