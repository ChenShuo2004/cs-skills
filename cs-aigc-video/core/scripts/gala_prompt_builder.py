#!/usr/bin/env python3
"""CS 年会视频提示词生产工具：建档 gala-pack.json（兼容 huichang-skill 角色记忆点）、定量反推 MAGI-2 动态节点时长，并按 S1-S6 视觉画风编译全套生图与视频节点提示词清单。

零第三方依赖，仅做本地文本与 JSON 编译及闭合校验，绝不调用任何生图/生视频 API。
"""

from __future__ import annotations

import argparse
from prompt_review import review, gate as review_gate
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from config_paths import (
    CONFIG_DIR_LEGACY,
    CONFIG_DIR_PRIMARY,
    VIDEO_MODEL_ENV_VARS,
    find_config_file,
    get_env_value,
)

LOCAL_PREFS_PATH = CONFIG_DIR_PRIMARY / "local-prefs.json"
LEGACY_LOCAL_PREFS_PATH = CONFIG_DIR_LEGACY / "local-prefs.json"
VIDEO_MODEL_ENV = "CS_AIGC_VIDEO_MODEL"
LEGACY_VIDEO_MODEL_ENV = "CS_NH_VIDEO_MODEL"

SUPPORTED_ASPECTS = ["16:9", "9:16", "21:9", "4:3", "3:4", "1:1"]

VIDEO_MODELS: Dict[str, Dict[str, Any]] = {
    "magi-2": {
        "id": "magi-2",
        "label": "MAGI-2",
        "max_ref_images": 10,
        "capability_duration_range": [4, 30],
        "duration_range": [4, 30],
        "resolution": "1080p",
        "fps": 25,
        "aspects": SUPPORTED_ASPECTS,
        "note": (
            "MAGI-2（model: \"magi-2\"）：本机规格 4–30 秒（实战单视频节点推荐 4–30 秒整数秒，按 S0–S5 剧本场景动态设定且 ∑T_i 严格闭合），"
            "原生 1080p（25fps）自带同步音频，支持 16:9 / 9:16 / 21:9 / 4:3 / 3:4 / 1:1；"
            "多图全能参考单节点最多 10 张 refImages，不使用首尾帧模式，无独立负向提示词与尾帧返回，所有排除项直接写入正文【约束】"
        ),
    },
    "seedance-2.0": {
        "id": "seedance-2.0",
        "label": "Seedance 2.0",
        "max_ref_images": 14,
        "capability_duration_range": [4, 15],
        "duration_range": [15, 15],
        "resolution": "1080p",
        "fps": 24,
        "aspects": ["16:9", "9:16", "21:9"],
        "note": "兼容模式 Seedance 2.0：单段标准 15 秒；多角色群像单段可编至 @图1–@图14",
    },
}

SHOT_STYLES: Dict[str, Dict[str, Any]] = {
    "S0": {
        "code": "S0",
        "name": "极速闪切 / 呼吸锚点",
        "min_sec": 4,
        "max_sec": 6,
        "desc": "开场第一秒痛点暴击特写、章节间情绪断口、单句口号定格；单镜单动作 + 1 个标志性音效",
    },
    "S1": {
        "code": "S1",
        "name": "定场空景 / 落版前导",
        "min_sec": 4,
        "max_sec": 8,
        "desc": "城市夜景写字楼亮灯、空工位、宴会厅大门开启、片尾留白构图；纯空景节点严禁挂载人物参考图",
    },
    "S2": {
        "code": "S2",
        "name": "高燃快切蒙太奇",
        "min_sec": 7,
        "max_sec": 14,
        "desc": "公域强 Hook 连击、多部门冲刺群像、多宫格变装、举杯欢呼卡点；内含 3–4 个 2–3.5s 紧凑子镜头",
    },
    "S3": {
        "code": "S3",
        "name": "标准叙事 / 双人对手戏",
        "min_sec": 12,
        "max_sec": 22,
        "desc": "业务受挫沟通、客户突发、前辈点拨、金光化票、红毯入场；2–4 个同轴线子镜头",
    },
    "S4": {
        "code": "S4",
        "name": "完整戏剧场 / 多人调度",
        "min_sec": 23,
        "max_sec": 30,
        "desc": "同一物理空间完整起承转合、多角色接力演完不拆碎；必挂 @场景地图，时间轴阶段数 K >= max(4, ceil(T/8))",
    },
    "S5": {
        "code": "S5",
        "name": "史诗一镜到底 / 高潮重头大戏",
        "min_sec": 23,
        "max_sec": 30,
        "desc": "全片情感最高潮长独白+反打+全场举杯或连通空间一镜到底；必挂 @场景地图，时间轴阶段数 K >= ceil(T/8)",
    },
}

SPEECH_PACE_RATES: Dict[str, float] = {
    "fast": 4.2,    # 快节奏冲刺 / 抢白
    "normal": 3.8,  # 日常职场交流
    "warm": 3.4,    # 温情沉稳致辞（3.3–3.5 字/s 均值）
}
NARRATION_RATE = 3.9


def count_spoken_chars(text: str) -> int:
    """统计台词/旁白中的有效发声字数（忽略标点与空白，英文单词按 1.5 字折算）。"""
    if not text:
        return 0
    cjk_or_digit = len(re.findall(r"[\u4e00-\u9fff\d]", text))
    en_words = len(re.findall(r"[A-Za-z]+", text))
    return cjk_or_digit + int(math.ceil(en_words * 1.5))


def recommend_shot_styles(duration_sec: int, empty_scene: bool = False) -> List[str]:
    if empty_scene and 4 <= duration_sec <= 8:
        return ["S1"]
    matches = [
        code
        for code, meta in SHOT_STYLES.items()
        if meta["min_sec"] <= duration_sec <= meta["max_sec"] and (empty_scene or code != "S1")
    ]
    if not matches:
        for code, meta in SHOT_STYLES.items():
            if meta["min_sec"] <= duration_sec <= meta["max_sec"]:
                matches.append(code)
    return matches or (["S0"] if duration_sec < 2 else ["S5"])


def estimate_node_duration(
    dialogue_chars: int = 0,
    pace: str = "normal",
    custom_rate: Optional[float] = None,
    narration_chars: int = 0,
    action_sec: float = 3.0,
    buffer_sec: float = 1.0,
    empty_scene: bool = False,
) -> Dict[str, Any]:
    """按语速定量反推单视频节点的整数秒数（4–30s）与推荐镜头样式 S0–S5。"""
    rate = float(custom_rate) if custom_rate and custom_rate > 0 else SPEECH_PACE_RATES.get(pace, 3.8)
    if empty_scene:
        dialogue_chars = 0
    dlg_sec = dialogue_chars / rate if dialogue_chars > 0 else 0.0
    nar_sec = narration_chars / NARRATION_RATE if narration_chars > 0 else 0.0
    raw_sec = dlg_sec + nar_sec + max(0.0, float(action_sec)) + max(0.0, float(buffer_sec))
    overflow = raw_sec > 30.0
    required_sec = max(4, int(math.ceil(raw_sec - 1e-9)))
    recommended_sec = min(30, required_sec)
    if empty_scene and recommended_sec < 4:
        recommended_sec = 4
    min_stages = max(4, int(math.ceil(recommended_sec / 8.0))) if recommended_sec > 20 else (1 if recommended_sec <= 5 else 3)
    styles = recommend_shot_styles(recommended_sec, empty_scene=empty_scene)
    return {
        "dialogue_chars": dialogue_chars,
        "speech_rate": round(rate, 2),
        "dialogue_sec": round(dlg_sec, 2),
        "narration_chars": narration_chars,
        "narration_rate": NARRATION_RATE,
        "narration_sec": round(nar_sec, 2),
        "action_sec": round(float(action_sec), 2),
        "buffer_sec": round(float(buffer_sec), 2),
        "raw_total_sec": round(raw_sec, 2),
        "required_duration_sec": required_sec,
        "recommended_duration_sec": None if overflow else recommended_sec,
        "single_node_feasible": not overflow,
        "overflow_30s": overflow,
        "recommended_shot_styles": [] if overflow else styles,
        "primary_shot_style": "需拆分节点" if overflow else f"{styles[0]}｜{SHOT_STYLES[styles[0]]['name']}",
        "min_timeline_stages": None if overflow else min_stages,
        "requires_blocking_map": recommended_sec > 20,
    }


