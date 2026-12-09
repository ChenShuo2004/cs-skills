import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
const fix = args.includes('--fix');
const threshIdx = args.indexOf('--threshold-ms');
const thresholdMs = threshIdx >= 0 && args[threshIdx + 1] ? Number(args[threshIdx + 1]) : 15;
const positional = args.filter((a, i) => !a.startsWith('--') && (threshIdx < 0 || i !== threshIdx + 1));

if (positional.length < 2 || !Number.isFinite(thresholdMs) || thresholdMs <= 0) {
  console.error('Usage: node scripts/check-av-sync.mjs <rendered.mp4> <reference.wav|mp4> [--threshold-ms 15] [--fix]');
  process.exit(1);
}

const [targetPath, refPath] = positional.map((p) => path.resolve(p));
const RATE = 8000;
const MAX_LAG_SAMPLES = Math.round(0.25 * RATE);

function probeDuration(file) {
  const res = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', file], {
    encoding: 'utf8',
    windowsHide: true,
  });
  const val = Number(res.stdout?.trim());
  if (res.error || res.status !== 0 || !Number.isFinite(val) || val <= 0) {
    throw new Error(`FFprobe duration failed for ${file}: ${res.error?.message ?? res.stderr?.trim()}`);
  }
  return val;
}

function decodePcm(file, startSec, lenSec) {
  const res = spawnSync(
    'ffmpeg',
    ['-v', 'error', '-ss', startSec.toFixed(4), '-t', lenSec.toFixed(4), '-i', file, '-map', '0:a:0', '-ac', '1', '-ar', String(RATE), '-f', 'f32le', '-'],
    {maxBuffer: 32 * 1024 * 1024, windowsHide: true}
  );
  if (res.error || res.status !== 0 || !res.stdout || res.stdout.length < 4) {
    throw new Error(`FFmpeg audio decode failed for ${file}: ${res.error?.message ?? res.stderr?.toString()}`);
  }
  return new Float32Array(res.stdout.buffer, res.stdout.byteOffset, Math.floor(res.stdout.byteLength / 4));
}

function measureWindowLagSec(targetFile, refFile, startSec, lenSec) {
  const ref = decodePcm(refFile, startSec, lenSec);
  const tgt = decodePcm(targetFile, startSec, lenSec);
  const n = Math.min(ref.length, tgt.length);
  if (n < RATE * 0.8) return null;

  let meanRef = 0;
  let meanTgt = 0;
  for (let i = 0; i < n; i++) {
    meanRef += ref[i];
    meanTgt += tgt[i];
  }
  meanRef /= n;
  meanTgt /= n;

  let varRef = 0;
  let varTgt = 0;
  const r = new Float64Array(n);
  const t = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    r[i] = ref[i] - meanRef;
    t[i] = tgt[i] - meanTgt;
    varRef += r[i] * r[i];
    varTgt += t[i] * t[i];
  }
  if (varRef / n < 1e-8 || varTgt / n < 1e-8) return null;

  const maxLag = Math.min(MAX_LAG_SAMPLES, Math.floor(n / 3));
  let bestLag = 0;
  let bestScore = -Infinity;
  // lag > 0 means target audio arrives LATER than reference by `lag` samples
  for (let lag = -maxLag; lag <= maxLag; lag++) {
    let sum = 0;
    const iStart = Math.max(0, -lag);
    const iEnd = Math.min(n, n - lag);
    for (let i = iStart; i < iEnd; i++) {
      sum += r[i] * t[i + lag];
    }
    const score = sum / Math.max(1, iEnd - iStart);
    if (score > bestScore) {
      bestScore = score;
      bestLag = lag;
    }
  }
  return bestLag / RATE;
}

function measureOffset(targetFile, refFile) {
  const total = Math.min(probeDuration(targetFile), probeDuration(refFile));
  const win = Math.min(8.0, Math.max(1.0, total * 0.45));
  const anchors = total <= win + 0.2 ? [0] : [0.15, 0.5, 0.85].map((k) => Math.max(0, (total - win) * k));
  const lags = [];
  for (const st of anchors) {
    const lag = measureWindowLagSec(targetFile, refFile, st, Math.min(win, total - st));
    if (lag !== null) lags.push(lag);
  }
  if (!lags.length) throw new Error('Audio is too short or silent to measure cross-correlation AV offset.');
  const spread = Math.max(...lags) - Math.min(...lags);
  if (lags.length > 1 && spread > 0.025) {
    throw new Error(`Inconsistent AV offset across windows (${lags.map((x) => (x * 1000).toFixed(1)).join(', ')} ms); refusing automatic fix.`);
  }
  const sorted = [...lags].sort((a, b) => a - b);
  const medianSec = sorted[Math.floor(sorted.length / 2)];
  return {
    offsetMs: Number((medianSec * 1000).toFixed(2)),
    offsetSec: medianSec,
    windowsMs: lags.map((x) => Number((x * 1000).toFixed(2))),
  };
}

const initial = measureOffset(targetPath, refPath);
if (Math.abs(initial.offsetMs) <= thresholdMs) {
  console.log(JSON.stringify({...initial, status: 'in_sync', fixed: false}, null, 2));
  process.exit(0);
}

if (!fix) {
  console.log(JSON.stringify({...initial, status: 'out_of_sync', fixed: false}, null, 2));
  process.exit(1);
}

const totalDur = probeDuration(targetPath);
const af =
  initial.offsetSec > 0
    ? `atrim=start=${initial.offsetSec.toFixed(5)},asetpts=PTS-STARTPTS,apad`
    : `adelay=${Math.round(Math.abs(initial.offsetSec) * 1000)}:all=1,apad`;

const tmpFile = path.join(path.dirname(targetPath), `.avsync-${process.pid}-${Date.now()}${path.extname(targetPath) || '.mp4'}`);
try {
  const enc = spawnSync(
    'ffmpeg',
    ['-v', 'error', '-y', '-i', targetPath, '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy', '-af', af, '-t', totalDur.toFixed(6), '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmpFile],
    {encoding: 'utf8', windowsHide: true}
  );
  if (enc.error || enc.status !== 0) {
    throw new Error(`FFmpeg AV sync fix failed: ${enc.error?.message ?? enc.stderr?.trim()}`);
  }
  const after = measureOffset(tmpFile, refPath);
  if (Math.abs(after.offsetMs) > thresholdMs) {
    throw new Error(`Residual AV offset ${after.offsetMs} ms still exceeds threshold ${thresholdMs} ms.`);
  }
  const mode = fs.statSync(targetPath).mode;
  fs.chmodSync(tmpFile, mode);
  fs.renameSync(tmpFile, targetPath);
  console.log(JSON.stringify({beforeOffsetMs: initial.offsetMs, afterOffsetMs: after.offsetMs, status: 'fixed', fixed: true}, null, 2));
} finally {
  if (fs.existsSync(tmpFile)) fs.rmSync(tmpFile, {force: true});
}
