#! Package specdraw:util
#! Builds custom [SvgCursor] droplet cursors for color swatch drags.

## Stateless helper constructing tinted droplet [SvgCursor] instances from palette drag payloads.
Class is DropCursorUtil{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', SvgCursor],
		['specdraw', 'model', ColorPalette]
	];

	## Builds a 24x24 droplet [SvgCursor] for palette drag [payload].
	held Function of SvgCursor is buildDropCursor(String is payload){
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: 0);
		local Int is alpha: (col >> 24) & 255;
		local String is dropPath: 'M12 2 C10 6, 4.5 11.2, 4.5 15.5 C4.5 19.7, 7.8 22.2, 12 22.2 C16.2 22.2, 19.5 19.7, 19.5 15.5 C19.5 11.2, 14 6, 12 2 Z';
		local String is shineSvg: '<path d="M9.3 11.8 C7.9 13.6, 7.6 15.6, 8.3 17.4" fill="none" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="1.7" stroke-linecap="round"/><circle cx="9.6" cy="19.1" r="0.9" fill="#FFFFFF" fill-opacity="0.65"/>';
		local String is svgSrc: if({ alpha == 0 }, {
			"<svg viewBox=\"0 0 24 24\"><path d=\"{{dropPath}}\" fill=\"#FFFFFF\" stroke=\"#18181E\" stroke-width=\"1.4\" stroke-linejoin=\"round\"/><line x1=\"8\" y1=\"12\" x2=\"16\" y2=\"19\" stroke=\"#D32F2F\" stroke-width=\"1.8\" stroke-linecap=\"round\"/>{{shineSvg}}</svg>"
		}, {
			local String is hex: DropCursorUtil:rgbHex(argb: col);
			"<svg viewBox=\"0 0 24 24\"><path d=\"{{dropPath}}\" fill=\"#{{hex}}\" stroke=\"#18181E\" stroke-width=\"1.4\" stroke-linejoin=\"round\"/>{{shineSvg}}</svg>"
		});
		return SvgCursor(
			asset: SvgAsset(svgSrc: svgSrc),
			sizePx: 26,
			hotX: 13,
			hotY: 2
		);
	}

	local held Function of String is rgbHex(Int is argb){
		local String is d: '0123456789ABCDEF';
		local Int is n5: (argb >> 20) & 15;
		local Int is n4: (argb >> 16) & 15;
		local Int is n3: (argb >> 12) & 15;
		local Int is n2: (argb >> 8) & 15;
		local Int is n1: (argb >> 4) & 15;
		local Int is n0: argb & 15;
		return "{{d:substring(start: n5, end: n5 + 1)}}{{d:substring(start: n4, end: n4 + 1)}}{{d:substring(start: n3, end: n3 + 1)}}{{d:substring(start: n2, end: n2 + 1)}}{{d:substring(start: n1, end: n1 + 1)}}{{d:substring(start: n0, end: n0 + 1)}}";
	}
}
