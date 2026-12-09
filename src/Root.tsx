import React from 'react';
import {Composition} from 'remotion';
import {TestVideo} from './TestVideo';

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
		</>
	);
};