def resolve_video_model(explicit: Optional[str] = None) -> Dict[str, Any]:
    raw = (explicit or "").strip()
    if not raw:
        raw = get_env_value(VIDEO_MODEL_ENV_VARS)
    if not raw:
        p = find_config_file("local-prefs.json")
        if p is not None:
            try:
                prefs = json.loads(p.read_text(encoding="utf-8"))
                raw = str(prefs.get("video_model") or prefs.get("video_model_label") or prefs.get("model") or "").strip()
            except Exception:
                raw = ""
    low = raw.lower()
    if "seedance" in low:
        return dict(VIDEO_MODELS["seedance-2.0"])
    if not low or "magi" in low:
        return dict(VIDEO_MODELS["magi-2"])
    return {
        "id": low,
        "label": raw,
        "max_ref_images": 10,
        "capability_duration_range": [4, 30],
        "duration_range": [4, 30],
        "resolution": "1080p",
        "fps": 25,
        "aspects": SUPPORTED_ASPECTS,
        "note": f"自定义视频模型 {raw}（多图全能参考、不用首尾帧、单节点动态整数时长）",
    }


STYLES: Dict[str, Dict[str, str]] = {
    "S1": {
        "code": "clay-pixar",
        "name": "电影感细绒毛毡 3D 风",
        "video_spec": "电影感细绒毛毡 3D，成人漫画剪影，短绒哑光面部与成束发卷稳定。视线先行，眉眼、嘴角和肩颈依次响应，群像错拍表演。保持手指接触与道具重量，避免绒毛闪烁、五官漂移和同步摆动。",
        "image_lock_zh": "电影感手工毛毡 3D，成人漫画造型，头部适度放大。按本人特征拉开脸宽、下颌、鼻形、肩宽和颈长，保留年龄感。脸部像压实的细密短绒，轮廓逆光处才显极细纤维，鼻尖、耳缘和面颊透暖红。眉弓有厚度，眼睑包住眼球，嘴角轻微不对称。头发成束起伏，卷梢有细丝。服装依款式呈现织物纹理，柔光塑形，避免幼态同脸、粗毛覆盖五官和塑料亮面。",
        "scene_lock_zh": "电影感手工微缩布景，按物件区分材质：丝绒暗部吸光、缎面褶皱有宽柔亮带、金属边缘有清晰小高光。只表现现场已有物件。主光服从实际光源，保留接触阴影和前中远景层次，避免全场毛绒化。",
        "image_lock_en": "Cinematic handcrafted felt 3D, stylized adults with slightly enlarged heads and distinct jaws, noses, necks and shoulders. Preserve age and likeness. Dense matte short nap, tiny rim-lit fibers, warm cheeks, ear rims and nose tips. Sculpted brows, defined lids, asymmetric smiles, grouped curls with fine flyaways. Tailored fabric, soft modeling light. Avoid identical baby faces, shaggy facial fibers and glossy plastic.",
    },
    "S2": {
        "code": "blackgold-cinema",
        "name": "好莱坞黑金商业实拍风",
        "video_spec": "好莱坞商业电影实拍质感（ARRI Alexa 电影摄影），真实东亚职场人物面容与自然皮肤纹理，高反差琥珀暖金与通透暗部电影布光。",
        "image_lock_zh": (
            "画风：写实商业电影人物摄影风格（ARRI Alexa 65 电影镜头质感）——"
            "真实自然的东亚职场人物面容与身材比例（拒绝网红锥子脸与过度磨皮硅胶感），清晰自然的皮肤微纹理与发丝光泽，"
            "高定服装剪裁挺括（可见羊绒大衣暗纹、丝绒青果领光泽、真丝缎面细节）；柔和均匀影棚三点漫射光与自然轮廓光。"
        ),
        "scene_lock_zh": (
            "画风：好莱坞商业大片实景摄影风格（ARRI Alexa 65 广角电影镜头）——"
            "真实建筑空间纵深与高级材质反光（镜面黑大理石、拉丝香槟金、丝绒立柱、丁达尔暖金体积光），暗部保留清晰层次绝不死黑。"
        ),
        "image_lock_en": (
            "Style: High-end live-action commercial cinema photography shot on ARRI Alexa 65, "
            "authentic natural East Asian corporate faces and realistic proportions, fine natural skin texture, "
            "bespoke luxury tailored garments (cashmere, silk velvet, satin lapels), rich cinematic lighting with clean shadow detail."
        ),
    },
    "S3": {
        "code": "guochao-epic",
        "name": "东方国潮神话武侠 3D 风",
        "video_spec": "东方国潮神话武侠电影级3D动画质感，考究中式审美骨相、非遗织锦刺绣与鎏金甲胄纹理、朱红黑金与流云瑞气电影布光。",
        "image_lock_zh": (
            "画风：东方国潮电影级 3D 动画渲染风格（追光动画高水准国风 3D 质感）——"
            "极具东方神韵与辨识度的立体角色造型，温润哑光次表面散射肌肤；"
            "精细中式织物与金属微肌理（云锦暗纹、苏绣金线、羊脂玉佩、拉丝鎏金护腕与飘逸纱罗层次）；温润立体轮廓布光。"
        ),
        "scene_lock_zh": (
            "画风：东方国潮神话电影级 3D 宏大场景渲染风格——朱红鎏金飞檐宫阙、非遗织锦帷幔、水墨祥云与璀璨暖金灯火体积光，恢弘大气。"
        ),
        "image_lock_en": (
            "Style: High-end Chinese mythological and wuxia 3D feature animation (Light Chaser Animation quality), "
            "distinctive Eastern character proportions, warm matte SSS skin, intricate cloud brocade, golden silk embroidery, "
            "brushed gilt accents and flowing gauze, epic Oriental warm golden volumetric lighting."
        ),
    },
    "S4": {
        "code": "cyber-future",
        "name": "硬核科幻星际领航风",
        "video_spec": "IMAX硬核科幻商业大片质感（写实高精度3D CGI），精密工业材质纹理、冷冽星际深蓝与琥珀引擎暖金冷暖对比电影光影。",
        "image_lock_zh": (
            "画风：硬核科幻电影级高精度 3D CGI 渲染风格——干练鲜明的角色轮廓与细腻真实五官，"
            "极简未来工业服装设计（无任何国旗臂章与杂乱字母）；清晰可见哑光碳纤维、阳极氧化钛金属、高透防反射面罩与暖金能量导流线。"
        ),
        "scene_lock_zh": (
            "画风：IMAX 硬核科幻电影级 3D CGI 空间场景——近地轨道全景星际舰桥、精密金属舱体结构、窗外深邃蓝色地球与金色日出大气层光弧，冷暖光影对比震撼。"
        ),
        "image_lock_en": (
            "Style: Blockbuster hard sci-fi 3D CGI cinema aesthetic, sharp distinctive character silhouettes, "
            "minimalist industrial futuristic attire (zero flags or random text), visible matte carbon fiber, anodized titanium, "
            "crystal-clear anti-reflective visor with warm interior face light against cosmic cobalt blue rim lighting."
        ),
    },
    "S5": {
        "code": "retro-funk",
        "name": "复古摩登港风贺岁喜剧风",
        "video_spec": "复古摩登胶片贺岁喜剧电影质感（35mm柯达胶片颗粒与韦斯·安德森对称美学），浓郁复古红金与祖母绿撞色、戏剧化冷幽默表演与暖调钨丝灯布光。",
        "image_lock_zh": (
            "画风：复古摩登 35mm 胶片贺岁电影美学（90 年代港风摩登融合韦斯·安德森高饱和对称设计）——"
            "极具戏剧张力的人物造型与复古发型，柔和真实胶片质感；考究复古面料（灯芯绒、粗花呢、垫肩丝绒礼服、复古亮片与玳瑁眼镜）；浓郁暖钨丝灯布光。"
        ),
        "scene_lock_zh": (
            "画风：复古摩登 35mm 胶片电影美术布景（韦斯·安德森对称构图 × 90 年代港风大剧院）——浓郁丝绒酒红、祖母绿与香槟金复古钨丝灯泡阵列，质感醇厚。"
        ),
        "image_lock_en": (
            "Style: Vintage modern 35mm Kodak film holiday comedy aesthetic blending 90s Hong Kong gala glamour with Wes Anderson "
            "symmetrical design; expressive charismatic characters, tactile corduroy, tweed, velvet and retro sequins, warm tungsten palette."
        ),
    },
    "S6": {
        "code": "warm-ccd",
        "name": "暖阳 CCD 漫画写真",
        "video_spec": "暖阳 CCD 漫画写真。真实环境中保留人物辨识度，眼神明亮，淡粉腮红。近距离固定广角，窗边斜阳勾出发丝，暗绿阴影与蜜金高光，细颗粒、轻泛光。用视线、停顿和小动作传情。若有手绘银幕，动作匹配后拉远揭示，屏外保持摄影质感。",
        "image_lock_zh": "画风：暖阳 CCD 漫画写真。保留本人骨相、年龄与皮肤纹理，眼睛适度圆亮，睫毛分明，鼻梁至两颊透粉。发丝逆光，织物高光柔和，真实摄影中带漫画妆感，避免塑料皮肤和统一大眼脸。",
        "scene_lock_zh": "画风：暖阳 CCD 漫画写真。近距离广角，前景实物、中景留表演空间、远景清晰有层次。暖斜光投下长影，局部高光轻溢，暗绿衬蜜金，细颗粒、边角极淡彩虹眩光。室内夜景用暖色实景灯延续色彩关系。",
        "image_lock_en": "Warm CCD portrait photography with subtle manga makeup. Preserve age, facial structure and skin texture. Bright expressive eyes, rosy blush, sunlit hair, tactile fabrics, honey highlights and deep green shadows, fine grain and gentle bloom."
    },
}

