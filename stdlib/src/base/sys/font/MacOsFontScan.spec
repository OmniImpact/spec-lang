#! Package base:sys:font
#! Pure-Spec macOS system and fallback font path resolver (parallel to [WinFontScan]).

Class is MacOsFontScan{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'sys', as File()]
	];

	local held Function of String is pickFirst([String] is candidates){
		local String is found: '';
		each candidates { (String is p)
			if { found == '' && File:fileExists(path: p) } then { found: p; }
		}
		return found;
	}

	## Resolves a macOS system font file path matching [mono], [bold], and [italic].
	held Function of String is findStyledPath(Boolean is mono, Boolean is bold, Boolean is italic){
		if { mono } then {
			if { bold && italic } then {
				return MacOsFontScan:pickFirst(candidates: [
					'/System/Library/Fonts/Supplemental/Courier New Bold Italic.ttf',
					'/System/Library/Fonts/Supplemental/Courier New Bold.ttf',
					'/System/Library/Fonts/SFNSMono.ttf'
				]);
			}
			if { bold } then {
				return MacOsFontScan:pickFirst(candidates: [
					'/System/Library/Fonts/Supplemental/Courier New Bold.ttf',
					'/System/Library/Fonts/SFNSMono.ttf',
					'/System/Library/Fonts/Supplemental/Courier New.ttf'
				]);
			}
			if { italic } then {
				return MacOsFontScan:pickFirst(candidates: [
					'/System/Library/Fonts/Supplemental/Courier New Italic.ttf',
					'/System/Library/Fonts/SFNSMonoItalic.ttf',
					'/System/Library/Fonts/SFNSMono.ttf'
				]);
			}
			return MacOsFontScan:pickFirst(candidates: [
				'/System/Library/Fonts/SFNSMono.ttf',
				'/System/Library/Fonts/Supplemental/Courier New.ttf',
				'/System/Library/Fonts/Supplemental/Andale Mono.ttf'
			]);
		}
		if { bold && italic } then {
			return MacOsFontScan:pickFirst(candidates: [
				'/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf',
				'/System/Library/Fonts/Supplemental/Arial Bold.ttf',
				'/System/Library/Fonts/Supplemental/Arial.ttf'
			]);
		}
		if { bold } then {
			return MacOsFontScan:pickFirst(candidates: [
				'/System/Library/Fonts/Supplemental/Arial Bold.ttf',
				'/System/Library/Fonts/Supplemental/Arial.ttf',
				'/System/Library/Fonts/SFNS.ttf'
			]);
		}
		if { italic } then {
			return MacOsFontScan:pickFirst(candidates: [
				'/System/Library/Fonts/Supplemental/Arial Italic.ttf',
				'/System/Library/Fonts/SFNSItalic.ttf',
				'/System/Library/Fonts/Supplemental/Arial.ttf'
			]);
		}
		return MacOsFontScan:pickFirst(candidates: [
			'/System/Library/Fonts/Supplemental/Arial.ttf',
			'/System/Library/Fonts/SFNS.ttf',
			'/System/Library/Fonts/Geneva.ttf'
		]);
	}

	## Resolves a macOS fallback font path for Unicode codepoint [cp].
	held Function of String is findFallbackPath(Int is cp){
		if { cp >= 126976 || (cp >= 9728 && cp <= 10175) } then {
			return MacOsFontScan:pickFirst(candidates: [
				'/System/Library/Fonts/Apple Color Emoji.ttc',
				'/System/Library/Fonts/Apple Symbols.ttf',
				'/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
			]);
		}
		return MacOsFontScan:pickFirst(candidates: [
			'/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
			'/System/Library/Fonts/Apple Symbols.ttf',
			'/System/Library/Fonts/Supplemental/Arial.ttf',
			'/System/Library/Fonts/SFNS.ttf'
		]);
	}
}
