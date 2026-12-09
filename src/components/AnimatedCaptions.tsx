import React, {useMemo} from 'react';
import {createTikTokStyleCaptions, type Caption} from '@remotion/captions';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {fontFamily} from '../fonts';
import {brand} from '../brand';

type Props = {
	readonly captions: Caption[];
	readonly activeColor?: string;
	readonly bottom?: number;
};

// Animated captions: pages of words, the spoken word is highlighted and pops.
// Feed it captions from Whisper (see .claude/skills/remotion-captions) or an SRT via parseSrt().
export const AnimatedCaptions: React.FC<Props> = ({captions, activeColor = brand.colors.primary, bottom = 360}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const timeMs = (frame / fps) * 1000;

	const {pages} = useMemo(
		() => createTikTokStyleCaptions({captions, combineTokensWithinMilliseconds: 1200, breakOnSilenceAfterMilliseconds: 400}),
		[captions],
	);

	const page = pages.find((p) => timeMs >= p.startMs && timeMs < p.startMs + p.durationMs);
	if (!page) return null;

	const pageFrame = frame - Math.round((page.startMs / 1000) * fps);
	const pop = spring({frame: pageFrame, fps, config: {damping: 12, stiffness: 200}});

	return (
		<div
			style={{
				position: 'absolute',
				left: 0,
				right: 0,
				bottom,
				display: 'flex',
				justifyContent: 'center',
				scale: interpolate(pop, [0, 1], [0.8, 1]),
				opacity: pop,
			}}
		>
			<div
				style={{
					fontFamily,
					fontWeight: 900,
					fontSize: 76,
					textTransform: 'uppercase',
					textAlign: 'center',
					padding: '18px 36px',
					borderRadius: 24,
					background: 'rgba(25,25,25,0.75)',
					maxWidth: 940,
					whiteSpace: 'pre-wrap',
					WebkitTextStroke: '3px #000',
					paintOrder: 'stroke fill',
				}}
			>
				{page.tokens.map((t) => {
					const active = timeMs >= t.fromMs && timeMs < t.toMs;
					return (
						<span
							key={t.fromMs}
							style={{
								color: '#fff',
								// active word sits on a brand-red pill (red text alone is too dark to read on black)
								backgroundColor: active ? activeColor : 'transparent',
								borderRadius: 14,
								padding: '0 8px',
								display: 'inline-block',
								whiteSpace: 'pre', // keep the leading space of each token
								translate: active ? '0px -6px' : '0px 0px', // lift, don't scale: scaling would cover the spaces
							}}
						>
							{t.text}
						</span>
					);
				})}
			</div>
		</div>
	);
};
