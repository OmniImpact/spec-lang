#! Package base:fabric:svg
#! Parsed SVG asset holding source text and pre-parsed [SvgDoc] geometry for reuse across widgets and windows.

Class is SvgAsset{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'fabric', 'svg', [SvgDoc, SvgRenderer]]
	];

	String is svgSrc: '';
	SvgDoc is doc: ();

	## Parses [svgSrc] into a reusable [SvgDoc] on initialization.
	replace Function is init(String is svgSrc: ''){
		:svgSrc: svgSrc;
		if { svgSrc != '' } then {
			doc: SvgRenderer:shared:parse(svgSrc: svgSrc);
		}
	}

	## Returns `true` when this asset has no SVG source text.
	Function of Boolean is isEmpty(){
		svgSrc == ''
	}

	## Loads and caches a bundled SVG at [path] as an [SvgAsset].
	held Function of SvgAsset is fromBundle(String is path){
		return SvgRenderer:shared:loadBundleAsset(path: path);
	}

	## Normalizes a `String | SvgAsset` value into an [SvgAsset].
	held Function of SvgAsset is from(String | SvgAsset is svg){
		return Conditional:match(on: svg, when: [
			String: local Function of SvgAsset(String is s){ return SvgAsset(svgSrc: s); },
			SvgAsset: local Function of SvgAsset(SvgAsset is a){ return a; }
		]);
	}
}