INDUSTRY_PRESETS: Dict[str, List[Dict[str, Any]]] = {
    "tech": [
        {
            "id": "c01",
            "role": "老板",
            "name": "马有为",
            "gender": "男",
            "silhouette": "矮胖敦实圆腹短腿，宽胸腹配大圆下巴，约1:4.2头身比",
            "signature_features": ["头顶微秃两侧浓密深棕卷发", "浓粗八字胡与粗眉", "得意微仰头的自信神态"],
            "expression": "嘴角上扬自信微笑，眼神笃定有号召力",
            "work_outfit": "挽袖燕麦色肌理衬衫、棕斜纹领带、棕色皮质Y型背带、深棕细条纹羊毛西裤、手持项目文件夹",
            "gala_outfit": "黑丝绒金边燕尾服、金色暗纹提花马甲、白礼服衬衫配黑领结、亮面黑礼服皮鞋",
            "work_station": "老板宽大原木办公桌（查看年度规划文件、统筹全局）",
            "freeze_card": ["梦想批发商", "一句话开启全新项目", "“这个事情其实很简单”"],
        },
        {
            "id": "c02",
            "role": "技术人员",
            "name": "程不凡",
            "gender": "男",
            "silhouette": "竹竿极瘦高体型，小躯干配占身高60%以上的超细长腿",
            "signature_features": ["蓬乱深棕卷发", "厚黑方框眼镜", "大耳朵配立体高鼻梁"],
            "expression": "温和内敛的极客浅笑，眼神专注清亮",
            "work_outfit": "灰色拉链连帽卫衣内搭白T、挂脖头戴式耳机、空白挂绳工牌、单手托银灰笔记本电脑、修身深灰牛仔裤与帆布鞋",
            "gala_outfit": "深海军蓝黑缎枪驳领三件套修身燕尾服、白衬衫、深蓝领结与口袋巾、亮面黑牛津皮鞋",
            "work_station": "双屏代码电脑工位（戴耳机敲击机械键盘、紧盯屏幕）",
            "freeze_card": ["代码修仙者", "修复一个BUG，召唤三个BUG", "“我电脑上明明是好的”"],
        },
        {
            "id": "c03",
            "role": "销售人员",
            "name": "钱多多",
            "gender": "男",
            "silhouette": "倒三角宽肩高挑型男体型，宽肩窄腰配修长双腿",
            "signature_features": ["上梳蓬松棕发", "夸张宽方下巴", "浓眉配灿烂露齿大笑"],
            "expression": "热情洋溢的露齿大笑，自带感染力",
            "work_outfit": "挽袖米白衬衫、松散砖红色领带、空白工牌、深灰西裤、手持沟通电话",
            "gala_outfit": "酒红色粗纺羊毛三件套礼服、黑缎翻领、花纹马甲配金色怀表链、黑色领结",
            "work_station": "销售电话工位（拿起话筒微笑与大客户沟通）",
            "freeze_card": ["行走的印钞机", "把拒绝聊成成交", "“哥，咱们再聊聊”"],
        },
        {
            "id": "c04",
            "role": "行政主管",
            "name": "林万能",
            "gender": "女",
            "silhouette": "高挑修长干练都市女性体型，高腰线超长腿比例",
            "signature_features": ["层次感深棕利落短波波头", "醒目金色圆环耳环", "灵动大眼"],
            "expression": "从容干练的自信浅笑，眼神机敏",
            "work_outfit": "驼色修身挽袖小西装内搭黑衫、空白工牌、深咖高腰阔腿长裤、尖头粗跟鞋、手持协调文件板",
            "gala_outfit": "香槟金满钻亮片深V垂坠高开衩曳地晚礼服、金色手镯与手包、金色细带高跟鞋",
            "work_station": "办公室过道与文件统筹区（抱文件快步协调）",
            "freeze_card": ["公司万能NPC", "除了分身，什么都会", "“怎么又是我”"],
        },
        {
            "id": "c05",
            "role": "设计师",
            "name": "苏有才",
            "gender": "女",
            "silhouette": "纤细娇小修长体型，蓬松大轮廓长发平衡头身重",
            "signature_features": ["及腰蓬松栗棕大波浪卷发", "左侧别两枚亮黄色小发夹", "鼻梁脸颊带可爱浅雀斑"],
            "expression": "抬头憧憬的灵动甜美微笑",
            "work_outfit": "芥末黄粗棒麻花针织毛衣、米色A字中长裙、怀抱贴有星球星星贴纸的手绘板与触控笔、堆堆袜配高帮帆布鞋",
            "gala_outfit": "抹胸深红丝绒曳地晚礼服（左肩一朵立体丝绒大玫瑰，层叠荷叶边裙摆）、璀璨项链与金色珍珠手包",
            "work_station": "设计创意工作台（翻看色卡、手绘板速写）",
            "freeze_card": ["视觉魔法师", "让甲方眼前一亮", "“加钱，我还能更有才”"],
        },
        {
            "id": "c06",
            "role": "财务人员",
            "name": "金算盘",
            "gender": "女",
            "silhouette": "上窄下宽温厚梨形微胖身材，圆润亲和",
            "signature_features": ["深棕波浪低盘发发髻", "大圆黑框眼镜", "红润饱满苹果肌"],
            "expression": "严谨又温暖的眯眼微笑，右手轻点下巴思考",
            "work_outfit": "米色翻领衬衫外搭深灰粗针织背心、棕呢包臀裙、空白工牌、左手持黑色计算器、棕色乐福皮鞋",
            "gala_outfit": "祖母绿压纹丝绒露肩高开衩曳地晚礼服、双臂搭香槟金串珠流苏披肩、祖母绿宝石项链与金色手包",
            "work_station": "财务核算办公桌（按动计算器、严谨核对账目）",
            "freeze_card": ["公司财政大臣", "让每一分钱都有身份证", "“没有发票，免谈”"],
        },
    ],
    "trade": [
        {
            "id": "c01",
            "role": "创始人/厂长",
            "name": "王镇厂",
            "gender": "男",
            "silhouette": "宽肩厚背壮实中年体型，下盘稳健",
            "signature_features": ["精神利落短寸头带少许灰鬓", "浓黑剑眉与方阔下颌", "沉稳深邃眼神"],
            "expression": "温和笃定的实干家微笑",
            "work_outfit": "深藏青挺括工装夹克内搭灰衬衫、空白工牌、手持精密金属样品件",
            "gala_outfit": "炭黑色暗金缎面翻领高定羊绒礼服大衣、白衬衫黑领结、黑西裤皮鞋",
            "work_station": "样品陈列与总控办公桌（审视精密产品样品）",
            "freeze_card": ["车间定海神针", "看一眼模具就知道差几丝", "“品质不过关，谁也别出货”"],
        },
        {
            "id": "c02",
            "role": "外贸销冠",
            "name": "林爆单",
            "gender": "女",
            "silhouette": "高挑纤长气场御姐比例",
            "signature_features": ["柔顺深棕锁骨大波浪发", "精致细金流线耳饰", "明艳有神的杏眼"],
            "expression": "自信明媚的谈判必胜微笑",
            "work_outfit": "米白色干练职业西装、空白工牌、手持双屏手机与国际报价单",
            "gala_outfit": "深酒红丝绒鎏金镶边露肩曳地晚礼服、香槟金手拿包与细高跟",
            "work_station": "跨时区外贸业务工位（背景多国时钟，自信语音签单）",
            "freeze_card": ["跨时区抢单王", "凌晨三点把海外大客聊成铁哥们", "“今天这柜必须锁单！”"],
        },
        {
            "id": "c03",
            "role": "总工程师",
            "name": "张毫厘",
            "gender": "男",
            "silhouette": "清瘦硬朗高个子，肩线平直",
            "signature_features": ["金属细圆框眼镜", "发际线微高梳得一丝不苟", "窄长脸高鼻梁"],
            "expression": "推眼镜时略带骄傲的严谨浅笑",
            "work_outfit": "浅蓝灰工程师长袖衬衫、胸袋插金属游标卡尺、手持结构图纸卷",
            "gala_outfit": "墨绿色天鹅绒双排扣西装礼服、白衬衫、暗金领结",
            "work_station": "研发工程制图台（拿卡尺比对图纸结构）",
            "freeze_card": ["硬核造物主", "把客户画的饼变成量产图纸", "“公差再压零点零一”"],
        },
        {
            "id": "c04",
            "role": "国际跟单主管",
            "name": "陈闪电",
            "gender": "女",
            "silhouette": "娇小敏捷高活力身形",
            "signature_features": ["高扎清爽丸子头", "圆脸大眼苹果肌饱满", "戴智能运动手表"],
            "expression": "元气满满的爽朗笑容",
            "work_outfit": "浅驼针织开衫配白衬衫、空白工牌、怀抱贴满彩色标签的船期箱单夹",
            "gala_outfit": "星光香槟金轻纱拼接丝绒收腰晚礼服、珍珠耳坠",
            "work_station": "供应链调度台（核对集装箱船期表比OK手势）",
            "freeze_card": ["全球催货闪电侠", "一人同盯八条货柜零延误", "“船期稳了，准时发船！”"],
        },
    ],
}


