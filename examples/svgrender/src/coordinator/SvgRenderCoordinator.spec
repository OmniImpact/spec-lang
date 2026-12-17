#! Package svgrender:coordinator
#! Main coordinator validating CLI options, rasterizing SVG, and dispatching output.

## Coordinator implementing [ISvgRenderCoordinator].
Class of ISvgRenderCoordinator is SvgRenderCoordinator{
	replace [String] is namespace: ['svgrender', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['svgrender', 'coordinator', 'interfaces', [ISvgRasterizer, ISvgRenderCoordinator, InMemorySvgRasterizer]],
		['svgrender', 'util', ImageEncoder],
		['svgrender', 'view', CliView]
	];

	local ISvgRasterizer is rasterizer: InMemorySvgRasterizer();
	local CliView is view: ();

	## Initializes [SvgRenderCoordinator] with [rasterizer] and [view].
	replace Function is init(
		ISvgRasterizer is rasterizer: InMemorySvgRasterizer(),
		CliView is view: ()
	){
		:rasterizer: rasterizer;
		:view: view;
	}

	local Function of Int is parseHexArgb(String is hex){
		local String is s: hex:trim():toUpper();
		if { s:startsWith(prefix: '0X') } then {
			s: s:substring(start: 2, end: s:length());
		} else if { s:startsWith(prefix: '#') } then {
			s: s:substring(start: 1, end: s:length());
		}
		if { s:length() == 6 } then { s: "FF{{s}}"; }
		if { s:length() != 8 } then { return 0xFF0F172A; }
		local Int is val: 0;
		times s:length() { (Int is i)
			local Int is code: s:byteAt(index: i, default: 48);
			local Int is digit: 0;
			if { code >= 48 && code <= 57 } then {
				digit: code - 48;
			} else if { code >= 65 && code <= 70 } then {
				digit: 10 + (code - 65);
			}
			val: (val << 4) | digit;
		}
		return val;
	}

	replace Function of Int is runRender(String is inputPath, String is outPath, Int is size, String is bgHex){
		if { inputPath:trim() == '' } then {
			view:printError(msg: 'Missing required --input <file.svg> argument.');
			return 1;
		}
		if { outPath:trim() == '' } then {
			view:printError(msg: 'Missing required --out <file.bmp|file.ppm> argument.');
			return 1;
		}
		local Int is effSize: if({ size <= 0 }, { 256 }, { size });
		local String is svgSrc: rasterizer:readSvgFile(path: inputPath);
		if { svgSrc:trim() == '' } then {
			view:printError(msg: "Could not read SVG file: {{inputPath}}");
			return 1;
		}

		local Int is bgArgb: parseHexArgb(hex: bgHex);
		local PixelCanvas is canvas: rasterizer:renderSvg(svgSrc: svgSrc, size: effSize, bgArgb: bgArgb);
		local String is lowOut: outPath:trim():toLower();
		local Boolean is ok: false;
		if { lowOut:endsWith(suffix: '.ppm') } then {
			ok: rasterizer:writeTextFile(path: outPath, content: ImageEncoder:encodePpm(canvas: canvas));
		} else {
			ok: rasterizer:writeBytesFile(path: outPath, bytes: ImageEncoder:encodeBmpBytes(canvas: canvas));
		}
		if { !ok } then {
			view:printError(msg: "Failed to write output image: {{outPath}}");
			return 1;
		}
		view:printInfo(msg: "Rendered {{inputPath}} -> {{outPath}} ({{effSize}}x{{effSize}})");
		return 0;
	}
}
