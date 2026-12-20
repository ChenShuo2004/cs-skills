"""Audit and recompile a proposed direction file, without media calls."""
import argparse
import json
from pathlib import Path

from compile_video import compile_pack
from video_risk import audit


def preflight(plan, manifest, direction, ledger):
    original = compile_pack(plan, manifest, direction, ledger, draft=True)
    _, edits, candidate = audit(plan,direction,ledger)
    repaired = compile_pack(plan,manifest,candidate,ledger,draft=True)
    return dict(status="文字预检，未验证实际画面", findings=original.get("risks", []), changes=edits,
                remaining=repaired.get("risks", [])), candidate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--candidate",type=Path)
    args = parser.parse_args()
    try:
        inputs = [json.loads((args.project/(name+".json")).read_text(encoding="utf-8"))
                  for name in ("shot-plan","asset-manifest","video-direction","speech-ledger")]
        report, candidate = preflight(*inputs)
        if args.candidate and report["changes"]:
            with args.candidate.open("x",encoding="utf-8") as out:
                print(json.dumps(candidate,ensure_ascii=False,indent=2),file=out)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        if report["findings"]:
            raise SystemExit(1)
    except (KeyError,ValueError,TypeError,AttributeError,OSError) as exc:
        parser.error(str(exc))
