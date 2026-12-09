import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Fonts are bundled locally in public/fonts so renders never depend on the network.
// Inter (SIL Open Font License) is a variable font: one file covers weights 100–900.
// Drop official OneAlpha brand fonts into public/fonts and register them the same way.
export const fontFamily = 'Inter';

loadFont({
	family: fontFamily,
	url: staticFile('fonts/Inter-Variable-latin.woff2'),
	weight: '100 900',
	format: 'woff2',
});
