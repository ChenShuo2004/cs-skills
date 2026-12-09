import React from 'react';
import {AbsoluteFill, Audio, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig, Video} from 'remotion';
import behindKeywords from './behind-keywords.json';
import faceTrack from './face-track.json';
import generatedData from './generated-data.json';
import projectConfig from './project-config.json';

export type GraphNode = {
  id: string;
  label: string;
  sublabel?: string;
  x: number;
  y: number;
};

export type GraphEdge = {
  from: string;
  to: string;
  relation?: string;
  revealSec: number;
};

const ReadabilityScrims: React.FC<{topOnly?: boolean; bottomOnly?: boolean}> = ({topOnly, bottomOnly}) => (
  <>
    {!bottomOnly && (
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 280,
          background: 'linear-gradient(180deg, rgba(0,0,0,0.74) 0%, rgba(0,0,0,0) 100%)',
          pointerEvents: 'none',
        }}
      />
    )}
    {!topOnly && (
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: 540,
          background: 'linear-gradient(0deg, rgba(0,0,0,0.82) 0%, rgba(0,0,0,0) 100%)',
          pointerEvents: 'none',
        }}
      />
    )}
  </>
);

const OpeningTitleBanner: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const title = projectConfig.openingTitle;
  const endFrame = Math.round((title.durationSec || 7.5) * fps);
  if (frame >= endFrame) return null;

  const enter = spring({frame, fps, config: {damping: 16, stiffness: 140}});
  const exitOpacity = interpolate(frame, [endFrame - 12, endFrame], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <div
      style={{
        position: 'absolute',
        top: 240,
        left: 64,
        right: 64,
        textAlign: 'center',
        opacity: enter * exitOpacity,
        transform: `translateY(${interpolate(enter, [0, 1], [24, 0])}px)`,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          fontFamily: projectConfig.fonts.displaySerif,
          fontSize: 118,
          fontWeight: 700,
          lineHeight: 1.15,
          color: projectConfig.palette.primaryText,
          textShadow: '0 8px 28px rgba(0,0,0,0.65)',
        }}
      >
        {title.line1}
      </div>
      {title.line2 ? (
        <div
          style={{
            fontFamily: projectConfig.fonts.displaySerif,
            fontSize: 112,
            fontWeight: 700,
            lineHeight: 1.18,
            marginTop: 6,
            background: `linear-gradient(90deg, ${projectConfig.palette.primaryText} 15%, ${projectConfig.palette.accent} 100%)`,
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
          }}
        >
          {title.line2}
        </div>
      ) : null}
      {title.english ? (
        <div
          style={{
            fontFamily: projectConfig.fonts.mono,
            fontSize: 28,
            letterSpacing: 3,
            marginTop: 12,
            color: projectConfig.palette.accent,
            textTransform: 'lowercase',
          }}
        >
          {title.english}
        </div>
      ) : null}
    </div>
  );
};

const BilingualCaptions: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const active = generatedData.subtitles.find((s) => t >= s.start && t < s.end);
  if (!active) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: projectConfig.safeZones.captionTopY,
        left: 56,
        right: 56,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          fontFamily: projectConfig.fonts.bodySans,
          fontSize: 58,
          fontWeight: 600,
          color: '#FFFFFF',
          backgroundColor: 'rgba(0, 0, 0, 0.32)',
          padding: '8px 22px',
          textShadow: '2px 3px 8px rgba(0, 0, 0, 0.85)',
        }}
      >
        {active.zh}
      </div>
      {active.en ? (
        <div
          style={{
            fontFamily: projectConfig.fonts.bodySans,
            fontSize: 30,
            color: 'rgba(245, 245, 240, 0.88)',
            marginTop: 8,
            textShadow: '1px 2px 6px rgba(0, 0, 0, 0.9)',
            whiteSpace: 'nowrap',
          }}
        >
          {active.en}
        </div>
      ) : null}
    </div>
  );
};

const BehindKeywordsLayer: React.FC<{hasPersonMatte?: boolean}> = ({hasPersonMatte = false}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const items = behindKeywords as Array<{
    id: string;
    fromSec: number;
    toSec: number;
    zh: string;
    en?: string;
    fontSize: number;
    centerY: number;
    dimAtSec?: number;
  }>;
  const active = items.find((kw) => t >= kw.fromSec && t <= kw.toSec);
  if (!active) return null;

  const localFrame = Math.max(0, Math.round((t - active.fromSec) * fps));
  const enter = spring({frame: localFrame, fps, config: {damping: 15, stiffness: 160}});
  const isDimmed = typeof active.dimAtSec === 'number' && t >= active.dimAtSec;

  return (
    <>
      <div
        style={{
          position: 'absolute',
          top: active.centerY - active.fontSize / 2,
          left: 40,
          right: 40,
          textAlign: 'center',
          opacity: isDimmed ? 0.36 : enter,
          transform: `scale(${interpolate(enter, [0, 1], [0.92, 1])}) translateY(${isDimmed ? 18 : 0}px)`,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            fontFamily: projectConfig.fonts.displaySerif,
            fontSize: active.fontSize,
            fontWeight: 800,
            lineHeight: 1,
            color: isDimmed ? projectConfig.palette.mutedText : projectConfig.palette.primaryText,
            textShadow: '0 12px 36px rgba(0, 0, 0, 0.72)',
          }}
        >
          {active.zh}
        </div>
        {active.en ? (
          <div
            style={{
              fontFamily: projectConfig.fonts.mono,
              fontSize: 34,
              color: projectConfig.palette.accent,
              marginTop: 6,
            }}
          >
            {active.en}
          </div>
        ) : null}
      </div>
      {hasPersonMatte ? (
        <Video
          src={staticFile('person_matte.webm')}
          muted
          style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}}
        />
      ) : null}
    </>
  );
};

