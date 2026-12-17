#! Package svgrender:coordinator:interfaces
#! Outbound port for reading SVG files, rasterizing SVGs, and writing output images.

## Outbound I/O and rasterization port for `svgrender`.
Interface is ISvgRasterizer{
	replace [String] is namespace: ['svgrender', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'struct', Array]
	];

	## Reads SVG text from [path], or returns `''` if unreadable.
	Function of String is readSvgFile(String is path);

	## Rasterizes [svgSrc] at [size]x[size] over [bgArgb] into a [PixelCanvas].
	Function of PixelCanvas is renderSvg(String is svgSrc, Int is size, Int is bgArgb);

	## Writes text [content] to [path]; returns `true` on success.
	Function of Boolean is writeTextFile(String is path, String is content);

	## Writes raw [bytes] to [path]; returns `true` on success.
	Function of Boolean is writeBytesFile(String is path, Array of Int is bytes);
}

## In-memory [ISvgRasterizer] stub for headless unit tests.
Class of ISvgRasterizer is InMemorySvgRasterizer{
	replace [String] is namespace: ['svgrender', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['svgrender', 'coordinator', 'interfaces', ISvgRasterizer]
	];

	Map of String is files: Map();
	Map of String is writtenText: Map();
	Map of Array of Int is writtenBytes: Map();

	replace Function of String is readSvgFile(String is path){
		return files:get(key: path, default: '');
	}

	replace Function of PixelCanvas is renderSvg(String is svgSrc, Int is size, Int is bgArgb){
		local PixelCanvas is canvas: (width: size, height: size);
		canvas:clear(color: bgArgb);
		return canvas;
	}

	replace Function of Boolean is writeTextFile(String is path, String is content){
		writtenText:set(key: path, value: content);
		return true;
	}

	replace Function of Boolean is writeBytesFile(String is path, Array of Int is bytes){
		writtenBytes:set(key: path, value: bytes);
		return true;
	}
}
