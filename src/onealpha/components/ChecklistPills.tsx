import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand} from '../../brand';
import {fontFamily, headingFont} from '../../fonts';

// Sequential frosted-glass pills, each with a crimson check that draws in. `at` = seconds after
// the checklist starts (tie each one to the spoken word).
export const ChecklistPills: React.FC<{readonly title?: string; readonly items: {readonly text: string; readonly at: number}[]}> = ({title, items}) => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();
	const out = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	return (
		<div style={{position: 'absolute', left: 70, right: 70, top: 560, display: 'flex', flexDirection: 'column', gap: 26, opacity: out}}>
			{title ? (
				<div style={{fontFamily: headingFont, fontWeight: 800, fontSize: 58, color: brand.colors.white, textShadow: '0 6px 24px rgba(0,0,0,0.5)', marginBottom: 6}}>{title}</div>
			) : null}
			{items.map((it, i) => {
				const start = Math.round(it.at * fps);
				const p = spring({frame: frame - start, fps, config: {damping: 14, stiffness: 180}});
				const check = interpolate(frame - start, [6, 16], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
				return (
					<div
						key={it.text}
						style={{
							alignSelf: 'flex-start',
							display: 'flex',
							alignItems: 'center',
							gap: 26,
							padding: '22px 40px 22px 22px',
							borderRadius: 999,
							...brand.glassStyle,
							opacity: interpolate(p, [0, 0.3], [0, 1], {extrapolateRight: 'clamp'}),
							translate: `${interpolate(p, [0, 1], [-160, 0])}px 0px`,
							scale: interpolate(p, [0, 1], [0.85, 1]),
						}}
					>
						<svg width={64} height={64} viewBox="0 0 64 64">
							<circle cx={32} cy={32} r={32} fill={brand.colors.primary} />
							<path d="M18 33 L28 43 L47 22" fill="none" stroke={brand.colors.white} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={50} strokeDashoffset={50 * (1 - check)} />
						</svg>
						<span style={{fontFamily, fontWeight: 700, fontSize: 48, color: brand.colors.white}}>{it.text}</span>
					</div>
				);
			})}
		</div>
	);
};
