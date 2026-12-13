#! Package base:media
#! Thread-safe [PixelCanvas] cache backed by [MediaImage] for file paths and `data:` URIs.

## Thread-safe raster image cache decoding local paths and `data:` URIs via `stb_image`/`ffmpeg`.
Class is MediaImageCache{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'sys', [as Defer(), SpinLock]],
		['base', 'struct', Map],
		['base', 'fabric', PixelCanvas],
		['base', 'media', MediaImage]
	];

	held MediaImageCache is shared: ();

	String is appName: 'specmedia';
	local Map of PixelCanvas is cache: Map();
	local SpinLock is lock: ();

	local Function of Boolean is hasCached(String is href){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		return cache:has(key: href);
	}

	local Function of PixelCanvas is getCached(String is href){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		return cache:get(key: href, default: PixelCanvas(width: 1, height: 1));
	}

	## Configures the application bundle name used when extracting third-party media libs.
	Function is setAppName(String is name){
		appName: name;
	}

	## Stores a pre-decoded [PixelCanvas] under [href].
	Function is cacheCanvas(String is href, PixelCanvas is pc){
		lock:lock();
		Defer:push(action: local Function(){ lock:unlock(); });
		cache:set(key: href, value: pc);
	}

	## Returns the cached [PixelCanvas] for [href], decoding on demand if not yet cached.
	Function of PixelCanvas is getOrDecode(String is href){
		if { href == '' } then { return PixelCanvas(width: 1, height: 1); }
		if { hasCached(href: href) } then {
			return getCached(href: href);
		}
		local MediaImage is img: if(
			{ href:startsWith(prefix: 'data:') },
			{ MediaImage:decodeDataUri(href: href, appName: appName) },
			{ MediaImage:decodeAuto(path: href, appName: appName) }
		);
		local PixelCanvas is decoded: if({ img:valid }, { img:canvas }, { PixelCanvas(width: 1, height: 1) });
		if { img:valid && decoded:pixelsAddr() != 0 && (decoded:width > 1 || decoded:height > 1) } then {
			cacheCanvas(href: href, pc: decoded);
		}
		return decoded;
	}
}