def validate_video_nodes(pack: Dict[str, Any], vmeta: Dict[str, Any]) -> None:
    """校验 gala-pack.json 中可选规划的 video_nodes 时长边界、S0-S5 匹配与总时长闭合。"""
    nodes = pack.get("video_nodes", [])
    if not nodes:
        return
    is_magi = vmeta.get("id") == "magi-2"
    max_refs = int(vmeta.get("max_ref_images", 10))
    chars = {c["id"] for c in pack.get("characters", [])}
    scenes = {sc["id"] for sc in pack.get("scenes", [])}
    bmaps = {bm["id"] for bm in pack.get("blocking_maps", [])}

    durations: List[int] = []
    for idx, node in enumerate(nodes, 1):
        nid = node.get("id") or f"N{idx:02d}"
        dur = node.get("duration_sec")
        if not isinstance(dur, int) or isinstance(dur, bool) or not (4 <= dur <= 30):
            raise ValueError(f"{nid}: duration_sec 必须为 4–30 之间的整数秒（实战推荐 4–30s），当前为 {dur!r}")
        durations.append(dur)

        sstyle = str(node.get("shot_style", "")).upper().strip()
        if sstyle not in SHOT_STYLES:
            raise ValueError(f"{nid}: shot_style 必须为 S0–S5 之一，当前为 {node.get('shot_style')!r}")
        st_meta = SHOT_STYLES[sstyle]
        if not (st_meta["min_sec"] <= dur <= st_meta["max_sec"]):
            raise ValueError(
                f"{nid}: 镜头样式 {sstyle}（{st_meta['name']}）推荐时长为 {st_meta['min_sec']}–{st_meta['max_sec']}s，当前 duration_sec={dur}s 不匹配"
            )

        if node.get("scene_id") and node["scene_id"] not in scenes:
            raise ValueError(f"{nid}: 未知 scene_id={node['scene_id']!r}")
        if node.get("blocking_map_id") and node["blocking_map_id"] not in bmaps:
            raise ValueError(f"{nid}: 未知 blocking_map_id={node['blocking_map_id']!r}")

        cids = node.get("character_ids", [])
        for cid in cids:
            if cid not in chars:
                raise ValueError(f"{nid}: 未知角色 ID {cid!r}")
        if node.get("empty_scene") and cids:
            raise ValueError(f"{nid}: 纯空景节点（empty_scene=true）严禁挂载人物参考图 character_ids={cids}")

        if dur > 20 and not node.get("empty_scene") and bmaps and not node.get("blocking_map_id"):
            raise ValueError(f"{nid}: 时长 {dur}s > 20s 的长调度节点必须绑定 blocking_map_id（@场景地图）")

        est_refs = len(cids) + (1 if node.get("scene_id") else 0) + (1 if node.get("blocking_map_id") else 0) + int(node.get("extra_ref_count", 0))
        if est_refs > max_refs:
            raise ValueError(f"{nid}: 挂载参考图总数 {est_refs} 超过 {vmeta['label']} 单节点上限 {max_refs} 张")

    if is_magi and len(durations) >= 2 and all(d == 15 for d in durations):
        raise ValueError(f"video_nodes 共 {len(durations)} 个节点全部机械设为 15 秒，违反 MAGI-2 场景驱动动态时长规范")

    target_total = pack.get("target_duration_sec")
    if target_total:
        if int(target_total) != sum(durations):
            raise ValueError(
                f"video_nodes 时长未闭合：各节点之和 ∑T_i = {sum(durations)} 秒 != target_duration_sec ({target_total} 秒)"
            )


