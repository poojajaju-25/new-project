import React from 'react';
import {AbsoluteFill} from 'remotion';
import {TransitionSeries, springTiming} from '@remotion/transitions';
import {clockWipe} from '@remotion/transitions/clock-wipe';
import {VIDEO} from './brand';
import {TitleScene} from './scenes/TitleScene';
import {ReadyScene} from './scenes/ReadyScene';
import {AnimatedCaptions} from './components/AnimatedCaptions';
import {ProgressBar} from './components/MotionBackground';

// 5-second smoke test: kinetic type -> cinematic clock-wipe -> motion graphics, captions on top.
// Scene lengths: 80 + 85 - 15 (transition overlap) = 150 frames = 5 s @ 30fps.
export const TestVideo: React.FC = () => {
	return (
		<AbsoluteFill>
			<TransitionSeries>
				<TransitionSeries.Sequence name="Title" durationInFrames={80}>
					<TitleScene />
				</TransitionSeries.Sequence>
				<TransitionSeries.Transition
					presentation={clockWipe({width: VIDEO.width, height: VIDEO.height})}
					timing={springTiming({config: {damping: 200}, durationInFrames: 15})}
				/>
				<TransitionSeries.Sequence name="Ready" durationInFrames={85}>
					<ReadyScene />
				</TransitionSeries.Sequence>
			</TransitionSeries>
			<AnimatedCaptions
				captions={[
					{text: 'Welcome', startMs: 300, endMs: 800, timestampMs: 550, confidence: null},
					{text: ' to', startMs: 800, endMs: 1050, timestampMs: 925, confidence: null},
					{text: ' OneAlpha', startMs: 1050, endMs: 1800, timestampMs: 1400, confidence: null},
					{text: ' Ventures', startMs: 1800, endMs: 2500, timestampMs: 2150, confidence: null},
					{text: ' Your', startMs: 3100, endMs: 3350, timestampMs: 3200, confidence: null},
					{text: ' studio', startMs: 3350, endMs: 3700, timestampMs: 3450, confidence: null},
					{text: ' is', startMs: 3700, endMs: 3950, timestampMs: 3825, confidence: null},
					{text: ' live', startMs: 3950, endMs: 4900, timestampMs: 4400, confidence: null},
				]}
			/>
			<ProgressBar />
		</AbsoluteFill>
	);
};
