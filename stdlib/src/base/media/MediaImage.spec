#! Package base:media
#! Decoded raster image backed by [PixelCanvas] from an opt-in third-party decoder.

Class is MediaImage{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as File(), MediaPal, as Mem(), as Uri()]],
		['base', 'math', 'crypto', as Pem()],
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

	## Returns `true` if [path] has a supported raster image extension.
	held Function of Boolean is isSupportedImagePath(String is path){
		local String is low: path:toLower();
		if { low:endsWith(suffix: '.png') || low:endsWith(suffix: '.jpg') || low:endsWith(suffix: '.jpeg') } then { return true; }
		if { low:endsWith(suffix: '.gif') || low:endsWith(suffix: '.bmp') || low:endsWith(suffix: '.tga') } then { return true; }
		if { low:endsWith(suffix: '.webp') || low:endsWith(suffix: '.psd') || low:endsWith(suffix: '.hdr') } then { return true; }
		return false;
	}

	local held Function of String is mimeForPath(String is path){
		local String is low: path:toLower();
		if { low:endsWith(suffix: '.jpg') || low:endsWith(suffix: '.jpeg') } then { return 'image/jpeg'; }
		if { low:endsWith(suffix: '.gif') } then { return 'image/gif'; }
		if { low:endsWith(suffix: '.bmp') } then { return 'image/bmp'; }
		if { low:endsWith(suffix: '.webp') } then { return 'image/webp'; }
		return 'image/png';
	}

	local held Function of String is extForMime(String is header){
		local String is low: header:toLower();
		if { low:contains(needle: 'image/jpeg') || low:contains(needle: 'image/jpg') } then { return '.jpg'; }
		if { low:contains(needle: 'image/gif') } then { return '.gif'; }
		if { low:contains(needle: 'image/bmp') } then { return '.bmp'; }
		if { low:contains(needle: 'image/webp') } then { return '.webp'; }
		return '.png';
	}

	## Decodes [path] trying `stb_image` first and falling back to `ffmpeg`.
	held Function of MediaImage is decodeAuto(String is path, String is appName: 'specmedia'){
		if { path == '' || !File:fileExists(path: path) } then { return MediaImage(); }
		local MediaImage is img: MediaImage:decode(lib: 'stb_image', path: path, appName: appName);
		if { !img:valid || img:width <= 0 || img:height <= 0 } then {
			img: MediaImage:decode(lib: 'ffmpeg', path: path, appName: appName);
		}
		return img;
	}

	## Encodes the local image file at [path] into a self-contained `data:image/...;base64,...` URI.
	held Function of String is fileToDataUri(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return ''; }
		local String is modeStr: 'rb';
		local Int is pCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: path), byteOffset: 0);
		local Int is mCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: modeStr), byteOffset: 0);
		local Int is fh: File:rawOpen(pathCstr: pCstr, modeCstr: mCstr);
		if { fh == 0 } then { return ''; }
		File:rawSeek(handle: fh, offset: 0, whence: 2);
		local Int is size: File:rawTell(handle: fh);
		File:rawSeek(handle: fh, offset: 0, whence: 0);
		if { size <= 0 } then {
			File:rawClose(handle: fh);
			return '';
		}
		local Int is buf: Mem:alloc(bytes: size);
		if { buf == 0 } then {
			File:rawClose(handle: fh);
			return '';
		}
		local Int is readBytes: File:rawReadChunk(handle: fh, dstAddr: buf, maxBytes: size);
		File:rawClose(handle: fh);
		local Array of Int is byteList: Array();
		local Int is i: 0;
		while { i < readBytes } {
			byteList:add(item: Mem:loadByte(ptr: buf, byteOffset: i) & 255);
			i: i + 1;
		}
		Mem:free(ptr: buf);
		if { byteList:length() == 0 } then { return ''; }
		local String is b64: Pem:base64Encode(data: byteList);
		return "data:{{MediaImage:mimeForPath(path: path)}};base64,{{b64}}";
	}

	## Decodes a `data:image/...;base64,...` URI into a [MediaImage] via `stb_image`/`ffmpeg`.
	held Function of MediaImage is decodeDataUri(String is href, String is appName: 'specmedia'){
		local Int is commaIdx: href:indexOf(search: ',');
		if { commaIdx <= 5 } then { return MediaImage(); }
		local String is header: href:substring(start: 0, end: commaIdx);
		if { !header:toLower():contains(needle: ';base64') } then { return MediaImage(); }
		local String is payload: href:substring(start: commaIdx + 1, end: href:length());
		local Array of Int is rawBytes: Pem:base64Decode(text: payload);
		if { rawBytes:length() == 0 } then { return MediaImage(); }
		local String is ext: MediaImage:extForMime(header: header);
		local String is tmpPath: File:fileTemp(template: "{{Uri:systemTempDir()}}/spec_img_XXXXXX{{ext}}");
		if { tmpPath == '' } then { return MediaImage(); }
		local Int is n: rawBytes:length();
		local Int is buf: Mem:alloc(bytes: n);
		local MediaImage is result: ();
		if { buf != 0 } then {
			local Int is bi: 0;
			while { bi < n } {
				Mem:storeByte(ptr: buf, byteOffset: bi, val: rawBytes:get(index: bi));
				bi: bi + 1;
			}
			local String is modeStr: 'wb';
			local Int is pCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: tmpPath), byteOffset: 0);
			local Int is mCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: modeStr), byteOffset: 0);
			local Int is fh: File:rawOpen(pathCstr: pCstr, modeCstr: mCstr);
			if { fh != 0 } then {
				File:rawWriteChunk(handle: fh, srcAddr: buf, len: n);
				File:rawClose(handle: fh);
				result: MediaImage:decodeAuto(path: tmpPath, appName: appName);
			}
			Mem:free(ptr: buf);
		}
		File:fileRemove(path: tmpPath);
		return result;
	}

	## Disposes the underlying [PixelCanvas].
	Function is dispose(){
		if { valid } then {
			canvas:dispose();
			valid: false;
		}
	}
}