export const PipSpeakerCircle: React.FC<{videoSrc?: string}> = ({videoSrc}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [cx, cy, size] = projectConfig.safeZones.pipCircleRect;
  const trackIdx = Math.min(
    faceTrack.x.length - 1,
    Math.max(0, Math.round((frame / fps) * (faceTrack.fps || 10)))
  );
  const fx = faceTrack.x[trackIdx] ?? 540;
  const fy = faceTrack.y[trackIdx] ?? 720;
  const zoom = 0.68;
  const offsetX = size / 2 - fx * zoom;
  const offsetY = size * 0.46 - fy * zoom;

  return (
    <div
      style={{
        position: 'absolute',
        left: cx,
        top: cy,
        width: size,
        height: size,
        borderRadius: '50%',
        overflow: 'hidden',
        border: `3.5px solid ${projectConfig.palette.accent}`,
        boxShadow: '0 14px 36px rgba(0,0,0,0.58)',
        backgroundColor: projectConfig.palette.cardBg,
      }}
    >
      {videoSrc ? (
        <Video
          src={videoSrc}
          muted
          style={{
            position: 'absolute',
            width: 1080 * zoom,
            height: 1920 * zoom,
            left: offsetX,
            top: offsetY,
            objectFit: 'cover',
          }}
        />
      ) : null}
    </div>
  );
};

export const EdlPreviewComp: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const seg = generatedData.edl.segments.find(
    (s) => frame >= s.atFrame && frame < s.atFrame + s.durationFrames
  );

  return (
    <AbsoluteFill style={{backgroundColor: projectConfig.palette.canvasBg, color: projectConfig.palette.primaryText}}>
      <Audio src={staticFile('cut_audio.wav')} />
      <div style={{position: 'absolute', top: 80, left: 56, fontFamily: projectConfig.fonts.mono, fontSize: 28, color: projectConfig.palette.accent}}>
        EDL PREVIEW · 成片 {(frame / fps).toFixed(2)}s · 段 #{seg?.index ?? 0} (源帧 {seg?.fromFrame ?? 0}–{seg?.toFrame ?? 0})
      </div>
      <BilingualCaptions />
    </AbsoluteFill>
  );
};

export const TalkingHeadMainComp: React.FC = () => {
  const mode = projectConfig.visualMode;
  return (
    <AbsoluteFill style={{backgroundColor: projectConfig.palette.canvasBg}}>
      <Audio src={staticFile('cut_audio.wav')} />
      <ReadabilityScrims bottomOnly={false} topOnly />
      {mode === 'behind-keyword' ? <BehindKeywordsLayer hasPersonMatte={false} /> : null}
      <ReadabilityScrims topOnly={false} bottomOnly />
      {mode === 'pip-graph' ? (
        <Sequence from={Math.round(7.6 * 30)}>
          <PipSpeakerCircle />
        </Sequence>
      ) : null}
      <BilingualCaptions />
      <OpeningTitleBanner />
    </AbsoluteFill>
  );
};

export const TalkingHeadCoverComp: React.FC<{aspect: '3:4' | '4:3'}> = ({aspect}) => {
  const isLandscape = aspect === '4:3';
  return (
    <AbsoluteFill
      style={{
        backgroundColor: projectConfig.palette.canvasBg,
        display: 'flex',
        flexDirection: isLandscape ? 'row' : 'column',
        justifyContent: 'center',
        alignItems: isLandscape ? 'flex-start' : 'center',
        padding: isLandscape ? '120px 96px' : '160px 72px',
      }}
    >
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div
          style={{
            fontFamily: projectConfig.fonts.displaySerif,
            fontSize: isLandscape ? 148 : 168,
            fontWeight: 800,
            lineHeight: 1.08,
            color: projectConfig.palette.primaryText,
          }}
        >
          {projectConfig.openingTitle.line1.slice(0, 4)}
        </div>
        {projectConfig.openingTitle.english ? (
          <div
            style={{
              fontFamily: projectConfig.fonts.mono,
              fontSize: 36,
              marginTop: 20,
              letterSpacing: 4,
              color: projectConfig.palette.danger,
            }}
          >
            {projectConfig.openingTitle.english}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
