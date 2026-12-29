#!/usr/bin/env python3
"""cs-aigc-video 自检回归套件：测试通用内核 core 与三大题材包（biography / leadgen / gala）的资产建档、定量时长反推、MAGI-2（4–30s）9+1 模块 SOP 正负样本校验、A4 PDF 三件套、DOCX 导出与传记字幕清洗。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SKILL_ROOT = BASE_DIR.parent
SCRIPTS_DIR = BASE_DIR / "scripts"
GALA_DIR = SKILL_ROOT / "packs" / "gala"
LEADGEN_DIR = SKILL_ROOT / "packs" / "leadgen"
BIO_DIR = SKILL_ROOT / "packs" / "biography"


def run_cmd(cmd: list[str], expect_code: int = 0) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != expect_code:
        raise AssertionError(
            f"命令退出码不符（期望 {expect_code}，实际 {proc.returncode}）：{' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def main() -> int:
    for suite in (
        "test_shot_plan.py",
        "test_director_book.py",
        "test_animatic.py",
        "test_asset_plan.py",
        "test_compile_video.py",
        "test_video_risk.py",
        "test_character_memory.py",
        "test_project.py",
        "test_film_review.py",
        "test_speech_integrity.py",
        "test_prompt_review.py",
        "test_lint_skill.py",
        "test_bio_srt_cleaner.py",
    ):
        run_cmd([sys.executable, "-m", "unittest", "discover", "-s", str(SCRIPTS_DIR), "-p", suite])
    print("1. 检查核心文件完整性（含 MAGI-2 动态节点规范与 9+1 模块模板）...")
    required_files = [
        SKILL_ROOT / "SKILL.md",
        SKILL_ROOT / "agents" / "openai.yaml",
        BASE_DIR / "references" / "magi2-dynamic-nodes.md",
        BASE_DIR / "references" / "speech-production.md",
        SCRIPTS_DIR / "speech_integrity.py",
        BASE_DIR / "templates" / "magi2-node-prompt.md",
        BASE_DIR / "references" / "style-matrix.md",
        BASE_DIR / "references" / "scene-production.md",
        BASE_DIR / "references" / "character-views.md",
        BASE_DIR / "references" / "pdf-delivery-standard.md",
        BASE_DIR / "references" / "client-script-intake.md",
        BASE_DIR / "references" / "business-flow.md",
        SCRIPTS_DIR / "client_qa.py",
        SCRIPTS_DIR / "blocking_map.py",
        SCRIPTS_DIR / "export_pdf_bible.py",
        SCRIPTS_DIR / "gala_prompt_builder.py",
        SCRIPTS_DIR / "validate_gala_sop.py",
        SCRIPTS_DIR / "export_docx.py",
        SCRIPTS_DIR / "lint_skill.py",
        SCRIPTS_DIR / "config_paths.py",
        GALA_DIR / "pack.md",
        GALA_DIR / "industry-archetypes.md",
        GALA_DIR / "sop-yangguang-standard.md",
        GALA_DIR / "examples" / "delivery-sop-sample.md",
        GALA_DIR / "examples" / "delivery-sop-speech-ledger.json",
        LEADGEN_DIR / "pack.md",
        LEADGEN_DIR / "leadgen-hot-playbooks.md",
        LEADGEN_DIR / "examples" / "leadgen-hot-sample.md",
        LEADGEN_DIR / "examples" / "leadgen-hot-speech-ledger.json",
        BIO_DIR / "pack.md",
        BIO_DIR / "templates" / "biography-fact-sheet.md",
        BIO_DIR / "templates" / "audio-subtitle-sync.md",
        BIO_DIR / "scripts" / "bio_srt_cleaner.py",
    ]
    for rf in required_files:
        assert rf.exists() and rf.stat().st_size > 100, f"缺失或空文件：{rf}"

    builder = BASE_DIR / "styles" / "huichang-pixar" / "scripts" / "build_prompt.py"
    for mode in ("sheet", "dual", "scene"):
        result = run_cmd([sys.executable, str(builder), "角色", "--mode", mode,
                          "--character-features", "瘦高、卷发", "--json"])
        prompt = json.loads(result.stdout)["prompt_zh"]
        assert "瘦高、卷发" in prompt
        assert prompt.count("纯侧90°") == (0 if mode == "scene" else 1), mode

    print("2. 测试 S1-S6 视觉画风建档、默认 MAGI-2（4–30s）、语速定量反推与 video_nodes 闭合编译...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 未选风格时拒绝建档，不能静默生成 S1 项目。
        missing_style_pack = tmp_path / "missing-style.json"
        rejected = run_cmd([
            sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"),
            "init", "--project", "未确认风格", "--out", str(missing_style_pack),
        ], expect_code=2)
        assert "--style" in rejected.stderr and not missing_style_pack.exists()

        # 2a. 测试语速定量反推 calc-duration
        calc_proc = run_cmd([
            sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"),
            "calc-duration",
            "--dialogue-text", "这一年每一场硬仗都是大家拼出来的，这份荣耀属于在场每一个人！",
            "--pace", "warm",
            "--action-sec", "15",
            "--buffer-sec", "1.5",
            "--json",
        ])
        calc_res = json.loads(calc_proc.stdout)
        assert 23 <= calc_res["recommended_duration_sec"] <= 30, calc_res
        assert "S4" in calc_res["recommended_shot_styles"], calc_res
        assert calc_res["min_timeline_stages"] >= 4 and calc_res["requires_blocking_map"] is True, calc_res

        for style in ["S1", "S2", "S3", "S4", "S5", "S6"]:
            pack_file = tmp_path / f"pack_{style}.json"
            md_file = tmp_path / f"prompts_{style}.md"
            run_cmd(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "gala_prompt_builder.py"),
                    "init",
                    "--project",
                    f"测试年会_{style}",
                    "--plan",
                    "B2",
                    "--style",
                    style,
                    "--aspect",
                    "21:9" if style == "S4" else ("4:3" if style == "S5" else "16:9"),
                    "--industry",
                    "trade" if style == "S2" else "tech",
                    "--out",
                    str(pack_file),
                ]
            )
            data = json.loads(pack_file.read_text(encoding="utf-8"))
            assert data["style"] == style and len(data["characters"]) >= 4
            assert data["video_model"] == "MAGI-2"
            assert data["video_model_meta"]["capability_duration_range"] == [4, 30]
            assert data["video_model_meta"]["duration_range"] == [4, 30]
            assert data["video_model_meta"]["max_ref_images"] == 10
            assert data["target_duration_sec"] == 60

            data["shots"] = [
                {
                    "id": "SH01",
                    "scene_id": data["scenes"][0]["id"],
                    "character_ids": [data["characters"][0]["id"]],
                    "costume": "work",
                    "blocking": "老板居左看向右侧门口",
                    "action": "放下文件起身",
                    "camera": "平视中景",
                    "file": "sh01_v1.png",
                }
            ]
            data["blocking_maps"] = [
                {
                    "id": "D01",
                    "scene_id": data["scenes"][0]["id"],
                    "title": "办公室场景地图",
                    "routes": "C1从A走向C",
                    "camera_move": "Cam A跟拍至Cam B",
                }
            ]
            data["video_nodes"] = [
                {"id": "N01", "shot_style": "S1", "duration_sec": 5, "scene_id": data["scenes"][0]["id"], "empty_scene": True, "character_ids": [], "summary": "定场空景"},
                {"id": "N02", "shot_style": "S3", "duration_sec": 17, "scene_id": data["scenes"][0]["id"], "blocking_map_id": "D01", "character_ids": [data["characters"][0]["id"]], "summary": "办公登场"},
                {"id": "N03", "shot_style": "S2", "duration_sec": 10, "scene_id": data["scenes"][1]["id"], "character_ids": [data["characters"][0]["id"]], "summary": "宫格变装"},
                {"id": "N04", "shot_style": "S4", "duration_sec": 23, "scene_id": data["scenes"][1]["id"], "blocking_map_id": "D01", "character_ids": [data["characters"][0]["id"]], "summary": "盛典高潮"},
                {"id": "N05", "shot_style": "S1", "duration_sec": 5, "scene_id": data["scenes"][1]["id"], "empty_scene": True, "character_ids": [], "summary": "主视觉落版"},
            ]
            pack_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)])
            rendered = md_file.read_text(encoding="utf-8")
            if style == "S1":
                assert "细密短绒" in rendered.split("人物入景分镜场景图。")[-1].split("```")[0]
                assert "群像错拍表演" in rendered and "金属边缘" in rendered
            else:
                assert "细密短绒" not in rendered
            if style == "S6":
                assert data["style_meta"]["code"] == "warm-ccd"
                for key in ("image_lock_zh", "scene_lock_zh", "video_spec"):
                    assert data["style_meta"][key] in rendered
            assert "3:4 竖版上下双栏角色换装三视图" in rendered
            assert "后期三行定格文案" in rendered
            assert "老板居左看向右侧门口" in rendered and "sh01_v1.png" in rendered
            assert "∑T_i = 60 秒" in rendered
            assert data["video_mode"] == "multimodal_reference"

            # 测试 video_nodes 未闭合与纯空景误挂人物报错拦截
            bad_unclosed = json.loads(json.dumps(data))
            bad_unclosed["video_nodes"][0]["duration_sec"] = 6  # 合计变 61 != 60
            pack_file.write_text(json.dumps(bad_unclosed, ensure_ascii=False), encoding="utf-8")
            unclosed_proc = run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)], expect_code=1)
            assert "未闭合" in unclosed_proc.stderr

            bad_empty_cast = json.loads(json.dumps(data))
            bad_empty_cast["video_nodes"][0]["character_ids"] = [data["characters"][0]["id"]]
            pack_file.write_text(json.dumps(bad_empty_cast, ensure_ascii=False), encoding="utf-8")
            empty_proc = run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)], expect_code=1)
            assert "纯空景节点" in empty_proc.stderr

            # 缺少真实依赖必须报错
            data["shots"][0]["scene_id"] = "missing_scene"
            pack_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            run_cmd([sys.executable, str(SCRIPTS_DIR / "gala_prompt_builder.py"), "render-prompts", str(pack_file), "--out", str(md_file)], expect_code=1)

        print("3. 测试方案 A（30s 闭合）与方案 B（60s 闭合）基准样例的 MAGI-2 9+1 模块自动校验（正样本必须 0 Error & 0 Warning）...")
        expected_totals = {
            LEADGEN_DIR / "examples" / "leadgen-hot-sample.md": (30, [4, 26]),
            GALA_DIR / "examples" / "delivery-sop-sample.md": (60, [5, 17, 10, 23, 5]),
        }
        for sample, (exp_tot, exp_durs) in expected_totals.items():
            ledger_file = sample.with_name(sample.name.replace("-sample.md", "-speech-ledger.json"))
            res = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate_gala_sop.py"), str(sample), "--speech-ledger", str(ledger_file), "--json"])
            report = json.loads(res.stdout)
            assert report["status"] == "PASS" and report["error_count"] == 0, f"正样本未通过校验：{report}"
            assert report["warning_count"] == 0, f"基准正样本不应存在 Warning：{report}"
            assert report["video_model"] == "magi-2", report
            assert report["total_duration_sec"] == exp_tot and report["node_durations_sec"] == exp_durs, report
            assert report["duration_closed"] is True, report
            assert report["speech_coverage"] == "verified", report

        print("3a. 台词全文与原稿覆盖正负样本回归...")
        run_cmd([sys.executable, str(SCRIPTS_DIR / "test_speech_integrity.py")])

        print("3b. 验证 S5（30 秒上限 · 6 段锚点）正样本通过与各项 9+1 模块负样本精准拦截...")
        sys.path.insert(0, str(SCRIPTS_DIR))
        from validate_gala_sop import validate_markdown

        s5_30s_ok = (
            "- **目标总片长**：**30 秒**\n\n"
            "### 节点 N01｜史诗一镜到底高潮（30 秒 · S5）\n"
            "```text\n"
            "【节点元数据】\n"
            "节点编号：N01\n"
            "戏剧段落：终章史诗高潮\n"
            "镜头样式：S5｜史诗一镜到底 / 高潮重头大戏\n"
            "模型与规格：MAGI-2｜1080p 25fps｜画幅：16:9｜时长：30 秒\n"
            "前后衔接：开篇工位走廊起幅 → 末帧推门步入主舞台举杯定格\n\n"
            "【参考素材】\n"
            + "\n".join(f"@图{i}：角色{i}双造型三视图（下半部分·礼服）" for i in range(1, 9))
            + "\n@图9：走廊连通宴会厅空景母版\n"
            "@图10：走廊→大门→主舞台 @场景地图 纯净版（仅作空间布局与机位动线参照，不直接入成片）\n\n"
            "【整体设定】\n"
            "风格：S2 好莱坞黑金商业实拍风\n画幅：16:9\n时长：30 秒\n色调与光线：琥珀暖金体积光\n整体氛围：震撼沸腾\n\n"
            "【场景】\n走廊直通宴会厅主舞台，空间布局参照 @图9 与 @图10，全程保持物理连通空间。\n\n"
            "【角色】\n8 位核心团队成员外形分别参照 @图1至@图8 下半部分盛典礼服，情绪激昂。\n\n"
            "【镜头时间轴】\n"
            "调度模式：全程一镜到底连续调度\n"
            "0–5 秒｜起幅承接：开篇起幅｜中景跟拍 / 沿 @图10 点位 A 前行 / @图1至@图4 率先迈步汇合\n"
            "5–10 秒｜衔接方式：一镜平滑汇流｜中全景 / 沿 @图10 点位 B 推进 / @图5至@图8 汇入队伍走向鎏金大门\n"
            "10–15 秒｜衔接方式：一镜推门开阔｜全景 / 穿过 @图10 大门 / 宴会厅璀璨追光点亮全场\n"
            "15–20 秒｜衔接方式：一镜贴近主角｜中近景 / 舞台前缘 / @图1 老板转身温情致辞\n"
            "20–25 秒｜衔接方式：一镜环绕登台｜中全景 / 迈上主舞台 / 八人并肩举起香槟杯\n"
            "25–30 秒｜衔接方式：一镜微退定格｜大全景 / 舞台正前 / 全员齐喊口号礼花绽放 / 结束画面：全员举杯定格于金色礼花之下\n\n"
            "【角色台词】\n"
            "语言：普通话\n"
            "15.5–19.5 秒｜老板 / 对全员 / 台词：“感谢大家这一年的并肩作战，今夜荣耀属于你们！” / 语气：深情昂扬 / 表达：沉稳有力 / 表演：举杯致敬 / 对方反应：众人微笑点头\n"
            "25.0–29.0 秒｜全员 / 对镜头 / 台词：“新的一年，再创辉煌！” / 语气：洪亮 / 表达：铿锵齐整 / 表演：高举酒杯\n\n"
            "【旁白】\n"
            "磁性男中音 / 电影叙事 / 克制温暖 / 3.9字/秒\n"
            "1.0–6.0 秒｜旁白：“穿过无数个挑灯夜战的长廊，终于迎来属于我们的主场。”\n\n"
            "【声音设计】\n"
            "背景音乐：恢弘交响乐渐强 ｜ 环境音：大厅混响 ｜ 动作拟音：脚步与碰杯声 ｜ 特殊音效：推门与礼花轰鸣 ｜ 声音空间与层次：远近分明。\n\n"
            "【约束】\n"
            "1. 【本镜专属禁忌】：@图10 场景地图仅作走位参照，成片严禁出现俯视平面地图、圆点、虚线圆、箭头或标注；严禁串回办公装。\n"
            "2. 30 秒长镜头后半程严禁发生角色脸部、体型与礼服漂移，角色外貌声音全程一致。\n"
            "3. 空间光源一致，不出现字幕、水印、Logo，避免画面闪烁、变形、穿模或瞬移，结尾保持举杯画面预留衔接。\n"
            "```\n"
        )
        errs, warns, summ = validate_markdown(s5_30s_ok)
        assert not errs, f"30s S5 满配正样本应通过：{errs}"
        assert summ["node_durations_sec"] == [30] and summ["duration_closed"] is True

        # 负样本 A：超过 30 秒上限（31 秒）
        errs_31, _, _ = validate_markdown(
            s5_30s_ok.replace("30 秒", "31 秒").replace("25–30 秒", "38–31 秒")
        )
        assert any("4 <= T <= 30" in e for e in errs_31), errs_31

        # 负样本 B：非整数秒（12.5 秒）
        errs_dec, _, _ = validate_markdown(
            s5_30s_ok.replace("30 秒", "12.5 秒").replace("S5｜", "S3｜").replace("25–30 秒", "38–12.5 秒")
        )
        assert any("整数秒" in e for e in errs_dec), errs_dec

        # 负样本 C：T > 20s（30s）只粗写 3 段镜头时间轴
        bad_3stage = s5_30s_ok.replace(
            "0–5 秒｜起幅承接：开篇起幅｜中景跟拍 / 沿 @图10 点位 A 前行 / @图1至@图4 率先迈步汇合\n"
            "5–10 秒｜衔接方式：一镜平滑汇流｜中全景 / 沿 @图10 点位 B 推进 / @图5至@图8 汇入队伍走向鎏金大门\n"
            "10–15 秒｜衔接方式：一镜推门开阔｜全景 / 穿过 @图10 大门 / 宴会厅璀璨追光点亮全场\n"
            "15–20 秒｜衔接方式：一镜贴近主角｜中近景 / 舞台前缘 / @图1 老板转身温情致辞\n"
            "20–25 秒｜衔接方式：一镜环绕登台｜中全景 / 迈上主舞台 / 八人并肩举起香槟杯\n"
            "25–30 秒｜衔接方式：一镜微退定格｜大全景 / 舞台正前 / 全员齐喊口号礼花绽放 / 结束画面：全员举杯定格于金色礼花之下",
            "0–10 秒｜起幅承接：开篇起幅｜走廊汇合 @图1至@图8 参照 @图10\n"
            "10–20 秒｜衔接方式：推门致辞｜步入 @图9 舞台老板讲话\n"
            "20–30 秒｜衔接方式：举杯高潮｜齐喊口号 / 结束画面：全员举杯",
        )
        errs_3st, _, _ = validate_markdown(bad_3stage)
        assert any("防漂移铁律" in e for e in errs_3st), errs_3st

        # 负样本 D：台词与旁白时间重叠
        errs_overlap, _, _ = validate_markdown(
            s5_30s_ok.replace("1.0–6.0 秒｜旁白：", "16.0–19.0 秒｜旁白：")
        )
        assert any("时间段重叠" in e for e in errs_overlap), errs_overlap

        # 负样本 E：无对白折叠为“无”却残留“口型精准同步”引导词 + S1 纯空景误挂人物参考图
        sample_b_text = (GALA_DIR / "examples" / "delivery-sop-sample.md").read_text(encoding="utf-8")
        errs_fold, _, _ = validate_markdown(
            sample_b_text.replace(
                "无（纯空景无人镜头，全程无任何角色说话）。",
                "无（纯空景镜头，角色口型与台词精准同步）。",
            )
        )
        assert any("残留『口型同步』" in e for e in errs_fold), errs_fold

        errs_empty_char, _, _ = validate_markdown(
            sample_b_text.replace(
                "@图1：温暖创意办公室全景无人空景母版（s01_office_panorama.png，锁定原木工位群、中央宽敞过道与右侧夕照落地窗）",
                "@图1：温暖创意办公室全景无人空景母版\n@图2：老板双造型三视图（上半部分）",
            )
        )
        assert any("纯空景/无人出场节点严禁挂载人物参考图" in e for e in errs_empty_char), errs_empty_char

        # 负样本 F：总片长未闭合（声明 60 秒，但节点改成了 8 秒 -> 合计 63 秒）
        errs_closure, _, _ = validate_markdown(
            sample_b_text.replace("时长：5 秒", "时长：6 秒", 2).replace("2.5–5 秒", "2.5–6 秒", 1)
        )
        assert any("未闭合" in e for e in errs_closure), errs_closure

        # 负样本 G：机械切分全片 15s + 15s 平分拦截 + 缺少置顶【本镜专属禁忌】拦截
        sample_a_text = (LEADGEN_DIR / "examples" / "leadgen-hot-sample.md").read_text(encoding="utf-8")
        errs_no_top, _, _ = validate_markdown(sample_a_text.replace("1. 【本镜专属禁忌】：", "1. 普通约束："))
        assert any("置顶『1. 【本镜专属禁忌】" in e for e in errs_no_top), errs_no_top

        mech_15_md = (
            "- **目标总片长**：**30 秒**\n\n"
            "### 节点 N01\n```text\n"
            "【节点元数据】\n节点编号：N01\n镜头样式：S3｜标准叙事\n模型与规格：MAGI-2｜1080p 25fps｜16:9｜时长：15 秒\n前后衔接：开篇→下段\n"
            "【参考素材】\n@图1：办公室空景\n"
            "【整体设定】\n风格：S1\n画幅：16:9\n时长：15 秒\n"
            "【场景】\n参照 @图1。\n【角色】\n无（纯空景）。\n"
            "【镜头时间轴】\n0–15 秒｜起幅承接：开篇｜推镜 / 结束画面：定格\n"
            "【角色台词】\n无。\n【旁白】\n无。\n【声音设计】\n轻音乐。\n"
            "【约束】\n1. 【本镜专属禁忌】：无人。 2. 一致、无水印、无闪烁、结尾保持。\n```\n"
            "### 节点 N02\n```text\n"
            "【节点元数据】\n节点编号：N02\n镜头样式：S3｜标准叙事\n模型与规格：MAGI-2｜1080p 25fps｜16:9｜时长：15 秒\n前后衔接：承接上段→收尾\n"
            "【参考素材】\n@图1：舞台空景\n"
            "【整体设定】\n风格：S1\n画幅：16:9\n时长：15 秒\n"
            "【场景】\n参照 @图1。\n【角色】\n无（纯空景）。\n"
            "【镜头时间轴】\n0–15 秒｜起幅承接：承接｜拉镜 / 结束画面：定格\n"
            "【角色台词】\n无。\n【旁白】\n无。\n【声音设计】\n交响乐。\n"
            "【约束】\n1. 【本镜专属禁忌】：无人。 2. 一致、无水印、无闪烁、结尾保持。\n```\n"
        )
        errs_mech, _, _ = validate_markdown(mech_15_md)
        assert any("机械固定为 15 秒平分" in e for e in errs_mech), errs_mech

        # 负样本 H：首尾帧接力、超过 10 张 refImages、未裁切连环格、场景地图漏防污染、导流违禁词
        errs_tail, _, _ = validate_markdown(sample_b_text.replace("盛典红毯迎宾长廊空景母版", "上一节点尾帧截图"))
        assert any("截图接力" in e for e in errs_tail), errs_tail

        errs_11refs, _, _ = validate_markdown(
            s5_30s_ok.replace("@图10：走廊→大门→主舞台", "@图10：道具参考\n@图11：走廊→大门→主舞台").replace("参照 @图9 与 @图10", "参照 @图9、@图10 与 @图11")
        )
        assert any("硬上限为 10 张" in e for e in errs_11refs), errs_11refs

        errs_sheet, _, _ = validate_markdown(
            sample_a_text.replace("惨白会议室四人尴尬站白墙入景参考图", "惨白会议室移动连环格（未裁切1x3）")
        )
        assert any("未裁切的移动连环格" in e for e in errs_sheet), errs_sheet

        errs_pollute, _, _ = validate_markdown(
            sample_a_text.replace("成片中严禁出现俯视平面地图、彩色圆点、虚线圆、路线箭头或字母标签；", "")
        )
        assert any("场景地图" in e and "污染" in e for e in errs_pollute), errs_pollute

        print("4. 测试综合负样本 CLI 退出码拦截（跳号、悬空引用、双造型漏上下半区、导流违禁词）...")
        bad_md = tmp_path / "bad_sop.md"
        bad_md.write_text(
            "# 错误测试节点\n"
            "```text\n"
            "【节点元数据】\n节点编号：N01\n镜头样式：S0｜极速闪切\n模型与规格：MAGI-2｜16:9｜时长：50 秒\n"
            "【参考素材】\n@图1：办公室全景\n@图3：老板双造型三视图\n"
            "【整体设定】\n风格：S1\n画幅：9:16\n时长：50 秒\n"
            "【场景】\n办公室 @图1。\n【角色】\n老板 @图3，切 @图9。\n"
            "【镜头时间轴】\n0–10 秒｜老板走出来\n"
            "【角色台词】\n无（角色口型精准同步）。\n"
            "【旁白】\n无。\n【声音设计】\n音乐。\n【约束】\n普通限制。\n```\n"
            "| 0-3s | 扫码领优惠价加微信 | 导流 |\n",
            encoding="utf-8",
        )
        neg_res = run_cmd([sys.executable, str(SCRIPTS_DIR / "validate_gala_sop.py"), str(bad_md), "--json"], expect_code=1)
        neg_report = json.loads(neg_res.stdout)
        assert neg_report["status"] == "FAIL" and neg_report["error_count"] >= 7, f"负样本拦截不足：{neg_report}"

        print("5. 测试 .docx Word 制作手册导出...")
        out_docx = tmp_path / "羊光之下样例手册.docx"
        run_cmd(
            [
                sys.executable,
                str(SCRIPTS_DIR / "export_docx.py"),
                str(GALA_DIR / "examples" / "delivery-sop-sample.md"),
                "--out",
                str(out_docx),
            ]
        )
        assert out_docx.exists() and out_docx.stat().st_size > 2000
        with zipfile.ZipFile(out_docx, "r") as zf:
            xml_text = zf.read("word/document.xml").decode("utf-8", errors="ignore")
            assert "羊光之下" in xml_text and "OUTPUT" in xml_text and "节点元数据" in xml_text

        print("6. 测试 A4 审校与制作手册 PDF 三件套导出、双主题、导出的 MD 通过 SOP 校验及节点时长闭合负样本拦截...")
        exporter = str(SCRIPTS_DIR / "export_pdf_bible.py")
        for theme, tdur in [("editorial-warm", 60), ("luxury-noir", 90)]:
            bible_json = tmp_path / f"bible_{theme}.json"
            out_md = tmp_path / f"bible_{theme}.md"
            out_html = tmp_path / f"bible_{theme}.html"
            out_pdf = tmp_path / f"bible_{theme}.pdf"
            out_sheet = tmp_path / f"bible_{theme}_sheet.jpg"
            run_cmd(
                [
                    sys.executable,
                    exporter,
                    "init",
                    "--title",
                    "智启新程，共赴华章",
                    "--org",
                    "星辰科技 · 2027 迎春年会",
                    "--theme",
                    theme,
                    "--version",
                    "v1.0",
                    "--target-duration",
                    str(tdur),
                    "--out",
                    str(bible_json),
                ]
            )
            cmd = [
                sys.executable,
                exporter,
                "build",
                str(bible_json),
                "--out-md",
                str(out_md),
                "--out-html",
                str(out_html),
            ]
            if theme == "editorial-warm":
                cmd += ["--out-pdf", str(out_pdf), "--contact-sheet", str(out_sheet), "--cols", "4"]
            else:
                cmd += ["--skip-pdf"]
            run_cmd(cmd)
            assert out_md.exists() and "智启新程，共赴华章" in out_md.read_text(encoding="utf-8")
            assert out_html.exists() and "img-placeholder" in out_html.read_text(encoding="utf-8")
            if theme == "editorial-warm":
                assert out_pdf.exists() and out_pdf.read_bytes().startswith(b"%PDF-") and out_pdf.stat().st_size > 10000
                assert out_sheet.exists() and out_sheet.stat().st_size > 5000
                # 验证 PDF 导出的 Markdown 中 PART 05 示例节点同样通过 validate_gala_sop.py 节点单镜校验（不传总片长因 PART 05 示例仅含 2 个代表节点）
                md_part5_errs, _, _ = validate_markdown(out_md.read_text(encoding="utf-8"))
                assert not md_part5_errs, f"PDF 导出的 MD 示例节点应 0 Error 通过：{md_part5_errs}"

        # PDF 正则防残留拦截
        bad_json = tmp_path / "bad_bible.json"
        base_payload = json.loads((tmp_path / "bible_editorial-warm.json").read_text(encoding="utf-8"))
        bad_payload = json.loads(json.dumps(base_payload))
        bad_payload["meta"]["brief"] += " 残留旧词TODO_REPLACE_ME"
        bad_json.write_text(json.dumps(bad_payload, ensure_ascii=False), encoding="utf-8")
        bad_proc = run_cmd([sys.executable, exporter, "build", str(bad_json), "--skip-pdf"], expect_code=1)
        assert "命中禁止残留规则" in bad_proc.stderr

        # PDF 分镜总表时长未闭合、超 30s、全 15s 机械平分负样本拦截
        dur_negatives = [
            ("总片长未闭合", lambda d: d["part4"]["storyboard_rows"][0].__setitem__(2, "7s")),
            ("单节点超过30s", lambda d: (d["part4"]["storyboard_rows"][4].__setitem__(2, "48s"), d["meta"].__setitem__("target_duration_sec", 84))),
            ("非整数秒", lambda d: d["part4"]["storyboard_rows"][0].__setitem__(2, "4.5s")),
            ("机械全15s平分", lambda d: (
                d["meta"].__setitem__("target_duration_sec", 60),
                d["part4"].__setitem__("storyboard_rows", [
                    ["N01", "0:00-0:15", "15s", "S3", "a", "b", "c", "ok"],
                    ["N02", "0:15-0:30", "15s", "S3", "a", "b", "c", "ok"],
                    ["N03", "0:30-0:45", "15s", "S3", "a", "b", "c", "ok"],
                    ["N04", "0:45-1:00", "15s", "S3", "a", "b", "c", "ok"],
                ]),
            )),
        ]
        for label, mutate in dur_negatives:
            neg_d = json.loads(json.dumps(base_payload))
            mutate(neg_d)
            neg_d_path = tmp_path / "bad_dur_bible.json"
            neg_d_path.write_text(json.dumps(neg_d, ensure_ascii=False), encoding="utf-8")
            p_neg = run_cmd([sys.executable, exporter, "build", str(neg_d_path), "--skip-pdf"], expect_code=1)
            assert "视频节点动态时长与闭合校验未通过" in p_neg.stderr, f"PDF 时长负样本未拦截：{label}\n{p_neg.stderr}"

        print("7. 测试 PDF 客户疑问与需求确认页（私有规则载入、缺失降级与负样本拦截）...")
        assert base_payload.get("client_qa", {}).get("questions"), "init 模板应包含 client_qa 示例"
        rules_json = tmp_path / "rules.json"
        rules_json.write_text(json.dumps({
            "delivery": {"external": "整体交付周期预计 5—14 天", "production": "资产确认后 3—7 天出初稿"},
            "revision_policy": {"summary": "两轮约定范围内修改", "batch_rule": "每轮集中提交", "open_issue": "轮次口径待统一"},
            "customer_notice": ["如需变更已确认内容，额外费用及交付时间另行沟通。"],
            "screen_adapt_options": [{"name": "画面填充", "desc": "两侧补充"}, {"name": "画面裁剪", "desc": "确认损失"}],
            "rework_fees": {"note": "建议定价", "rows": [["人物重新制作", "更换照片", "按人核价"]]},
        }, ensure_ascii=False), encoding="utf-8")
        qa_payload = json.loads(json.dumps(base_payload))
        qa_payload["client_qa"]["show_rework_fees"] = True
        qa_json = tmp_path / "qa.json"
        qa_json.write_text(json.dumps(qa_payload, ensure_ascii=False), encoding="utf-8")
        qa_html = tmp_path / "qa.html"
        qa_md = tmp_path / "qa.md"
        proc = run_cmd([sys.executable, exporter, "build", str(qa_json), "--rules", str(rules_json),
                        "--skip-pdf", "--out-html", str(qa_html), "--out-md", str(qa_md)])
        html_txt = qa_html.read_text(encoding="utf-8")
        for needle in ("客户疑问与需求确认", "★ Q1", "确认前我们不报最终价", "返工收费参考", "两轮约定范围内修改", "客户确认人"):
            assert needle in html_txt, f"客户疑问页缺少：{needle}"
        assert "轮次口径待统一" in proc.stderr, "规则口径未统一时应输出 WARN"
        assert "PART 00｜客户疑问与需求确认" in qa_md.read_text(encoding="utf-8")

        proc = run_cmd([sys.executable, exporter, "build", str(qa_json), "--rules", "none",
                        "--skip-pdf", "--out-html", str(qa_html)])
        assert "以报价单/合同为准（待补）" in qa_html.read_text(encoding="utf-8")
        assert "未找到业务规则文件" in proc.stderr

        negatives = [
            ("已确认缺确认人", lambda d: d["client_qa"]["questions"][0].update(status="已确认", answer="选A")),
            ("有答复仍标待回答", lambda d: d["client_qa"]["questions"][0].update(answer="选A")),
            ("非法状态", lambda d: d["client_qa"]["questions"][0].update(status="差不多")),
            ("价格答复无依据", lambda d: d["client_qa"]["faq"].append({"q": "加人多少钱？", "a": "每人加 99 元"})),
        ]
        for label, mutate in negatives:
            neg = json.loads(json.dumps(base_payload))
            mutate(neg)
            neg_json = tmp_path / "qa_neg.json"
            neg_json.write_text(json.dumps(neg, ensure_ascii=False), encoding="utf-8")
            neg_proc = run_cmd([sys.executable, exporter, "build", str(neg_json), "--rules", "none", "--skip-pdf"], expect_code=1)
            assert "客户疑问与需求确认页校验未通过" in neg_proc.stderr, f"负样本未拦截：{label}"

        print("8. 测试 @场景地图（俯瞰圆形动线启动图）多画幅渲染、混合移动编译与连环格裁切...")
        bmap_script = str(SCRIPTS_DIR / "blocking_map.py")
        d01_cfg = tmp_path / "d01_blocking.json"
        d01_svg = tmp_path / "d01_review.svg"
        d01_png = tmp_path / "d01_review.png"
        d01_vid_png = tmp_path / "d01_video_ref.png"
        run_cmd([sys.executable, bmap_script, "init", "--id", "D01", "--scene-id", "s01_office", "--aspect", "21:9", "--out", str(d01_cfg)])
        run_cmd([
            sys.executable, bmap_script, "render", str(d01_cfg),
            "--out-svg", str(d01_svg), "--out-png", str(d01_png), "--out-video-png", str(d01_vid_png),
        ])
        svg_txt = d01_svg.read_text(encoding="utf-8")
        assert "实心圆 = 起点" in svg_txt and "Cam C" in svg_txt and 'width="1680" height="720"' in svg_txt
        assert d01_png.read_bytes().startswith(b"\x89PNG") and d01_png.stat().st_size > 20000
        assert d01_vid_png.read_bytes().startswith(b"\x89PNG") and d01_vid_png.stat().st_size > 20000

        from PIL import Image
        fake_bg = tmp_path / "s01_topdown_clean.png"
        Image.new("RGB", (800, 450), (36, 44, 58)).save(fake_bg)
        cfg_data = json.loads(d01_cfg.read_text(encoding="utf-8"))
        cfg_data["base_image"] = str(fake_bg)
        d01_with_bg = tmp_path / "d01_bg.json"
        d01_with_bg.write_text(json.dumps(cfg_data, ensure_ascii=False), encoding="utf-8")
        d01_bg_svg = tmp_path / "d01_bg.svg"
        run_cmd([sys.executable, bmap_script, "render", str(d01_with_bg), "--out-svg", str(d01_bg_svg)])
        assert "data:image/png;base64," in d01_bg_svg.read_text(encoding="utf-8")

        bad_cfg = json.loads(d01_cfg.read_text(encoding="utf-8"))
        bad_cfg["actors"][0]["points"][0]["x"] = 1.5
        bad_cfg_path = tmp_path / "d01_bad.json"
        bad_cfg_path.write_text(json.dumps(bad_cfg, ensure_ascii=False), encoding="utf-8")
        bad_bm_proc = run_cmd([sys.executable, bmap_script, "render", str(bad_cfg_path), "--out-svg", str(tmp_path / "x.svg")], expect_code=1)
        assert "0.0~1.0" in bad_bm_proc.stderr

        grid_src = tmp_path / "sh02_sheet.png"
        Image.new("RGB", (900, 300), (200, 180, 150)).save(grid_src)
        split_dir = tmp_path / "tiles"
        run_cmd([
            sys.executable, bmap_script, "split-grid", str(grid_src),
            "--cols", "3", "--rows", "1", "--keep", "1,3", "--prefix", "SH02", "--out-dir", str(split_dir),
        ])
        assert (split_dir / "SH02_m1.png").exists() and (split_dir / "SH02_m3.png").exists()
        assert not (split_dir / "SH02_m2.png").exists()

        print("9. 测试 packs/biography 人物传记 SRT 字幕去标点、时间轴整体顺延与专有名词大小写保留...")
        srt_in = tmp_path / "bio_raw.srt"
        srt_out = tmp_path / "bio_clean.srt"
        srt_in.write_text(
            "1\n00:00:07,000 --> 00:00:11,500\neleven years ago, there was someone at spb!\n\n"
            "2\n00:00:12,000 --> 00:00:16,000\nThrough strategic committee meetings...\n",
            encoding="utf-8",
        )
        run_cmd([
            sys.executable,
            str(BIO_DIR / "scripts" / "bio_srt_cleaner.py"),
            str(srt_in),
            "-o", str(srt_out),
            "--shift", "13.0",
            "--preserve", "Eleven years ago", "SPB", "Strategic Committee",
        ])
        srt_txt = srt_out.read_text(encoding="utf-8")
        assert "00:00:20,000 --> 00:00:24,500" in srt_txt, srt_txt
        assert "Eleven years ago there was someone at SPB" in srt_txt, srt_txt
        assert "Through Strategic Committee meetings" in srt_txt, srt_txt
        assert "!" not in srt_txt and "," not in srt_txt.split("\n")[2], srt_txt

    print("10. 运行 Skill 静态体检脚本 lint_skill.py...")
    run_cmd([sys.executable, str(SCRIPTS_DIR / "lint_skill.py"), "--root", str(SKILL_ROOT)])

    print("[ALL PASS] cs-aigc-video（通用内核 core + biography/leadgen/gala 三大题材包）全部自测回归通过！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