def build_default_pack(args: argparse.Namespace) -> Dict[str, Any]:
    style_key = args.style.upper()
    if style_key not in STYLES:
        raise ValueError(f"未知画风 {style_key}，可选：{', '.join(STYLES.keys())}")
    chars = INDUSTRY_PRESETS.get(args.industry, INDUSTRY_PRESETS["tech"])
    if args.cast_count and args.cast_count < len(chars):
        chars = chars[: args.cast_count]

    scenes = [
        {
            "id": "s01_office",
            "name": "温暖创意办公室全景",
            "file": "scene_01_office_panorama.png",
            "anchors": ["正面背景墙低调无乱码几何图形标识", "左侧研发与业务工位群", "中央宽敞过道留出光门位置", "右侧大落地窗洒入温暖夕照"],
            "lighting": "黄昏温暖琥珀斜射光与室内柔和暖光交织",
        },
        {
            "id": "s02_redcarpet",
            "name": "盛典红毯迎宾长廊",
            "file": "scene_02_gala_redcarpet.png",
            "anchors": ["中央笔直正红丝绒红毯镶金星纹", "两侧金色隔离礼宾柱与镁光灯阵", "两侧展示架预留海报框", "穹顶璀璨水晶暖金吊灯"],
            "lighting": "辉煌璀璨的香槟金主光与深酒红丝绒暗部对比",
        },
    ]

    if args.plan.upper() == "B2":
        scenes.extend(
            [
                {
                    "id": "s03_cinema_fwd",
                    "name": "首映盛典影院·正向（面向银幕与舞台）",
                    "file": "scene_03_cinema_forward.png",
                    "anchors": ["中央宽阔红毯过道通向弧形实木颁奖舞台", "舞台后方巨幅宽银幕", "两侧对称红色丝绒观众座椅", "顶部金色生肖/主题徽章装饰"],
                    "lighting": "银幕柔和暖白反光与舞台边缘金色轮廓地灯",
                },
                {
                    "id": "s04_cinema_rev",
                    "name": "首映盛典影院·反向（从银幕看向观众席）",
                    "file": "scene_04_cinema_reverse.png",
                    "anchors": ["与正向严格一致的红丝绒座椅排布与中央过道", "后方鎏金双扇入场大门", "两侧复古壁灯与放映光束"],
                    "lighting": "来自前方银幕的温暖漫射光映亮前排观众席区",
                },
                {
                    "id": "s05_cinema_side",
                    "name": "首映盛典影院·侧面横切视角",
                    "file": "scene_05_cinema_side.png",
                    "anchors": ["左侧阶梯观众席", "右侧弧形舞台与巨幕", "墙面丝绒褶皱帷幔与壁灯一致"],
                    "lighting": "电影放映金色光束横穿空气丁达尔体积光",
                },
                {
                    "id": "s06_star_avenue",
                    "name": "舞台延伸金色星光大道",
                    "file": "scene_06_golden_star_avenue.png",
                    "anchors": ["舞台地面化作向远方升腾的璀璨金色星光大道", "两侧深红帷幔盛大敞开", "漫天飞舞金色胶片丝带与礼花烟火"],
                    "lighting": "极致辉煌的终章琥珀暖金交响盛典光影",
                },
            ]
        )

    props = [
        {
            "id": "p01_trophy",
            "name": f"{args.year}年度荣耀金色奖杯",
            "file": "prop_01_golden_trophy_turnaround.png",
            "desc": f"融合{args.year}主题意象的流线型纯金纪念奖杯，底座沉稳黑金台阶（无杂乱小字），正面、90度侧面、背面三视图并排展示于干净深暖暗金影棚背景",
        }
    ]
    if args.plan.upper() == "B2":
        props.insert(
            0,
            {
                "id": "p00_ticket",
                "name": "金色首映盛典邀请票",
                "file": "prop_00_golden_ticket_turnaround.png",
                "desc": "浮雕烫金纹理的电影首映邀请函票券（带电影胶片齿孔与星光暗纹，不写易乱码细小汉字），正面、斜面、背面三视图展示于干净浅暖灰背景",
            },
        )

    posters = [
        {
            "id": "kv_opening",
            "name": "片头高能电影片名海报",
            "file": "kv_01_opening_title_poster.png",
            "headline": f"{args.year} / {args.theme}",
            "subline": f"{args.company} · 年度大片",
        },
        {
            "id": "kv_finale",
            "name": "片尾最终年会盛典主视觉",
            "file": "kv_02_finale_main_visual.png",
            "headline": f"{args.year} {args.theme}",
            "subline": f"{args.company}｜年度盛典 · 正式开启",
        },
    ]

    vmodel = resolve_video_model(getattr(args, "video_model", None))
    default_target = {"A": 30, "B1": 15, "B2": 60}.get(args.plan.upper(), 60)
    target_dur = int(args.target_duration) if getattr(args, "target_duration", 0) else default_target
    return {
        "schema_version": 3,
        "video_mode": "multimodal_reference",
        "video_model": vmodel["label"],
        "video_model_meta": vmodel,
        "target_duration_sec": target_dur,
        "shot_style_matrix": SHOT_STYLES,
        "blocking_maps": [],
        "shots": [],
        "video_nodes": [],
        "project": args.project,
        "company": args.company,
        "year": args.year,
        "theme": args.theme,
        "plan": args.plan.upper(),
        "style": style_key,
        "style_meta": STYLES[style_key],
        "industry": args.industry,
        "aspect": args.aspect,
        "hot_topic": args.hot_topic or "",
        "characters": chars,
        "scenes": scenes,
        "props": props,
        "posters": posters,
    }


def compile_character_dual_prompt(char: Dict[str, Any], style_meta: Dict[str, str]) -> str:
    feats = "、".join(char.get("signature_features", []))
    return (
        f"请制作一张 3:4 竖版上下双栏角色换装三视图设定稿，背景为无缝柔和暖灰褐影棚纯色背景（#AEA09B），"
        f"上下两排展示完全相同的同一个角色【{char['role']}（{char['gender']}）：主剪影为{char['silhouette']}；"
        f"标志特征：{feats}；性格表情：{char['expression']}】：\n\n"
        f"- 上排（从左到右依次为：正面全身、标准 90 度侧面全身、背面全身）：身穿【{char['work_outfit']}】，展示日常办公状态，完整双脚入画。\n"
        f"- 下排（从左到右依次为：正面全身、标准 90 度侧面全身、背面全身）：同一角色换穿【{char['gala_outfit']}】，"
        f"脸型、五官、发型雕塑结构与体型比例与上排 100% 锁定一致，完整双脚入画。\n"
        f"- 每排严格三列等宽等高，同排头顶与脚底对齐。正面0°，纯侧90°鼻尖朝画面左，背面180°不回头，头肩胯足同向。固定平视正交机位与中性站姿，禁止斜视角、镜像凑数、配饰换边。上下两排排布整齐，人物之间留白充足、不重叠、不裁切；严禁出现任何文字、姓名、标签、边框、分隔线或水印。\n\n"
        f"{style_meta['image_lock_zh']}"
    )


