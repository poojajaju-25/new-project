import React from 'react';
import {AbsoluteFill, HtmlInCanvas, Sequence, Solid, interpolate, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {glow} from '@remotion/effects/glow';
import {chromaticAberration} from '@remotion/effects/chromatic-aberration';
import {zoomBlur} from '@remotion/effects/zoom-blur';
import {shine} from '@remotion/effects/shine';
import {lightLeak} from '@remotion/effects/light-leak';
import {pixelDissolve} from '@remotion/effects/pixel-dissolve';
import {wave} from '@remotion/effects/wave';
import {halftone} from '@remotion/effects/halftone';
import {filmBurn} from '@remotion/effects/film-burn';
import {longShadows} from '@remotion/effects/long-shadows';
import {vignette} from '@remotion/effects/vignette';
import {noise} from '@remotion/effects/noise';
import {starburst} from '@remotion/effects/starburst';
import {MotionBackground} from '../components/MotionBackground';
import {brand} from '../brand';
import {fontFamily, headingFont} from '../fonts';

// Each demo: name, what it's good for, and an effects stack driven by progress p (0 → 1).
type Demo = {
	readonly name: string;
	readonly use: string;
	readonly effects: (p: number) => ReturnType<typeof glow>[];
	readonly overlay?: boolean; // effect drawn on a separate full-frame layer (light leak / starburst)
	readonly textOnly?: boolean; // effect applied to the transparent text layer only (shadows need transparency)
};

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const DEMOS: Demo[] = [
	{name: 'Glow', use: 'Logo reveals, key numbers', effects: (p) => [glow({color: brand.colors.primaryLight, radius: 40, intensity: interpolate(p, [0, 0.5, 1], [0, 2.2, 1.2]), threshold: 0.4})]},
	{name: 'Chromatic Aberration', use: 'Glitch hits, fast cuts', effects: (p) => [chromaticAberration({amount: interpolate(Math.sin(p * Math.PI * 6), [-1, 1], [0, 18]), angle: 0})]},
	{name: 'Zoom Blur', use: 'Punch-in transitions', effects: (p) => [zoomBlur({amount: interpolate(p, [0, 0.5, 1], [0.5, 0, 0], clamp)})]},
	{name: 'Shine', use: 'Premium sweep over text/logo', effects: (p) => [shine({progress: p, angle: 25})]},
	{name: 'Light Leak', use: 'Warm cinematic scene change', overlay: true, effects: (p) => [lightLeak({progress: p, seed: 3, hueShift: 0})]},
	{name: 'Pixel Dissolve', use: 'Digital reveal', effects: (p) => [pixelDissolve({progress: interpolate(p, [0, 0.6], [1, 0], clamp), columns: 40, rows: 70, seed: 7})]},
	{name: 'Wave', use: 'Heat-haze / dreamy moments', effects: (p) => [wave({amplitude: 24, wavelength: 220, phase: p * Math.PI * 4, direction: 'horizontal'})]},
	{name: 'Halftone', use: 'Editorial / print look', effects: (p) => [halftone({dotSize: interpolate(p, [0, 1], [6, 14]), dotSpacing: 16, shape: 'circle'})]},
	{name: 'Film Burn', use: 'Retro / documentary cut', effects: (p) => [filmBurn({progress: interpolate(p, [0, 1], [0, 0.55]), seed: 2})]},
	{name: 'Long Shadows', textOnly: true, use: 'Bold 3D-style headlines', effects: (p) => [longShadows({angle: 135, length: interpolate(p, [0, 0.6], [0, 140], clamp), color: brand.colors.primary, opacity: 0.9})]},
	{name: 'Cinematic Grade', use: 'Vignette + film grain on footage', effects: () => [vignette({amount: 0.7, radius: 0.55, feather: 0.6}), noise({amount: 0.12, seed: 1})]},
	{name: 'Starburst', use: 'Big announcement moments', overlay: true, effects: (p) => [starburst({rays: 16, colors: [brand.colors.primary, brand.colors.background], rotation: p * 40, smoothness: 0.2})]},
];

export const SEGMENT = 60; // 2 s per effect at 30 fps

const CardText: React.FC<{readonly title: string}> = ({title}) => (
		<AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', paddingBottom: 260}}>
			<div style={{fontFamily: headingFont, fontWeight: 800, fontSize: 112, lineHeight: 1.05, textAlign: 'center', color: '#fff'}}>
				<div style={{color: brand.colors.primaryLight}}>ONEALPHA</div>
				<div>VENTURES</div>
			</div>
			<div style={{marginTop: 40, fontFamily, fontWeight: 600, fontSize: 44, letterSpacing: '0.25em', color: brand.colors.muted}}>{title}</div>
		</AbsoluteFill>
);

const Card: React.FC<{readonly title: string}> = ({title}) => (
	<AbsoluteFill>
		<MotionBackground />
		<CardText title={title} />
	</AbsoluteFill>
);

const Label: React.FC<{readonly index: number; readonly demo: Demo}> = ({index, demo}) => {
	const frame = useCurrentFrame();
	return (
		<div
			style={{
				position: 'absolute',
				left: 70,
				right: 70,
				bottom: 230,
				padding: '34px 44px',
				borderRadius: 28,
				background: 'rgba(25,25,25,0.85)',
				borderLeft: `10px solid ${brand.colors.primary}`,
				opacity: interpolate(frame, [0, 8], [0, 1], clamp),
				translate: `0px ${interpolate(frame, [0, 10], [40, 0], {...clamp, easing: Easing.out(Easing.cubic)})}px`,
			}}
		>
			<div style={{fontFamily, fontWeight: 700, fontSize: 34, color: brand.colors.primaryLight, letterSpacing: '0.15em'}}>
				EFFECT {String(index + 1).padStart(2, '0')} / {DEMOS.length}
			</div>
			<div style={{fontFamily: headingFont, fontWeight: 800, fontSize: 62, color: '#fff', marginTop: 6}}>{demo.name}</div>
			<div style={{fontFamily, fontWeight: 500, fontSize: 38, color: brand.colors.muted, marginTop: 8}}>{demo.use}</div>
		</div>
	);
};

const DemoSegment: React.FC<{readonly index: number; readonly demo: Demo}> = ({index, demo}) => {
	const frame = useCurrentFrame();
	const {width, height} = useVideoConfig();
	const p = interpolate(frame, [0, SEGMENT - 1], [0, 1], clamp);
	return (
		<AbsoluteFill>
			{demo.textOnly ? (
				<>
					<MotionBackground />
					<HtmlInCanvas width={width} height={height} effects={demo.effects(p)}>
						<CardText title="EFFECTS LAB" />
					</HtmlInCanvas>
				</>
			) : demo.overlay ? (
				<>
					<Card title="EFFECTS LAB" />
					<Solid width={width} height={height} effects={demo.effects(p)} style={{mixBlendMode: 'screen', opacity: demo.name === 'Starburst' ? 0.55 : 1}} />
				</>
			) : (
				<HtmlInCanvas width={width} height={height} effects={demo.effects(p)}>
					<Card title="EFFECTS LAB" />
				</HtmlInCanvas>
			)}
			<Label index={index} demo={demo} />
		</AbsoluteFill>
	);
};

export const EffectsShowcase: React.FC = () => {
	return (
		<AbsoluteFill style={{backgroundColor: brand.colors.background}}>
			{DEMOS.map((demo, i) => (
				<Sequence key={demo.name} name={demo.name} from={i * SEGMENT} durationInFrames={SEGMENT}>
					<DemoSegment index={i} demo={demo} />
				</Sequence>
			))}
		</AbsoluteFill>
	);
};

