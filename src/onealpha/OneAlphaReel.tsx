import React from 'react';
import {Video} from '@remotion/media';
import {AbsoluteFill, Sequence, staticFile, useVideoConfig, type CalculateMetadataFunction} from 'remotion';
import {AnimatedCaptions} from '../components/AnimatedCaptions';
import {HookTitle} from './components/HookTitle';
import {BRollCard} from './components/BRollCard';
import {ChecklistPills} from './components/ChecklistPills';
import {KineticNumber} from './components/KineticNumber';
import {EndCard, LogoWatermark} from './components/Logo';
import {reelDurationSeconds, type ReelPlan} from './plan';

// Layer order, back to front:
//   talk plate -> hook title -> speaker matte (hook only, so the words sit BEHIND the speaker)
//   -> B-roll cards -> checklist pills -> kinetic numbers -> captions -> logo watermark -> end card
export const OneAlphaReel: React.FC<{readonly plan: ReelPlan}> = ({plan}) => {
	const {fps} = useVideoConfig();
	const f = (s: number) => Math.round(s * fps);
	const talkFrames = f(plan.talkDuration);
	// captions step aside while a checklist or metric owns the screen centre
	return (
		<AbsoluteFill style={{backgroundColor: '#000'}}>
			<Sequence name="Talk" durationInFrames={talkFrames}>
				<Video src={staticFile(plan.talk)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
			</Sequence>

			{plan.hook ? (
				<Sequence name="Hook" from={f(plan.hook.from)} durationInFrames={f(plan.hook.to - plan.hook.from)}>
					<HookTitle lines={plan.hook.lines} />
					{plan.hook.behindSpeaker && plan.matte ? (
						// same frames as the plate: offset into the matte by the hook start
						<Video src={staticFile(plan.matte)} trimBefore={f(plan.hook.from)} muted style={{position: 'absolute', width: '100%', height: '100%', objectFit: 'cover'}} />
					) : null}
				</Sequence>
			) : null}

			{(plan.broll ?? []).map((b, i) => (
				<Sequence key={`broll-${i}`} name={`B-roll ${i + 1}`} from={f(b.from)} durationInFrames={f(b.to - b.from)}>
					<BRollCard src={b.src} trimBefore={b.trimBefore} caption={b.caption} />
				</Sequence>
			))}

			{plan.checklist ? (
				<Sequence name="Checklist" from={f(plan.checklist.from)} durationInFrames={f(plan.checklist.to - plan.checklist.from)}>
					<ChecklistPills title={plan.checklist.title} items={plan.checklist.items} />
				</Sequence>
			) : null}

			{(plan.metrics ?? []).map((m, i) => (
				<Sequence key={`metric-${i}`} name={`Metric ${m.label}`} from={f(m.from)} durationInFrames={f(m.to - m.from)}>
					<KineticNumber value={m.value} decimals={m.decimals} prefix={m.prefix} suffix={m.suffix} label={m.label} />
				</Sequence>
			))}

			{plan.captions?.length ? (
				<Sequence name="Captions" durationInFrames={talkFrames}>
					<AnimatedCaptions captions={plan.captions} bottom={400} />
				</Sequence>
			) : null}

			{plan.logo?.watermark ? (
				<Sequence name="Watermark" durationInFrames={talkFrames}>
					<LogoWatermark src={plan.logo.src} />
				</Sequence>
			) : null}

			{plan.logo?.endCard ? (
				<Sequence name="End card" from={talkFrames}>
					<EndCard src={plan.logo.src} tagline={plan.logo.tagline} />
				</Sequence>
			) : null}
		</AbsoluteFill>
	);
};

export const calculateReelMetadata: CalculateMetadataFunction<{plan: ReelPlan}> = ({props}) => ({
	durationInFrames: Math.round(reelDurationSeconds(props.plan) * 30),
});
