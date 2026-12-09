import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {brand} from '../../brand';
import {fontFamily, headingFont} from '../../fonts';

// Large kinetic metric: counts up from 0 with an ease-out, slams in, label slides under it.
export const KineticNumber: React.FC<{readonly value: number; readonly decimals?: number; readonly prefix?: string; readonly suffix?: string; readonly label: string}> = ({value, decimals = 0, prefix = '', suffix = '', label}) => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	const slam = spring({frame, fps, config: {damping: 10, stiffness: 200}});
	const count = interpolate(frame, [0, Math.min(24, durationInFrames - 10)], [0, value], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
	const out = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const labelIn = spring({frame: frame - 8, fps, config: {damping: 200}});
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 520, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: out}}>
			<div
				style={{
					fontFamily: headingFont,
					fontWeight: 900,
					fontSize: 280,
					lineHeight: 1,
					letterSpacing: '-0.04em',
					color: brand.colors.white,
					fontVariantNumeric: 'tabular-nums',
					textShadow: `0 0 60px ${brand.colors.primary}AA, 0 14px 40px rgba(0,0,0,0.6)`,
					scale: interpolate(slam, [0, 1], [2.2, 1]),
					opacity: interpolate(slam, [0, 0.25], [0, 1], {extrapolateRight: 'clamp'}),
				}}
			>
				{prefix}
				{count.toFixed(decimals)}
				<span style={{color: brand.colors.primary}}>{suffix}</span>
			</div>
			<div
				style={{
					marginTop: 10,
					padding: '16px 40px',
					borderRadius: 999,
					...brand.glassStyle,
					fontFamily,
					fontWeight: 700,
					fontSize: 46,
					textTransform: 'uppercase',
					letterSpacing: '0.08em',
					color: brand.colors.white,
					opacity: labelIn,
					translate: `0px ${interpolate(labelIn, [0, 1], [40, 0])}px`,
				}}
			>
				{label}
			</div>
		</div>
	);
};
