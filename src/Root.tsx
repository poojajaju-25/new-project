import React from 'react';
import {Composition} from 'remotion';
import {TestVideo} from './TestVideo';
import {EffectsShowcase} from './effects-lab/EffectsShowcase';

// All OneAlpha compositions are vertical 1080x1920 @ 30fps.
export const RemotionRoot: React.FC = () => {
	return (
		<>
			<Composition
				id="TestVideo"
				component={TestVideo}
				durationInFrames={150}
				fps={30}
				width={1080}
				height={1920}
			/>
			<Composition
				id="EffectsShowcase"
				component={EffectsShowcase}
				durationInFrames={720}
				fps={30}
				width={1080}
				height={1920}
			/>
		</>
	);
};