def render_prompts_markdown(pack: Dict[str, Any]) -> str:
    style_meta = pack["style_meta"]
    vmeta = pack.get("video_model_meta") or resolve_video_model(pack.get("video_model"))
    validate_video_nodes(pack, vmeta)

    target_dur = pack.get("target_duration_sec")
    dur_label = f" ｜ **目标总片长**：`{target_dur} 秒`（动态节点 `∑T_i == {target_dur}s`）" if target_dur else ""
    lines: List[str] = [
        f"# {pack['project']} · 全套生图资产与动态节点规划清单（零积分预编译版）",
        "",
        f"- **所属方案**：`{pack['plan']}` ｜ **视觉画风**：`{pack['style']} {style_meta['name']}` ｜ **目标画幅**：`{pack['aspect']}`{dur_label}",
        f"- **目标视频模型**：`{vmeta['label']}`（单节点参考图上限 `{vmeta['max_ref_images']}` 张，实战单节点 `4–30 秒` 整数动态时长）",
        f"- **模型说明**：{vmeta['note']}",
        f"- **企业与主题**：`{pack['company']}` — 《{pack['year']} · {pack['theme']}》",
    ]
    if pack.get("hot_topic"):
        lines.append(f"- **嫁接热点锚点**：{pack['hot_topic']}")
    lines.extend(
        [
            "- **按需生图声明**：本文件仅提供可直接复制的生图提示词与资产规划，尚未调用任何生图或生视频模型消耗额度。",
            "",
            "---",
            "",
            "## 一、角色双造型三视图提示词 & 后期三行定格人设卡",
            "",
            "> 人物姓名与梗句全部在后期剪辑定格时叠加，严禁让视频或角色设定图模型直出文字。",
            "",
        ]
    )

    for idx, ch in enumerate(pack.get("characters", []), 1):
        fc = ch.get("freeze_card", ["年度主角", "全力以赴创造高光", "“今年我们都是主角！”"])
        fname = f"{ch['id']}_{ch['role']}_双造型三视图.png"
        lines.extend(
            [
                f"### {idx:02d} {ch['role']}｜{ch['name']}（建议文件名：`{fname}`）",
                f"- **工位与动作**：{ch.get('work_station', '日常办公工位专注工作')}",
                f"- **后期三行定格文案**：`{fc[0]}` / `{fc[1]}` / `{fc[2]}`",
                "",
                "```text",
                compile_character_dual_prompt(ch, style_meta),
                "```",
                "",
            ]
        )

    lines.extend(["---", "", "## 二、同画风环境空景生图提示词（无人空镜）", ""])
    for sc in pack.get("scenes", []):
        anchors = "；".join(sc.get("anchors", []))
        lines.extend(
            [
                f"### {sc['name']}（建议文件名：`{sc['file']}`，画幅 `{pack['aspect']}`）",
                "```text",
                f"{pack['aspect']} 构图，无人空镜场景设定图：{sc['name']}。核心空间锚点：{anchors}。光影氛围：{sc['lighting']}。"
                f"空间透视稳固，留足人物站位区；严禁出现任何人物、杂乱乱码文字或水印。\n\n{style_meta['scene_lock_zh']}",
                "```",
                "",
            ]
        )

    lines.extend([
        "---",
        "",
        "## 二点五、`@场景地图`（场景俯瞰圆形动线启动图 · 多子镜头或 T>20s 长调度必配）",
        "",
        "采用**两步解耦（推荐）**：先以已审主视角空景生成干净 90° 俯瞰空景底图（零人物/零圆点/零箭头/零文字），再用 `core/scripts/blocking_map.py render` 精准叠加彩色实心圆（起点）、虚线圆（途经/落点）、平滑箭头与机位视锥，同步产出审稿版（嵌 PDF）与纯净视频参考版（作为 `@场景地图` 入画布）。同时附一步直出备选提示词。",
        "`blocking_maps` 字段：`id`（如 `D01`）、`scene_id`、`title`、`routes`（角色点位与路线描述）、`camera_move`、`topdown_file`、`config_file`、`review_file`、`video_ref_file`。",
        "",
    ])
    chars = {c["id"]: c for c in pack.get("characters", [])}
    scenes = {sc["id"]: sc for sc in pack.get("scenes", [])}
    bmaps: Dict[str, Dict[str, Any]] = {}
    for bm in pack.get("blocking_maps", []):
        if bm["scene_id"] not in scenes:
            raise ValueError(f"{bm['id']}: 未知 scene_id={bm['scene_id']!r}")
        bmaps[bm["id"]] = bm
        scene = scenes[bm["scene_id"]]
        anchors = "；".join(scene.get("anchors", []))
        topdown_file = bm.get("topdown_file", f"{bm['id'].lower()}_{scene['id']}_topdown_clean.png")
        cfg_file = bm.get("config_file", f"{bm['id'].lower()}_blocking.json")
        review_file = bm.get("review_file", f"{bm['id'].lower()}_blocking_review.png")
        video_ref_file = bm.get("video_ref_file", f"{bm['id'].lower()}_blocking_video_ref.png")
        routes = bm.get("routes", "按锁定剧本从起点圆 A 沿过道移动至落点圆 B")
        cam_move = bm.get("camera_move", "摄影机沿过道同向平滑跟拍")
        lines.extend([
            f"### {bm['id']}｜{bm.get('title', scene['name'] + '俯瞰圆形启动图')}",
            f"- 依赖主视角空景：`{scene['id']}`（`{scene['file']}`）；审核状态：planned",
            f"- 走位摘要：{routes} ｜ 机位调度：{cam_move}",
            "",
            f"**步骤 1（推荐）｜干净 90° 俯瞰空景底图（建议文件名：`{topdown_file}`）**",
            "```text",
            f"{pack['aspect']} 构图，严格 90° 正俯瞰剖顶视角（Top-down architectural cutaway view）无人空景：{scene['name']}。",
            f"基于已审主视角空景 {scene['file']} 移除屋顶与天花板遮挡，1:1 严格锁定各区域相对位置：{anchors}；光影方向与材质延续 {scene['lighting']}。",
            "构图水平端正、空间结构与过道边界清晰可辨，整体略降饱和度便于后续叠加调度圆点；严禁出现任何人物、圆点、箭头、网格线、文字标签或水印。",
            style_meta["scene_lock_zh"],
            "```",
            "",
            f"**步骤 2（推荐 · 零积分）｜本机脚本叠圆形参照与动线（产出 `{review_file}` + `{video_ref_file}`）**",
            "```bash",
            f"python3 core/scripts/blocking_map.py init --id {bm['id']} --scene-id {scene['id']} --aspect {pack['aspect']} --out {cfg_file}",
            f"# 将 {topdown_file} 填入 {cfg_file} 的 base_image 并核对 actors 圆形点位坐标后执行：",
            f"python3 core/scripts/blocking_map.py render {cfg_file} --out-png {review_file} --out-video-png {video_ref_file}",
            "```",
            "",
            "**一步生图备选（仅在不跑本地叠标脚本时使用）**",
            "```text",
            f"{pack['aspect']} 90° 正俯瞰空间调度启动图：{scene['name']}（参照已审空景 {scene['file']} 移除屋顶，锁定布局：{anchors}）。",
            f"地面清晰叠加极简几何调度符号：{routes}；{cam_move}。用不同高饱和纯色实心正圆表示起点（圆内仅写简洁字母/数字如 C1、A），同色虚线空心圆表示落点（B/C），用平滑虚线箭头连接路径；不画手绘小人、不写汉字说明、无乱码文字与水印。",
            "```",
            "",
        ])

    lines.extend(["---", "", "## 人物入景分镜图生产（按锁稿镜头填写 shots 后编译）", "",
                  "先审角色、空景母版与（需要时的）`@场景地图` 俯瞰圆形动线启动图，再按镜号生成人物入景图；参考图不绑定首尾帧，不依赖上一段视频。",
                  "shots 字段：id、scene_id、character_ids、costume（work/gala）、blocking、action、camera、file；可选：blocking_map_id、motion_mode（static/sheet/sequence）、grid（如 1x3/2x2）、keyframes（sequence 串行点位列表）。",
                  "每张生成后将真实路径、版本、依赖和审核状态写入 asset-manifest.json。", ""])
    for shot in pack.get("shots", []):
        scene = scenes[shot["scene_id"]]
        costume = shot["costume"]
        if costume not in ("work", "gala"):
            raise ValueError(f"{shot['id']}: costume 必须为 work 或 gala")
        cast = [chars[cid] for cid in shot["character_ids"]]
        if not cast:
            raise ValueError(f"{shot['id']}: 人物入景图必须指定 character_ids")
        bmap_id = shot.get("blocking_map_id", "")
        if bmap_id and bmap_id not in bmaps:
            raise ValueError(f"{shot['id']}: 未知 blocking_map_id={bmap_id!r}")
        mode = shot.get("motion_mode", "static")
        if mode not in ("static", "sheet", "sequence"):
            raise ValueError(f"{shot['id']}: motion_mode 必须为 static、sheet 或 sequence")
        cast_desc = "；".join(f"{c['id']} {c['role']}，穿{c[costume + '_outfit']}" for c in cast)
        dep_list = [scene["id"]] + ([bmap_id] if bmap_id else []) + list(shot["character_ids"])
        bmap_hint = f"严格对照俯瞰圆形启动图 {bmap_id}（{bmaps[bmap_id].get('review_file', bmap_id)}）中的点位与路线关系；" if bmap_id else ""

        shot_style_text = style_meta["scene_lock_zh"]
        if style_meta["code"] == "clay-pixar":
            shot_style_text = style_meta["image_lock_zh"] + shot_style_text
        if mode == "sheet":
            grid = shot.get("grid", "1x3")
            lines.extend([
                f"### {shot['id']}｜同场景移动连环格 {grid}（建议文件名：`{shot['file']}`）",
                f"- 依赖：{', '.join(dep_list)}；模式：sheet（审过后须用 `blocking_map.py split-grid` 裁切去缝再进画布）；审核状态：planned",
                "```text",
                f"{pack['aspect']} 无文字同场景连续移动分镜图（{grid} 等分连环格，细微无框平铺）。以已审空景 {scene['file']} 锁定同一空间与光向；{bmap_hint}"
                f"以已审角色双造型图锁定身份与体型：{cast_desc}。共{len(cast)}人。",
                f"站位与路线：{shot['blocking']}。各格连续动作：{shot['action']}。景别与机位：{shot['camera']}。",
                "所有格子必须保持同一人物面容、体型、服装与空间透视连续变化；禁止文字、编号框、粗边框、水印与额外人物。审图通过后裁切为无边框单张图再入画布，严禁带格线直接喂视频模型。",
                shot_style_text, "```", "",
            ])
        elif mode == "sequence":
            kfs = shot.get("keyframes", [])
            if len(kfs) < 2:
                raise ValueError(f"{shot['id']}: motion_mode=sequence 时 keyframes 至少需要 2 个点位（起点与落点）")
            lines.append(f"### {shot['id']}｜串行关键点位入景图（共 {len(kfs)} 帧，默认优先喂起+落 2 帧）")
            lines.append(f"- 依赖：{', '.join(dep_list)}；模式：sequence（后一帧必须参考前一帧与空景串行图生图）；审核状态：planned")
            prev_file = ""
            for k_idx, kf in enumerate(kfs, 1):
                kfile = kf.get("file", f"{shot['id'].lower()}_m{k_idx}.png")
                ktag = kf.get("point", f"M{k_idx}")
                chain_hint = f"以已审上一节点图 {prev_file} 与空景 {scene['file']} 共同锁定背景材质、家具位置与光向，仅推进人物位置与机位；" if prev_file else f"以已审空景 {scene['file']} 锁定空间结构与光向；"
                lines.extend([
                    f"#### {shot['id']}_m{k_idx}｜点位 {ktag}（建议文件名：`{kfile}`）",
                    "```text",
                    f"{pack['aspect']} 同场景移动关键点位入景图（节点 {ktag}）。{chain_hint}{bmap_hint}"
                    f"以已审角色双造型图锁定身份与体型：{cast_desc}。共{len(cast)}人。",
                    f"本节点站位与视线：{kf.get('blocking', shot['blocking'])}。本节点动作：{kf.get('action', shot['action'])}。机位：{kf.get('camera', shot['camera'])}。",
                    "保持人物透视、脚底接触阴影与材质一致；禁止三视图拼贴、圆点箭头覆盖、文字或水印。用于全能参考空间与姿态锚定，不绑定首尾帧模式。",
                    shot_style_text, "```", "",
                ])
                prev_file = kfile
        else:
            lines.extend([
                f"### {shot['id']}（建议文件名：`{shot['file']}`）",
                f"- 依赖：{', '.join(dep_list)}；审核状态：planned",
                "```text",
                f"{pack['aspect']} 人物入景分镜场景图。以已审空景 {scene['file']} 锁定空间结构与光向；{bmap_hint}"
                f"以已审角色双造型图锁定身份与体型：{cast_desc}。共{len(cast)}人。",
                f"站位与视线：{shot['blocking']}。当前动作：{shot['action']}。景别与机位：{shot['camera']}。",
                "保持人物透视、接触阴影与光照一致，为后续动作和运镜留白；禁止三视图拼贴、额外人物、文字、水印。这是表演参考，不是指定起止帧。",
                shot_style_text, "```", "",
            ])

    lines.extend(["---", "", "## 三、核心道具三视图与首尾主视觉海报提示词", ""])
    for pr in pack.get("props", []):
        lines.extend(
            [
                f"### 道具三视图｜{pr['name']}（建议文件名：`{pr['file']}`，画幅 `16:9`）",
                "```text",
                f"16:9 横向道具设定三视图：{pr['desc']}。无人物、无手部遮挡、无文字标签、无边框分割线。\n\n{style_meta['scene_lock_zh']}",
                "```",
                "",
            ]
        )

    for kv in pack.get("posters", []):
        lines.extend(
            [
                f"### 主视觉海报｜{kv['name']}（建议文件名：`{kv['file']}`，画幅 `{pack['aspect']}`）",
                "```text",
                f"{pack['aspect']} 电影级年度盛典主视觉海报：深红丝绒帷幔、璀璨金色电影胶片光环与礼花星光簇拥中央舞台，"
                f"画面中央排版醒目立体烫金大字主标题「{kv['headline']}」，下方副标题「{kv['subline']}」，字体端正清晰无错字无乱码。\n\n{style_meta['scene_lock_zh']}",
                "```",
                "",
            ]
        )

    if pack.get("video_nodes"):
        lines.extend(["【整体设定】画风与运动：" + style_meta["video_spec"], ""])
        total_sec = sum(int(n["duration_sec"]) for n in pack["video_nodes"])
        lines.extend([
            "---",
            "",
            f"## 四、MAGI-2 动态视频节点时长闭合规划表（共 {len(pack['video_nodes'])} 个节点 · `∑T_i = {total_sec} 秒`）",
            "",
            "| 节点编号 | 镜头样式 | 动态时长 | 最少时间轴段数 `K` | 空间与出场角色 | 场景叙事摘要 |",
            "|---|---|---|---|---|---|",
        ])
        for idx, node in enumerate(pack["video_nodes"], 1):
            nid = node.get("id") or f"N{idx:02d}"
            dur = int(node["duration_sec"])
            sstyle = str(node["shot_style"]).upper()
            min_k = max(4, int(math.ceil(dur / 8.0))) if dur > 20 else (1 if dur <= 4 else 2)
            cids = node.get("character_ids", [])
            cast_str = "纯空景（0人物）" if node.get("empty_scene") or not cids else ", ".join(cids)
            sc_str = node.get("scene_id", "-")
            if node.get("blocking_map_id"):
                sc_str += f" + {node['blocking_map_id']}(@场景地图)"
            lines.append(
                f"| `{nid}` | `{sstyle}` {SHOT_STYLES[sstyle]['name']} | `{dur}s` | `{min_k} 段` | `{sc_str}` / `{cast_str}` | {node.get('summary', '')} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="CS 年会视频资产建档、动态节点定量反推与多风格生图提示词编译器")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_styles = sub.add_parser("styles", help="列出内置视觉画风 S1-S6、镜头样式 S0-S5 与行业原型")
    p_styles.add_argument("--json", action="store_true", help="以 JSON 输出")

    p_calc = sub.add_parser("calc-duration", help="按角色台词/旁白字数、语速档位与动作留白定量反推 MAGI-2 节点整数时长（4–30s）与推荐镜头样式 S0-S5")
    p_calc.add_argument("--dialogue-text", default="", help="本节点角色台词原文（自动统计有效发声字数）")
    p_calc.add_argument("--dialogue-chars", type=int, default=0, help="直接指定角色台词字数（未传 --dialogue-text 时生效）")
    p_calc.add_argument("--pace", choices=["fast", "normal", "warm"], default="normal", help="角色语速档位：fast=4.2字/s，normal=3.8字/s，warm=3.4字/s")
    p_calc.add_argument("--rate", type=float, default=0.0, help="自定义角色语速（字/秒，覆盖 --pace）")
    p_calc.add_argument("--narration-text", default="", help="本节点错开的独立旁白原文")
    p_calc.add_argument("--narration-chars", type=int, default=0, help="直接指定错开旁白字数")
    p_calc.add_argument("--action-sec", type=float, default=3.0, help="纯动作/调度/听者反应留白秒数（默认 3.0）")
    p_calc.add_argument("--buffer-sec", type=float, default=1.0, help="首尾衔接缓冲秒数（默认 1.0）")
    p_calc.add_argument("--empty-scene", action="store_true", help="是否为纯空景/落版镜头（S1）")
    p_calc.add_argument("--json", action="store_true", help="以 JSON 输出核算结果")

    p_init = sub.add_parser("init", help="初始化项目 gala-pack.json")
    p_init.add_argument("--project", required=True, help="项目名称")
    p_init.add_argument("--company", default="有温度科技有限公司", help="客户或样片公司名称")
    p_init.add_argument("--year", default="2027 羊年", help="年份或生肖届次")
    p_init.add_argument("--theme", default="羊光之下，皆是主角", help="年会主标题口号")
    p_init.add_argument("--plan", choices=["A", "B1", "B2", "a", "b1", "b2"], default="B2", help="方案类型：A公域获客 / B1逼单15s预告 / B2成交全流程手册")
    p_init.add_argument("--style", required=True, help="已确认的视觉画风 S1-S6（无默认；先询问用户）")
    p_init.add_argument("--industry", choices=["tech", "trade"], default="tech", help="预设行业原型（可在生成 JSON 后自由增改）")
    p_init.add_argument("--cast-count", type=int, default=0, help="截取角色数量（0为使用该行业默认全员）")
    p_init.add_argument("--aspect", choices=SUPPORTED_ASPECTS, default="16:9", help="目标画幅（支持 16:9/9:16/21:9/4:3/3:4/1:1）")
    p_init.add_argument("--target-duration", type=int, default=0, help="目标总片长秒数（如 15/30/60/90/135；0 则按方案自动填入默认值）")
    p_init.add_argument("--video-model", default="", help="目标视频模型（默认 magi-2；兼容 seedance-2.0；亦可由 $CS_AIGC_VIDEO_MODEL / $CS_NH_VIDEO_MODEL 或 ~/.config/cs-aigc-video/local-prefs.json（兼容 ~/.config/cs-nh-skill/local-prefs.json）配置）")
    p_init.add_argument("--hot-topic", default="", help="方案A嫁接的当下热点/热梗")
    p_init.add_argument("--out", required=True, help="输出 JSON 文件路径")

    p_render = sub.add_parser("render-prompts", help="校验并编译 gala-pack.json 为全套生图与节点规划 Markdown")
    p_render.add_argument("pack_json", help="输入的 gala-pack.json 路径")
    p_render.add_argument("--out", required=True, help="输出 Markdown 路径")

    args = parser.parse_args()

    if args.cmd == "styles":
        payload = {
            "visual_styles": {k: {"code": v["code"], "name": v["name"], "video_spec": v["video_spec"]} for k, v in STYLES.items()},
            "shot_styles": SHOT_STYLES,
            "industries": list(INDUSTRY_PRESETS.keys()),
            "video_models": VIDEO_MODELS,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print("=== 视觉画风矩阵（S1–S6）===")
            for k, v in STYLES.items():
                print(f"  {k} ({v['code']}): {v['name']} -> {v['video_spec']}")
            print("\n=== MAGI-2 动态节点镜头样式矩阵（S0–S5，4–30s）===")
            for k, v in SHOT_STYLES.items():
                print(f"  {k} ({v['min_sec']}–{v['max_sec']}s): {v['name']} -> {v['desc']}")
        return 0

    if args.cmd == "calc-duration":
        d_chars = count_spoken_chars(args.dialogue_text) if args.dialogue_text else max(0, args.dialogue_chars)
        n_chars = count_spoken_chars(args.narration_text) if args.narration_text else max(0, args.narration_chars)
        res = estimate_node_duration(
            dialogue_chars=d_chars,
            pace=args.pace,
            custom_rate=args.rate if args.rate > 0 else None,
            narration_chars=n_chars,
            action_sec=args.action_sec,
            buffer_sec=args.buffer_sec,
            empty_scene=args.empty_scene,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["overflow_30s"]:
            print(f"[ERROR] 完整台词与动作至少需要 {res['required_duration_sec']} 秒，超过单节点上限；请拆分相邻节点，不能截词或强行压成 30 秒。")
        else:
            print(
                f"定量反推结果：推荐节点时长 = {res['recommended_duration_sec']} 秒（原始核算 {res['raw_total_sec']}s）｜"
                f"推荐镜头样式 = {res['primary_shot_style']}｜最少时间轴段数 K >= {res['min_timeline_stages']}"
            )
        return 1 if res["overflow_30s"] else 0

    if args.cmd == "init":
        pack = build_default_pack(args)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"[OK] 已初始化资产档案：{out_path}（画风={pack['style']}，视频模型={pack['video_model']}，"
            f"目标总片长={pack['target_duration_sec']}s，角色数={len(pack['characters'])}）"
        )
        return 0

    if args.cmd == "render-prompts":
        try:
            pack_path = Path(args.pack_json)
            pack = json.loads(pack_path.read_text(encoding="utf-8"))
            md = render_prompts_markdown(pack)
            findings = review(md, pack_path.name)
            review_gate(findings)
            if findings:
                print("敏感内容待人工复核：" + json.dumps(findings, ensure_ascii=False), file=sys.stderr)
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")
            print(f"[OK] 已编译生图与动态节点清单：{out_path}")
            return 0
        except Exception as exc:
            print(f"[ERROR] 编译失败：{exc}", file=sys.stderr)
            return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
