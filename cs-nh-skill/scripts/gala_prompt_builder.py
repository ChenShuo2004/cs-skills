#!/usr/bin/env python3
"""CS 年会视频提示词生产工具：建档 gala-pack.json（兼容 huichang-skill 角色记忆点）并按 S1-S5 风格编译全套生图提示词。

零第三方依赖，仅做本地文本与 JSON 编译，绝不调用任何生图/生视频 API。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

STYLES: Dict[str, Dict[str, str]] = {
    "S1": {
        "code": "clay-pixar",
        "name": "会长毛毡皮克斯 3D 风",
        "video_spec": "皮克斯式电影级3D手工黏土定格动画，成人漫画比例、毛毡与织物纹理、暖金光影。",
        "image_lock_zh": (
            "画风：皮克斯式电影级 3D 手工黏土与毛毡定格动画风格（Pixar / Laika 电影级角色与微缩场景设计）——"
            "大胆鲜明的成人漫画几何体型剪影比例，有表演力的眉眼与立体雕塑感五官；"
            "高触感真实手工织物微肌理（清晰可见羊毛毡绒毛、粗棒针织罗纹、压纹丝绒光泽与哑光缝线皮革细节），"
            "温暖柔和的次表面散射（SSS）哑光黏土桃米肌肤（鼻尖、耳廓与脸颊带自然暖色血色，绝无油腻塑料反光），"
            "成簇雕塑块面感发丝；柔和电影级暖金轮廓光与地面自然接触投影。"
        ),
        "scene_lock_zh": (
            "画风：皮克斯式电影级 3D 手工黏土与毛毡微缩布景定格动画风格（Pixar / Laika 电影级场景美术）——"
            "高触感手工毛毡、原木纹理、丝绒幕布与黄铜微缩质感，灯光服从场景时段与现场光源，暖金体积光层次丰富，拒绝平面贴图感与油腻塑料反光。"
        ),
        "image_lock_en": (
            "Style: Pixar and Laika feature-film 3D handcrafted claymation and felt stop-motion aesthetic, "
            "stylized adult comic silhouette proportions, expressive sculpted facial features; "
            "tactile miniature fabric micro-textures (fuzzy wool felt, chunky knit weave, crushed velvet, matte leather), "
            "warm matte clay-like SSS skin with subtle rosy blush (zero glossy plastic shine); chunky sculpted hair locks; "
            "warm cinematic rim lighting and grounded contact shadows."
        ),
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

    return {
        "schema_version": 2,
        "video_mode": "multimodal_reference",
        "shots": [],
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
        f"- 上下两排排布整齐，人物之间留白充足、不重叠、不裁切；严禁出现任何文字、姓名、标签、边框、分隔线或水印。\n\n"
        f"{style_meta['image_lock_zh']}"
    )


def render_prompts_markdown(pack: Dict[str, Any]) -> str:
    style_meta = pack["style_meta"]
    lines: List[str] = [
        f"# {pack['project']} · 全套生图资产提示词清单（零积分预编译版）",
        "",
        f"- **所属方案**：`{pack['plan']}` ｜ **视觉画风**：`{pack['style']} {style_meta['name']}` ｜ **目标画幅**：`{pack['aspect']}`",
        f"- **企业与主题**：`{pack['company']}` — 《{pack['year']} · {pack['theme']}》",
    ]
    if pack.get("hot_topic"):
        lines.append(f"- **嫁接热点锚点**：{pack['hot_topic']}")
    lines.extend(
        [
            "- **按需生图声明**：本文件仅提供可直接复制的生图提示词与资产规划，尚未调用任何生图模型消耗额度。",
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

    lines.extend(["---", "", "## 人物入景分镜图生产（按锁稿镜头填写 shots 后编译）", "",
                  "先审角色与空景母版，再按镜号生成人物入景图；参考图不绑定首尾帧，不依赖上一段视频。",
                  "shots 字段：id、scene_id、character_ids、costume（work/gala）、blocking、action、camera、file。",
                  "每张生成后将真实路径、版本、依赖和审核状态写入 asset-manifest.json。", ""])
    chars = {c["id"]: c for c in pack.get("characters", [])}
    scenes = {sc["id"]: sc for sc in pack.get("scenes", [])}
    for shot in pack.get("shots", []):
        scene = scenes[shot["scene_id"]]
        costume = shot["costume"]
        if costume not in ("work", "gala"):
            raise ValueError(f"{shot['id']}: costume 必须为 work 或 gala")
        cast = [chars[cid] for cid in shot["character_ids"]]
        if not cast:
            raise ValueError(f"{shot['id']}: 人物入景图必须指定 character_ids")
        cast_desc = "；".join(f"{c['id']} {c['role']}，穿{c[costume + '_outfit']}" for c in cast)
        lines.extend([
            f"### {shot['id']}（建议文件名：`{shot['file']}`）",
            f"- 依赖：{scene['id']} + {', '.join(shot['character_ids'])}；审核状态：planned",
            "```text",
            f"{pack['aspect']} 人物入景分镜场景图。以已审空景 {scene['file']} 锁定空间结构与光向；"
            f"以已审角色双造型图锁定身份与体型：{cast_desc}。共{len(cast)}人。",
            f"站位与视线：{shot['blocking']}。当前动作：{shot['action']}。景别与机位：{shot['camera']}。",
            "保持人物透视、接触阴影与光照一致，为后续动作和运镜留白；禁止三视图拼贴、额外人物、文字、水印。这是表演参考，不是指定起止帧。",
            style_meta['scene_lock_zh'], "```", "",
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

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="CS 年会视频资产建档与多风格生图提示词编译器")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_styles = sub.add_parser("styles", help="列出内置 S1-S5 视觉风格与行业原型")
    p_styles.add_argument("--json", action="store_true", help="以 JSON 输出")

    p_init = sub.add_parser("init", help="初始化项目 gala-pack.json")
    p_init.add_argument("--project", required=True, help="项目名称")
    p_init.add_argument("--company", default="有温度科技有限公司", help="客户或样片公司名称")
    p_init.add_argument("--year", default="2027 羊年", help="年份或生肖届次")
    p_init.add_argument("--theme", default="羊光之下，皆是主角", help="年会主标题口号")
    p_init.add_argument("--plan", choices=["A", "B1", "B2", "a", "b1", "b2"], default="B2", help="方案类型：A公域获客 / B1逼单Demo / B2成交全流程手册")
    p_init.add_argument("--style", default="S1", help="视觉风格 S1-S5")
    p_init.add_argument("--industry", choices=["tech", "trade"], default="tech", help="预设行业原型（可在生成 JSON 后自由增改）")
    p_init.add_argument("--cast-count", type=int, default=0, help="截取角色数量（0为使用该行业默认全员）")
    p_init.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9", help="目标画幅")
    p_init.add_argument("--hot-topic", default="", help="方案A嫁接的当下热点/热梗")
    p_init.add_argument("--out", required=True, help="输出 JSON 文件路径")

    p_render = sub.add_parser("render-prompts", help="将 gala-pack.json 编译为全套生图提示词 Markdown")
    p_render.add_argument("pack_json", help="输入的 gala-pack.json 路径")
    p_render.add_argument("--out", required=True, help="输出 Markdown 路径")

    args = parser.parse_args()

    if args.cmd == "styles":
        payload = {
            "styles": {k: {"code": v["code"], "name": v["name"], "video_spec": v["video_spec"]} for k, v in STYLES.items()},
            "industries": list(INDUSTRY_PRESETS.keys()),
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for k, v in STYLES.items():
                print(f"{k} ({v['code']}): {v['name']} -> {v['video_spec']}")
        return 0

    if args.cmd == "init":
        pack = build_default_pack(args)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] 已初始化资产档案：{out_path}（风格={pack['style']}，角色数={len(pack['characters'])}）")
        return 0

    if args.cmd == "render-prompts":
        pack_path = Path(args.pack_json)
        pack = json.loads(pack_path.read_text(encoding="utf-8"))
        md = render_prompts_markdown(pack)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"[OK] 已编译生图提示词清单：{out_path}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
