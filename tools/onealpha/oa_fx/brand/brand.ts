// OneAlpha Ventures brand tokens (official values supplied by OneAlpha, Dec 2026).
export const brand = {
	name: 'OneAlpha Ventures',
	colors: {
		primary: '#B5191D', // Primary Crimson
		primaryLight: '#D8343A', // lighter crimson for glows / highlighted words on dark backgrounds
		slate: '#666666', // Slate Grey
		white: '#FFFFFF', // Crisp White
		glass: 'rgba(20, 23, 26, 0.8)', // Dark Frosted Glass (cards, pills, caption plates)
		glassBorder: 'rgba(255, 255, 255, 0.14)',
		background: '#191919', // near-black base (from onealphaventures.com)
		surface: '#323231', // charcoal panels (from onealphaventures.com)
		wordmark: '#666666', // = slate; kept for older components
		text: '#FFFFFF',
		offWhite: '#FAFAFA',
		muted: '#E5E5E5',
	},
	// Frosted-glass recipe used by cards, pills and caption plates.
	glassStyle: {
		backgroundColor: 'rgba(20, 23, 26, 0.8)',
		backdropFilter: 'blur(24px) saturate(140%)',
		WebkitBackdropFilter: 'blur(24px) saturate(140%)',
		border: '2px solid rgba(255, 255, 255, 0.14)',
		boxShadow: '0 24px 60px rgba(0, 0, 0, 0.45)',
	},
	logo: 'brand/onealpha-logo.png', // staticFile() path; synced from ./references/onealpha-logo.png
} as const;

// Vertical video standard for Reels / Shorts / TikTok.
export const VIDEO = {width: 1080, height: 1920, fps: 30} as const;

// Instagram/TikTok UI-safe zone (keep text and logo inside).
export const SAFE = {top: 220, bottom: 380, side: 70} as const;
