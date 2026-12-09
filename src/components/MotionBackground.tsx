import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand} from '../brand';

// Motion graphics: drifting gradient, perspective grid and pulsing rings.
export const MotionBackground: React.FC = () => {
	const frame = useCurrentFrame();
	const {width, height} = useVideoConfig();
	const {colors} = brand;

	return (
		<AbsoluteFill style={{backgroundColor: colors.background, overflow: 'hidden'}}>
			<AbsoluteFill
				style={{
					background: `radial-gradient(circle at ${50 + Math.sin(frame / 40) * 20}% ${35 + Math.cos(frame / 50) * 10}%, ${colors.primary}66 0%, transparent 55%), radial-gradient(circle at 80% 85%, ${colors.wordmark}33 0%, transparent 45%)`,
				}}
			/>
			<AbsoluteFill
				style={{
					backgroundImage: `linear-gradient(${colors.wordmark}33 2px, transparent 2px), linear-gradient(90deg, ${colors.wordmark}33 2px, transparent 2px)`,
					backgroundSize: '90px 90px',
					backgroundPosition: `0px ${(frame * 3) % 90}px`,
					transform: 'perspective(900px) rotateX(55deg) translateY(35%) scale(2)',
					opacity: 0.6,
				}}
			/>
			<svg width={width} height={height} style={{position: 'absolute'}}>
				{[0, 1, 2].map((i) => {
					const t = (frame + i * 20) % 60;
					return (
						<circle
							key={i}
							cx={width / 2}
							cy={height * 0.42}
							r={interpolate(t, [0, 60], [80, 620])}
							fill="none"
							stroke={colors.primary}
							strokeWidth={4}
							opacity={interpolate(t, [0, 60], [0.5, 0])}
						/>
					);
				})}
			</svg>
		</AbsoluteFill>
	);
};

// Animated progress bar for the top of the frame.
export const ProgressBar: React.FC = () => {
	const frame = useCurrentFrame();
	const {durationInFrames} = useVideoConfig();
	return (
		<div style={{position: 'absolute', top: 0, left: 0, right: 0, height: 10, background: '#ffffff15'}}>
			<div
				style={{
					height: '100%',
					width: `${interpolate(frame, [0, durationInFrames - 1], [0, 100])}%`,
					background: `linear-gradient(90deg, ${brand.colors.primary}, ${brand.colors.primaryLight})`,
				}}
			/>
		</div>
	);
};
