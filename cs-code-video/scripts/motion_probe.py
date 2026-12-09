#!/usr/bin/env python3
"""Measure adjacent decoded frames; flag review cues, not aesthetic pass/fail."""
import argparse
import json
import math
import statistics
import subprocess
from pathlib import Path


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('must be finite and positive')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--duration', type=positive, default=4)
    parser.add_argument('--fps', type=positive, default=30)
    args = parser.parse_args()
    if not args.video.is_file() or not math.isfinite(args.start) or args.start < 0:
        parser.error('video must exist and start must be finite and nonnegative')
    # Bound work: one shot window at reduced resolution; do not retain raw frames.
    if args.duration > 60 or args.fps > 120:
        parser.error('use a shot window <=60 seconds and fps <=120')
    size = 160 * 90
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(args.start), '-i', str(args.video),
           '-t', str(args.duration), '-an', '-vf',
           f'fps={args.fps},scale=160:90', '-pix_fmt', 'gray', '-f', 'rawvideo', '-']
    rows, previous, index = [], None, 0
    # Temporary stderr file avoids a full pipe deadlock on malformed input.
    import tempfile
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors) as proc:
            while True:
                frame = bytearray()
                while len(frame) < size:
                    block = proc.stdout.read(size - len(frame))
                    if not block:
                        break
                    frame.extend(block)
                if not frame:
                    break
                if len(frame) != size:
                    proc.kill()
                    raise RuntimeError('Incomplete decoded frame')
                if previous is not None:
                    delta = [abs(a - b) for a, b in zip(previous, frame)]
                    rows.append({'time': round(args.start + index / args.fps, 4),
                                 'changed_fraction': sum(d > 12 for d in delta) / size,
                                 'mean_luma_delta': sum(delta) / size})
                previous, index = frame, index + 1
            code = proc.wait()
        errors.seek(0)
        if code:
            raise RuntimeError(errors.read().decode(errors='replace')[:2000])
    if not rows:
        raise RuntimeError('Need at least two decoded frames in this window')
    values = [r['changed_fraction'] for r in rows]
    median = statistics.median(values)
    report = {
        'video': str(args.video.resolve()),
        'requested_window': {'start': args.start, 'duration': args.duration},
        'sample_fps': args.fps, 'decoded_frames': index,
        'mean_changed_fraction': statistics.mean(values),
        'still_pair_fraction': sum(v < 0.0005 for v in values) / len(values),
        'jump_candidates': [r['time'] for r in rows
                            if r['changed_fraction'] > max(0.03, 6 * median)],
        'limits': 'Downsampled luma cues only; cuts, camera motion, grain and intentional holds affect metrics. Not a quality score or determinism test.',
        'pairs': rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'pairs'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError) as exc:
        raise SystemExit(f'Motion probe failed: {exc}')
