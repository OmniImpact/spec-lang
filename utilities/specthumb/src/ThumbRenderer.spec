#! Package specthumb
#! Extracts `.specbuild/app-icon.svg` from a `SPECBNDL` executable and rasterizes it to PNG via [SvgRenderer] and [PngCodec].

## Extracts and rasterizes bundled SVG app icons from `SPECBNDL` executables into PNG thumbnails.
Class is ThumbRenderer{
	replace [String] is namespace: ['specthumb'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PngCodec]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', SuitCanvas],
		['base', 'sys', Bundle]
	];

	## Default canonical path where `specbuild` embeds the application SVG icon inside `SPECBNDL`.
	held String is BUNDLED_ICON_PATH: '.specbuild/app-icon.svg';

	## Strips a leading `file://` URI prefix (if passed by a file manager) and returns a filesystem path.
	held Function of String is normalizeInputPath(String is raw){
		if { raw:startsWith(prefix: 'file://') } then {
			return raw:substring(start: 7, end: raw:length());
		}
		return raw;
	}

	## Renders the bundled SVG icon inside [inputPath] at [sizePx]x[sizePx] and writes a PNG to [outputPath].
	held Function of Boolean is renderExecutableIcon(String is inputPath, String is outputPath, Int is sizePx: 128){
		local String is path: ThumbRenderer:normalizeInputPath(raw: inputPath);
		if { path == '' || outputPath == '' } then { return false; }
		local Int is sz: if({ sizePx < 16 }, { 16 }, { if({ sizePx > 1024 }, { 1024 }, { sizePx }) });
		local Bundle is bundle: (autoLoad: false);
		if { !bundle:loadFromFile(path: path) } then { return false; }
		local String is svgSrc: bundle:readText(path: ThumbRenderer:BUNDLED_ICON_PATH, default: '');
		if { svgSrc == '' } then { return false; }

		local SuitCanvas is canvas: (width: sz, height: sz);
		canvas:clear(color: 0);
		local DrawContext is ctx: (canvas: canvas);
		SvgRenderer:shared:draw(
			ctx: ctx,
			svgSrc: svgSrc,
			x: 0,
			y: 0,
			widthPx: sz,
			heightPx: sz,
			useTint: false
		);
		local Boolean is ok: PngCodec:writeCanvas(canvas: canvas, path: outputPath, premultiplied: true);
		canvas:dispose();
		return ok;
	}
}
