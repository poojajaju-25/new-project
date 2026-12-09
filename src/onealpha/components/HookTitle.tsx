import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {brand} from '../../brand';
import {headingFont} from '../../fonts';

// Bold, oversized hook typography. Rendered BETWEEN the plate and the speaker matte, so the
// speaker's head and shoulders sit in front of the words.
export const HookTitle: React.FC<{readonly lines: string[]}> = ({lines}) => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	const out = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	return (
		<AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', paddingTop: 250, opacity: out}}>
			{lines.map((line, i) => {
				const p = spring({frame: frame - i * 5, fps, config: {damping: 13, stiffness: 140}});
				return (
					<div
						key={`${line}-${i}`}
						style={{
							fontFamily: headingFont,
							fontWeight: 900,
							fontSize: line.length > 7 ? 190 : 250,
							lineHeight: 0.92,
							letterSpacing: '-0.03em',
							textTransform: 'uppercase',
							textAlign: 'center',
							whiteSpace: 'nowrap',
							color: i % 2 ? brand.colors.primary : brand.colors.white,
							textShadow: '0 12px 40px rgba(0,0,0,0.35)',
							opacity: interpolate(p, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
							translate: `0px ${interpolate(p, [0, 1], [140, 0])}px`,
							scale: interpolate(p, [0, 1], [1.35, 1], {easing: Easing.out(Easing.cubic)}),
						}}
					>
						{line}
					</div>
				);
			})}
		</AbsoluteFill>
	);
};
