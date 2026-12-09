import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand, SAFE} from '../../brand';
import {fontFamily} from '../../fonts';

// Small logo watermark inside the top-right safe zone.
export const LogoWatermark: React.FC<{readonly src: string}> = ({src}) => {
	const frame = useCurrentFrame();
	return (
		<Img
			src={staticFile(src)}
			style={{
				position: 'absolute',
				top: SAFE.top - 90,
				right: SAFE.side,
				height: 64,
				opacity: interpolate(frame, [0, 15], [0, 0.9], {extrapolateRight: 'clamp'}),
				filter: 'drop-shadow(0 4px 12px rgba(0,0,0,0.5))',
			}}
		/>
	);
};

// Final 1.5 s end card: crimson wipe, logo pops in, tagline under it.
export const EndCard: React.FC<{readonly src: string; readonly tagline?: string}> = ({src, tagline}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const wipe = interpolate(frame, [0, 9], [0, 100], {extrapolateRight: 'clamp'});
	const pop = spring({frame: frame - 6, fps, config: {damping: 12, stiffness: 160}});
	const tag = spring({frame: frame - 14, fps, config: {damping: 200}});
	return (
		<AbsoluteFill style={{backgroundColor: brand.colors.background, clipPath: `circle(${wipe * 1.2}% at 50% 50%)`, justifyContent: 'center', alignItems: 'center', gap: 50}}>
			<AbsoluteFill style={{background: `radial-gradient(circle at 50% 45%, ${brand.colors.primary}55 0%, transparent 55%)`}} />
			<Img src={staticFile(src)} style={{width: 720, scale: interpolate(pop, [0, 1], [0.6, 1]), opacity: pop}} />
			{tagline ? (
				<div style={{fontFamily, fontWeight: 600, fontSize: 42, letterSpacing: '0.22em', color: brand.colors.white, textTransform: 'uppercase', opacity: tag, translate: `0px ${interpolate(tag, [0, 1], [30, 0])}px`}}>
					{tagline}
				</div>
			) : null}
		</AbsoluteFill>
	);
};
