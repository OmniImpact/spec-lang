#! Package base:media
#! Decoded raster image backed by [PixelCanvas] from an opt-in third-party decoder.

Class is MediaImage{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [MediaPal, as Mem()]],
		['base', 'fabric', PixelCanvas],
		['base', 'media', MediaRegistry]
	];

	PixelCanvas is canvas: (width: 1, height: 1);
	Int is width: 0;
	Int is height: 0;
	Boolean is valid: false;

	## Decodes the image at [path] using backend [lib] (`'stb_image'` or `'ffmpeg'`).
	held Function of MediaImage is decode(String is lib, String is path, String is appName: 'specmedia'){
		MediaRegistry:shared:ensureBundledLibsExtracted(appName: appName);
		local MediaImage is img: ();
		local Array of Int is info: MediaPal():decodeImage(lib: lib, path: path);
		if { info:length() < 3 } then { return img; }
		local Int is argbPtr: info:get(index: 0);
		local Int is w: info:get(index: 1);
		local Int is h: info:get(index: 2);
		if { argbPtr != 0 && w > 0 && h > 0 } then {
			local PixelCanvas is c: (width: w, height: h);
			if { c:pixelsAddr() != 0 } then {
				Mem:copy(dst: c:pixelsAddr(), src: argbPtr, bytes: w * h * 4);
				img:canvas: c;
				img:width: w;
				img:height: h;
				img:valid: true;
			} else {
				c:dispose();
			}
			MediaPal():freeNative(lib: lib, ptr: argbPtr);
		}
		return img;
	}

	## Disposes the underlying [PixelCanvas].
	Function is dispose(){
		if { valid } then {
			canvas:dispose();
			valid: false;
		}
	}
}
