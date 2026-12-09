import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {headingFont} from '../fonts';
import {brand} from '../brand';

type Props = {
	readonly text: string;
	readonly fontSize?: number;
	readonly color?: string;
	readonly highlight?: string; // word to paint in the accent colour
	readonly highlightColor?: string;
	readonly delay?: number; // frames before the first word
	readonly stagger?: number; // frames between words
};

// Kinetic typography: each word springs up, de-blurs and fades in, staggered.
export const KineticText: React.FC<Props> = ({
	text,
	fontSize = 120,
	color = '#fff',
	highlight,
	highlightColor = brand.colors.primaryLight,
	delay = 0,
	stagger = 4,
}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const words = text.split(' ');

	return (
		<div
			style={{
				fontFamily: headingFont,
				fontWeight: 800,
				fontSize,
				lineHeight: 1.05,
				letterSpacing: '-0.01em',
				textAlign: 'center',
				display: 'flex',
				flexWrap: 'wrap',
				justifyContent: 'center',
				gap: `0 ${fontSize * 0.25}px`,
				padding: '0 80px',
			}}
		>
			{words.map((word, i) => {
				const start = delay + i * stagger;
				const progress = spring({frame: frame - start, fps, config: {damping: 14, stiffness: 160}});
				return (
					<span
						key={`${word}-${i}`}
						style={{
							display: 'inline-block',
							color: word === highlight ? highlightColor : color,
							opacity: interpolate(frame - start, [0, 6], [0, 1], {
								extrapolateLeft: 'clamp',
								extrapolateRight: 'clamp',
							}),
							translate: `0px ${interpolate(progress, [0, 1], [fontSize * 0.9, 0])}px`,
							scale: interpolate(progress, [0, 1], [0.6, 1]),
							rotate: `${interpolate(progress, [0, 1], [-8, 0], {easing: Easing.out(Easing.cubic)})}deg`,
							filter: `blur(${interpolate(progress, [0, 1], [12, 0])}px)`,
						}}
					>
						{word}
					</span>
				);
			})}
		</div>
	);
};
