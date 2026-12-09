import React from 'react';
import {Video} from '@remotion/media';
import {interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand} from '../../brand';
import {fontFamily} from '../../fonts';

// Floating rounded B-roll card: pops in with a spring + slight tilt, drifts, pops out.
export const BRollCard: React.FC<{readonly src: string; readonly trimBefore?: number; readonly caption?: string}> = ({src, trimBefore = 0, caption}) => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	const pin = spring({frame, fps, config: {damping: 12, stiffness: 170}});
	const pout = spring({frame: frame - (durationInFrames - 9), fps, config: {damping: 200}, durationInFrames: 9});
	const s = pin - pout;
	return (
		<div
			style={{
				position: 'absolute',
				left: 110,
				top: 470,
				width: 860,
				height: 640,
				borderRadius: 48,
				overflow: 'hidden',
				border: `3px solid ${brand.colors.glassBorder}`,
				boxShadow: '0 40px 90px rgba(0,0,0,0.55)',
				opacity: interpolate(s, [0, 0.3], [0, 1], {extrapolateRight: 'clamp'}),
				scale: interpolate(s, [0, 1], [0.6, 1]),
				rotate: `${interpolate(s, [0, 1], [-6, -1.5])}deg`,
				translate: `0px ${interpolate(frame, [0, durationInFrames], [20, -20])}px`,
			}}
		>
			<Video src={staticFile(src)} trimBefore={Math.round(trimBefore * fps)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
			{caption ? (
				<div
					style={{
						position: 'absolute',
						left: 24,
						bottom: 24,
						padding: '14px 26px',
						borderRadius: 999,
						...brand.glassStyle,
						fontFamily,
						fontWeight: 700,
						fontSize: 34,
						color: brand.colors.white,
					}}
				>
					{caption}
				</div>
			) : null}
		</div>
	);
};
