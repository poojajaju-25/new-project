import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Fonts are bundled locally in public/fonts so renders never depend on the network.
// Both are variable fonts under the SIL Open Font License.

// Headings: Unbounded, the display font on onealphaventures.com.
export const headingFont = 'Unbounded';
loadFont({
	family: headingFont,
	url: staticFile('fonts/Unbounded-Variable-latin.woff2'),
	weight: '200 900',
	format: 'woff2',
});

// Body, captions and labels: Inter.
export const fontFamily = 'Inter';
loadFont({
	family: fontFamily,
	url: staticFile('fonts/Inter-Variable-latin.woff2'),
	weight: '100 900',
	format: 'woff2',
});
