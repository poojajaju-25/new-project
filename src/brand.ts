// OneAlpha Ventures brand tokens.
// Sampled from the official logo and onealphaventures.com (Dec 2026).
// Replace with values from official brand guidelines if they differ.
export const brand = {
	name: 'OneAlpha Ventures',
	colors: {
		primary: '#AD1F28', // logo red: highlights, accents, transitions
		primaryLight: '#D23A43', // lighter red for glows / gradients on dark backgrounds
		background: '#191919', // site near-black
		surface: '#323231', // site charcoal (header / section backgrounds)
		wordmark: '#6D6D6D', // logo "OneAlpha" wordmark grey
		text: '#FFFFFF',
		offWhite: '#FAFAFA',
		muted: '#E5E5E5', // site light-grey text
	},
} as const;

// Vertical video standard for Reels / Shorts / TikTok.
export const VIDEO = {width: 1080, height: 1920, fps: 30} as const;
