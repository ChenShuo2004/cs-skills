import React from 'react';
import {Composition} from 'remotion';
import generatedData from './generated-data.json';
import projectConfig from './project-config.json';
import {EdlPreviewComp, TalkingHeadCoverComp, TalkingHeadMainComp} from './TalkingHeadPack';

export const RemotionRoot: React.FC = () => {
  const fps = projectConfig.canvas.fps || 30;
  const durationInFrames = Math.max(30, generatedData.edl.outputDurationFrames || 360);

  return (
    <>
      <Composition
        id="EdlPreview"
        component={EdlPreviewComp}
        durationInFrames={durationInFrames}
        fps={fps}
        width={1080}
        height={1920}
      />
      <Composition
        id="TalkingHeadMain"
        component={TalkingHeadMainComp}
        durationInFrames={durationInFrames}
        fps={fps}
        width={1080}
        height={1920}
      />
      <Composition
        id="TalkingHeadCover3x4"
        component={TalkingHeadCoverComp}
        durationInFrames={1}
        fps={fps}
        width={1080}
        height={1440}
        defaultProps={{aspect: '3:4'}}
      />
      <Composition
        id="TalkingHeadCover4x3"
        component={TalkingHeadCoverComp}
        durationInFrames={1}
        fps={fps}
        width={1440}
        height={1080}
        defaultProps={{aspect: '4:3'}}
      />
    </>
  );
};
