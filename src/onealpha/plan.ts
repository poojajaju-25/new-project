import type {Caption} from '@remotion/captions';

// The edit plan: everything a OneAlpha reel needs, as JSON. Times are seconds on the CUT plate
// (after prep_talk.py removed the silences). Paths are relative to public/ (staticFile()).
export type ReelPlan = {
	readonly talk: string; // e.g. 'projects/first-video/talk.mp4'
	readonly talkDuration: number; // seconds (cuts.json plate_duration)
	readonly matte?: string; // 'projects/first-video/talk-matte.webm' (hook seconds only)
	readonly hook?: {readonly lines: string[]; readonly from: number; readonly to: number; readonly behindSpeaker: boolean};
	readonly broll?: {readonly src: string; readonly from: number; readonly to: number; readonly trimBefore?: number; readonly caption?: string}[];
	readonly checklist?: {readonly title?: string; readonly from: number; readonly to: number; readonly items: {readonly text: string; readonly at: number}[]};
	readonly metrics?: {readonly value: number; readonly decimals?: number; readonly prefix?: string; readonly suffix?: string; readonly label: string; readonly from: number; readonly to: number}[];
	readonly captions?: Caption[];
	readonly logo?: {readonly src: string; readonly watermark: boolean; readonly endCard: boolean; readonly tagline?: string};
};

export const END_CARD_SECONDS = 1.5;

export const reelDurationSeconds = (plan: ReelPlan) => plan.talkDuration + (plan.logo?.endCard ? END_CARD_SECONDS : 0);
