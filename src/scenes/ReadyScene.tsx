import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {KineticText} from '../components/KineticText';
import {brand} from '../brand';
import {fontFamily} from '../fonts';

const specs = ['1080 × 1920', '30 FPS', 'H.264 MP4'];

export const ReadyScene: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const {colors} = brand;

	return (
		<AbsoluteFill
			style={{
				background: `linear-gradient(160deg, ${colors.surface} 0%, ${colors.background} 70%)`,
				justifyContent: 'center',
				alignItems: 'center',
				gap: 70,
				paddingBottom: 300,
			}}
		>
			<KineticText text="WORKSPACE READY" highlight="READY" fontSize={130} delay={4} stagger={6} />
			<div style={{display: 'flex', flexDirection: 'column', gap: 28}}>
				{specs.map((s, i) => {
					const p = spring({frame: frame - 18 - i * 6, fps, config: {damping: 15}});
					return (
						<div
							key={s}
							style={{
								fontFamily,
								fontWeight: 700,
								fontSize: 56,
								color: colors.text,
								padding: '22px 60px',
								borderRadius: 999,
								border: `3px solid ${colors.primary}`,
								background: `${colors.primary}22`,
								textAlign: 'center',
								opacity: p,
								translate: `${interpolate(p, [0, 1], [i % 2 ? 400 : -400, 0])}px 0px`,
							}}
						>
							{s}
						</div>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};
