import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {KineticText} from '../components/KineticText';
import {MotionBackground} from '../components/MotionBackground';
import {brand} from '../brand';
import {fontFamily} from '../fonts';

export const TitleScene: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const line = spring({frame: frame - 18, fps, config: {damping: 200}});

	return (
		<AbsoluteFill>
			<MotionBackground />
			<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: 40, paddingBottom: 300}}>
				<KineticText text="ONEALPHA VENTURES" highlight="ONEALPHA" fontSize={112} stagger={6} />
				<div style={{width: interpolate(line, [0, 1], [0, 520]), height: 8, borderRadius: 4, background: brand.colors.primary}} />
				<div
					style={{
						fontFamily,
						fontSize: 46,
						letterSpacing: '0.3em',
						color: brand.colors.muted,
						fontWeight: 600,
						opacity: interpolate(frame, [24, 40], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}),
					}}
				>
					VIDEO STUDIO
				</div>
			</AbsoluteFill>
		</AbsoluteFill>
	);
};
