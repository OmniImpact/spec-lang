#! Package base:fabric:svg
#! Basic SVG parser and 4x4 subpixel supersampled rasterizer with smart size-keyed caching.

Class is SvgRenderer{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File(), MediaPal, as Mem(), as Uri()]],
		['base', 'math', as Math()],
		['base', 'math', 'crypto', as Pem()],
		['base', 'struct', Array],
		['base', 'data', [Xml, XmlNode]],
		['base', 'fabric', [Color, DrawContext, PixelCanvas]],
		['base', 'fabric', 'svg', [SvgAsset, SvgBitmap, SvgDoc, SvgImage, SvgRasterJob, SvgRasterResult, SvgShape]]
	];

	held SvgRenderer is shared: ();

	Bundle is bundle: ();
	Map of SvgDoc is docCache: Map();
	Map of SvgBitmap is bitmapCache: Map();
	Map of SvgAsset is bundleCache: Map();
	Map of PixelCanvas is imageCache: Map();
	Map of Boolean is pendingKeys: Map();
	Boolean is asyncEnabled: false;
	>>SvgRasterJob<< is reqChannel: ();
	>>SvgRasterResult<< is doneChannel: ();

	## Initializes a new [SvgRenderer] instance.
	replace Function is init(){
		bundle: Bundle();
		docCache: Map();
		bitmapCache: Map();
		bundleCache: Map();
		imageCache: Map();
		pendingKeys: Map();
	}

	## Enables or disables asynchronous off-thread SVG rasterization.
	Function is enableAsync(Boolean is enabled){
		asyncEnabled: enabled;
		if { !enabled } then {
			pendingKeys:clear();
		}
	}

	## Loads and caches a bundled SVG at [path] as an [SvgAsset].
	Function of SvgAsset is loadBundleAsset(String is path){
		if { path == '' } then { return SvgAsset(); }
		if { bundleCache:has(key: path) } then {
			return bundleCache:get(key: path, default: SvgAsset());
		}
		local SvgAsset is asset: (svgSrc: bundle:readText(path: path));
		bundleCache:set(key: path, value: asset);
		return asset;
	}

	## Signals [workerLoop] to exit cleanly.
	Function is stopWorker(){
		reqChannel:push(item: SvgRasterJob(isStop: true));
	}

	## Background worker loop that rasterizes queued SVGs using a thread-local [SvgRenderer].
	Function is workerLoop(){
		local SvgRenderer is worker: ();
		local Boolean is keepGoing: true;
		while { keepGoing } {
			local SvgRasterJob is job: reqChannel:take(default: SvgRasterJob(isStop: true));
			if { job:isStop } then {
				keepGoing: false;
			} else {
				local SvgBitmap is bmp: worker:rasterize(svgSrc: job:svgSrc, widthPx: job:widthPx, heightPx: job:heightPx);
				doneChannel:push(item: SvgRasterResult(cacheKey: job:cacheKey, bitmap: bmp));
			}
		}
	}

	## Drains completed background SVG bitmaps into [bitmapCache] on the UI thread, returning `true` if any arrived.
	Function of Boolean is drainCompleted(){
		local Boolean is any: false;
		local SvgRasterResult is res: doneChannel:pop(default: SvgRasterResult());
		while { res:cacheKey != '' } {
			bitmapCache:set(key: res:cacheKey, value: res:bitmap);
			pendingKeys:remove(key: res:cacheKey);
			any: true;
			res: doneChannel:pop(default: SvgRasterResult());
		}
		return any;
	}

	local Function of Float is parseFloatStr(String is s, Float is def: 0.0){
		local String is t: s:trim();
		if { t == '' } then { return def; }
		local Int is len: t:length();
		local Int is i: 0;
		local Boolean is neg: false;
		local Int is b0: t:byteAt(index: 0) & 255;
		if { b0 == 45 } then { neg: true; i: 1; } else { if { b0 == 43 } then { i: 1; } }
		local Float is val: 0.0;
		local Boolean is anyDigit: false;
		local Boolean is stopInt: false;
		while { i < len && !stopInt } {
			local Int is b: t:byteAt(index: i) & 255;
			if { b >= 48 && b <= 57 } then {
				val: val * 10.0 + ((b - 48) as Float);
				anyDigit: true;
				i: i + 1;
			} else {
				stopInt: true;
			}
		}
		if { i < len && (t:byteAt(index: i) & 255) == 46 } then {
			i: i + 1;
			local Float is div: 10.0;
			local Boolean is stopFrac: false;
			while { i < len && !stopFrac } {
				local Int is b: t:byteAt(index: i) & 255;
				if { b >= 48 && b <= 57 } then {
					val: val + (((b - 48) as Float) / div);
					div: div * 10.0;
					anyDigit: true;
					i: i + 1;
				} else {
					stopFrac: true;
				}
			}
		}
		if { !anyDigit } then { return def; }
		return if({ neg }, { 0.0 - val }, { val });
	}

	local Function of Array of Float is parseNumberList(String is text){
		local Array of Float is out: Array();
		local Int is len: text:length();
		local Int is i: 0;
		while { i < len } {
			local Int is b: text:byteAt(index: i) & 255;
			local Boolean is isNumStart: (b >= 48 && b <= 57) || b == 45 || b == 43 || b == 46;
			if { !isNumStart } then {
				i: i + 1;
			} else {
				local Int is start: i;
				if { b == 45 || b == 43 || b == 46 } then { i: i + 1; }
				local Boolean is seenDot: (b == 46);
				local Boolean is stopNum: false;
				while { i < len && !stopNum } {
					local Int is nb: text:byteAt(index: i) & 255;
					if { nb >= 48 && nb <= 57 } then {
						i: i + 1;
					} else {
						if { nb == 46 && !seenDot } then {
							seenDot: true;
							i: i + 1;
						} else {
							stopNum: true;
						}
					}
				}
				if { i == start } then { i: i + 1; }
				local String is tok: text:substring(start: start, end: i);
				if { tok != '' && tok != '-' && tok != '+' && tok != '.' && tok != '-.' && tok != '+.' } then {
					out:add(item: parseFloatStr(s: tok, def: 0.0));
				}
			}
		}
		return out;
	}

	local Function of Int is parseColor(String is raw, Int is defColor){
		local String is s: raw:trim():toLower();
		if { s == '' || s == 'none' } then { return 0; }
		if { s == 'currentcolor' } then { return defColor; }
		if { s == 'black' } then { return -16777216; }
		if { s == 'white' } then { return -1; }
		if { s:startsWith(prefix: '#') } then {
			return Color:fromHex(hex: s, fallback: Color:fromArgb(argb: defColor)):toArgb();
		}
		return defColor;
	}

	local Function is appendStyleFromNode(XmlNode is node, SvgShape is shape){
		local String is fillAttr: node:attr(name: 'fill', default: '');
		local String is strokeAttr: node:attr(name: 'stroke', default: '');
		local String is swAttr: node:attr(name: 'stroke-width', default: '');
		local Int is defCol: -16777216;
		if { fillAttr == 'none' } then {
			shape:hasFill: false;
		} else {
			if { fillAttr != '' } then {
				shape:hasFill: true;
				shape:fillColor: parseColor(raw: fillAttr, defColor: defCol);
			} else {
				if { strokeAttr == '' } then {
					shape:hasFill: true;
					shape:fillColor: defCol;
				}
			}
		}
		if { strokeAttr != '' && strokeAttr != 'none' } then {
			shape:hasStroke: true;
			shape:strokeColor: parseColor(raw: strokeAttr, defColor: defCol);
		}
		if { swAttr != '' } then {
			local Float is sw: parseFloatStr(s: swAttr, def: 1.5);
			if { sw > 0.0 } then { shape:strokeWidth: sw; }
		}
	}

	local Function is execMoveTo(
		Int is cmd,
		Array of Float is nums,
		XmlNode is node,
		Array of SvgShape is shapes,
		Array of Float is xs,
		Array of Float is ys,
		[Float] is posOut
	){
		local Float is curX: posOut:get(index: 0);
		local Float is curY: posOut:get(index: 1);
		local Int is ni: 0;
		local Int is nCount: nums:length();
		while { ni + 1 < nCount } {
			local Float is nx: nums:get(index: ni);
			local Float is ny: nums:get(index: ni + 1);
			if { cmd == 109 } then { nx: curX + nx; ny: curY + ny; }
			if { ni == 0 } then {
				if { xs:length() > 0 } then {
					local Array of Float is pxs: Array();
					local Array of Float is pys: Array();
					local Int is pi: 0;
					while { pi < xs:length() } {
						pxs:add(item: xs:get(index: pi));
						pys:add(item: ys:get(index: pi));
						pi++;
					}
					local SvgShape is prev: (xs: pxs, ys: pys, closed: false);
					appendStyleFromNode(node: node, shape: prev);
					shapes:add(item: prev);
					xs:clear();
					ys:clear();
				}
				posOut:set(index: 2, item: nx);
				posOut:set(index: 3, item: ny);
			}
			curX: nx;
			curY: ny;
			xs:add(item: curX);
			ys:add(item: curY);
			ni: ni + 2;
		}
		posOut:set(index: 0, item: curX);
		posOut:set(index: 1, item: curY);
	}

	local Function is execLineTo(Int is cmd, Array of Float is nums, Array of Float is xs, Array of Float is ys, [Float] is curPos){
		local Float is curX: curPos:get(index: 0);
		local Float is curY: curPos:get(index: 1);
		local Int is ni: 0;
		local Int is nCount: nums:length();
		while { ni + 1 < nCount } {
			local Float is nx: nums:get(index: ni);
			local Float is ny: nums:get(index: ni + 1);
			if { cmd == 108 } then { nx: curX + nx; ny: curY + ny; }
			curX: nx;
			curY: ny;
			xs:add(item: curX);
			ys:add(item: curY);
			ni: ni + 2;
		}
		curPos:set(index: 0, item: curX);
		curPos:set(index: 1, item: curY);
	}

	local Function is execCubicBezier(Int is cmd, Array of Float is nums, Array of Float is xs, Array of Float is ys, [Float] is curPos){
		local Float is curX: curPos:get(index: 0);
		local Float is curY: curPos:get(index: 1);
		local Int is ni: 0;
		local Int is nCount: nums:length();
		while { ni + 5 < nCount } {
			local Float is c1x: nums:get(index: ni);
			local Float is c1y: nums:get(index: ni + 1);
			local Float is c2x: nums:get(index: ni + 2);
			local Float is c2y: nums:get(index: ni + 3);
			local Float is ex: nums:get(index: ni + 4);
			local Float is ey: nums:get(index: ni + 5);
			if { cmd == 99 } then {
				c1x: curX + c1x; c1y: curY + c1y;
				c2x: curX + c2x; c2y: curY + c2y;
				ex: curX + ex; ey: curY + ey;
			}
			emitCubicSegs(curX: curX, curY: curY, c1x: c1x, c1y: c1y, c2x: c2x, c2y: c2y, ex: ex, ey: ey, xs: xs, ys: ys);
			curX: ex;
			curY: ey;
			ni: ni + 6;
		}
		curPos:set(index: 0, item: curX);
		curPos:set(index: 1, item: curY);
	}

	local Function of Float is execHorizOrVert(
		Int is cmd,
		Array of Float is nums,
		Array of Float is xs,
		Array of Float is ys,
		Float is curVal,
		Float is fixedVal,
		Boolean is isHoriz
	){
		local Float is v: curVal;
		local Int is ni: 0;
		local Int is nCount: nums:length();
		while { ni < nCount } {
			local Float is nv: nums:get(index: ni);
			if { cmd == 104 || cmd == 118 } then { nv: v + nv; }
			v: nv;
			xs:add(item: if({ isHoriz }, { v }, { fixedVal }));
			ys:add(item: if({ isHoriz }, { fixedVal }, { v }));
			ni: ni + 1;
		}
		return v;
	}

	local Function is execQuadBezier(Int is cmd, Array of Float is nums, Array of Float is xs, Array of Float is ys, [Float] is curPos){
		local Float is curX: curPos:get(index: 0);
		local Float is curY: curPos:get(index: 1);
		local Int is ni: 0;
		local Int is nCount: nums:length();
		while { ni + 3 < nCount } {
			local Float is cx1: nums:get(index: ni);
			local Float is cy1: nums:get(index: ni + 1);
			local Float is ex: nums:get(index: ni + 2);
			local Float is ey: nums:get(index: ni + 3);
			if { cmd == 113 } then { cx1: curX + cx1; cy1: curY + cy1; ex: curX + ex; ey: curY + ey; }
			emitQuadraticSegs(curX: curX, curY: curY, cx1: cx1, cy1: cy1, ex: ex, ey: ey, xs: xs, ys: ys);
			curX: ex;
			curY: ey;
			ni: ni + 4;
		}
		curPos:set(index: 0, item: curX);
		curPos:set(index: 1, item: curY);
	}

	local Function of Int is adaptiveCurveSegs(Float is polyLen, Int is minSegs, Int is maxSegs){
		local Int is segs: ((polyLen / 4.0) + 0.5) as Int;
		if { segs < minSegs } then { return minSegs; }
		if { segs > maxSegs } then { return maxSegs; }
		return segs;
	}

	local Function is emitQuadraticSegs(
		Float is curX,
		Float is curY,
		Float is cx1,
		Float is cy1,
		Float is ex,
		Float is ey,
		Array of Float is xs,
		Array of Float is ys
	){
		local Float is polyLen: Math:abs(value: cx1 - curX) + Math:abs(value: cy1 - curY)
			+ Math:abs(value: ex - cx1) + Math:abs(value: ey - cy1);
		local Int is total: adaptiveCurveSegs(polyLen: polyLen, minSegs: 10, maxSegs: 32);
		local Int is seg: 1;
		while { seg <= total } {
			local Float is t: (seg as Float) / (total as Float);
			local Float is u: 1.0 - t;
			xs:add(item: u * u * curX + 2.0 * u * t * cx1 + t * t * ex);
			ys:add(item: u * u * curY + 2.0 * u * t * cy1 + t * t * ey);
			seg: seg + 1;
		}
	}

	local Function is emitCubicSegs(
		Float is curX,
		Float is curY,
		Float is c1x,
		Float is c1y,
		Float is c2x,
		Float is c2y,
		Float is ex,
		Float is ey,
		Array of Float is xs,
		Array of Float is ys
	){
		local Float is polyLen: Math:abs(value: c1x - curX) + Math:abs(value: c1y - curY)
			+ Math:abs(value: c2x - c1x) + Math:abs(value: c2y - c1y)
			+ Math:abs(value: ex - c2x) + Math:abs(value: ey - c2y);
		local Int is total: adaptiveCurveSegs(polyLen: polyLen, minSegs: 12, maxSegs: 48);
		local Int is seg: 1;
		while { seg <= total } {
			local Float is t: (seg as Float) / (total as Float);
			local Float is u: 1.0 - t;
			xs:add(item: u * u * u * curX + 3.0 * u * u * t * c1x + 3.0 * u * t * t * c2x + t * t * t * ex);
			ys:add(item: u * u * u * curY + 3.0 * u * u * t * c1y + 3.0 * u * t * t * c2y + t * t * t * ey);
			seg: seg + 1;
		}
	}

	local Function is parsePathData(String is d, XmlNode is node, Array of SvgShape is shapes){
		local Int is len: d:length();
		local Int is i: 0;
		local Float is curX: 0.0;
		local Float is curY: 0.0;
		local Float is startX: 0.0;
		local Float is startY: 0.0;
		local Array of Float is xs: Array();
		local Array of Float is ys: Array();
		local Int is cmd: 0;

		while { i < len } {
			local Int is b: d:byteAt(index: i) & 255;
			local Boolean is isCmd: (b >= 65 && b <= 90) || (b >= 97 && b <= 122);
			if { isCmd } then {
				cmd: b;
				i: i + 1;
				if { cmd == 90 || cmd == 122 } then {
					if { xs:length() > 0 } then {
						local SvgShape is sh: (xs: xs, ys: ys, closed: true);
						appendStyleFromNode(node: node, shape: sh);
						shapes:add(item: sh);
						xs: Array();
						ys: Array();
					}
					curX: startX;
					curY: startY;
				}
			} else {
				local Boolean is isNum: (b >= 48 && b <= 57) || b == 45 || b == 43 || b == 46;
				if { !isNum } then {
					i: i + 1;
				} else {
					local Int is nStart: i;
					local Boolean is stopArgs: false;
					while { i < len && !stopArgs } {
						local Int is nb: d:byteAt(index: i) & 255;
						if { (nb >= 65 && nb <= 90) || (nb >= 97 && nb <= 122) } then {
							stopArgs: true;
						} else {
							i: i + 1;
						}
					}
					local Array of Float is nums: parseNumberList(text: d:substring(start: nStart, end: i));
					local Int is ni: 0;
					local Int is nCount: nums:length();
					## M / m
					if { cmd == 77 || cmd == 109 } then {
						local [Float] is posOut: [curX, curY, startX, startY];
						execMoveTo(cmd: cmd, nums: nums, node: node, shapes: shapes, xs: xs, ys: ys, posOut: posOut);
						curX: posOut:get(index: 0);
						curY: posOut:get(index: 1);
						startX: posOut:get(index: 2);
						startY: posOut:get(index: 3);
						if { cmd == 77 } then { cmd: 76; } else { cmd: 108; }
					} else { if { cmd == 76 || cmd == 108 } then { # L / l
						local [Float] is lp: [curX, curY];
						execLineTo(cmd: cmd, nums: nums, xs: xs, ys: ys, curPos: lp);
						curX: lp:get(index: 0);
						curY: lp:get(index: 1);
					} else { if { cmd == 72 || cmd == 104 } then { # H / h
						curX: execHorizOrVert(cmd: cmd, nums: nums, xs: xs, ys: ys, curVal: curX, fixedVal: curY, isHoriz: true);
					} else { if { cmd == 86 || cmd == 118 } then { # V / v
						curY: execHorizOrVert(cmd: cmd, nums: nums, xs: xs, ys: ys, curVal: curY, fixedVal: curX, isHoriz: false);
					} else { if { cmd == 81 || cmd == 113 } then { # Q / q (quadratic bezier flattened to 6 segments)
						local [Float] is qp: [curX, curY];
						execQuadBezier(cmd: cmd, nums: nums, xs: xs, ys: ys, curPos: qp);
						curX: qp:get(index: 0);
						curY: qp:get(index: 1);
					} else { if { cmd == 67 || cmd == 99 } then { # C / c (cubic bezier flattened to 8 segments)
						local [Float] is cp: [curX, curY];
						execCubicBezier(cmd: cmd, nums: nums, xs: xs, ys: ys, curPos: cp);
						curX: cp:get(index: 0);
						curY: cp:get(index: 1);
					} } } } } }
				}
			}
		}

		if { xs:length() > 0 } then {
			local SvgShape is rem: (xs: xs, ys: ys, closed: false);
			appendStyleFromNode(node: node, shape: rem);
			shapes:add(item: rem);
		}
	}

	local Function of PixelCanvas is decodeImagePath(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return PixelCanvas(width: 1, height: 1); }
		local MediaPal is mp: ();
		local Array of Int is info: mp:decodeImage(lib: 'stb_image', path: path);
		local String is usedLib: 'stb_image';
		if { info:length() < 3 } then {
			info: mp:decodeImage(lib: 'ffmpeg', path: path);
			usedLib: 'ffmpeg';
		}
		if { info:length() < 3 } then { return PixelCanvas(width: 1, height: 1); }
		local Int is argbPtr: info:get(index: 0);
		local Int is w: info:get(index: 1);
		local Int is h: info:get(index: 2);
		local PixelCanvas is out: (width: 1, height: 1);
		if { argbPtr != 0 && w > 0 && h > 0 } then {
			local PixelCanvas is c: (width: w, height: h);
			if { c:pixelsAddr() != 0 } then {
				Mem:copy(dst: c:pixelsAddr(), src: argbPtr, bytes: w * h * 4);
				out: c;
			} else {
				c:dispose();
			}
			mp:freeNative(lib: usedLib, ptr: argbPtr);
		}
		return out;
	}

	local Function of String is extForDataMime(String is header){
		local String is low: header:toLower();
		if { low:contains(needle: 'image/jpeg') || low:contains(needle: 'image/jpg') } then { return '.jpg'; }
		if { low:contains(needle: 'image/gif') } then { return '.gif'; }
		if { low:contains(needle: 'image/bmp') } then { return '.bmp'; }
		if { low:contains(needle: 'image/webp') } then { return '.webp'; }
		return '.png';
	}

	local Function of PixelCanvas is decodeDataUri(String is href){
		local Int is commaIdx: href:indexOf(search: ',');
		if { commaIdx <= 5 } then { return PixelCanvas(width: 1, height: 1); }
		local String is header: href:substring(start: 0, end: commaIdx);
		if { !header:toLower():contains(needle: ';base64') } then { return PixelCanvas(width: 1, height: 1); }
		local String is payload: href:substring(start: commaIdx + 1, end: href:length());
		local Array of Int is rawBytes: Pem:base64Decode(text: payload);
		if { rawBytes:length() == 0 } then { return PixelCanvas(width: 1, height: 1); }
		local String is ext: extForDataMime(header: header);
		local String is tmpPath: File:fileTemp(template: "{{Uri:systemTempDir()}}/spec_svg_img_XXXXXX{{ext}}");
		if { tmpPath == '' } then { return PixelCanvas(width: 1, height: 1); }
		local Int is n: rawBytes:length();
		local Int is buf: Mem:alloc(bytes: n);
		local PixelCanvas is result: (width: 1, height: 1);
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
				result: decodeImagePath(path: tmpPath);
			}
			Mem:free(ptr: buf);
		}
		File:fileRemove(path: tmpPath);
		return result;
	}

	local Function of PixelCanvas is decodeImageHref(String is href){
		if { href == '' } then { return PixelCanvas(width: 1, height: 1); }
		if { imageCache:has(key: href) } then {
			return imageCache:get(key: href, default: PixelCanvas(width: 1, height: 1));
		}
		local PixelCanvas is result: if(
			{ href:startsWith(prefix: 'data:') },
			{ decodeDataUri(href: href) },
			{ decodeImagePath(path: href) }
		);
		imageCache:set(key: href, value: result);
		return result;
	}

	local Function is addImageElement(XmlNode is node, Array of SvgImage is images, Array of Int is orderCounter){
		local Float is ix: parseFloatStr(s: node:attr(name: 'x', default: '0'));
		local Float is iy: parseFloatStr(s: node:attr(name: 'y', default: '0'));
		local Float is iw: parseFloatStr(s: node:attr(name: 'width', default: '0'));
		local Float is ih: parseFloatStr(s: node:attr(name: 'height', default: '0'));
		if { iw <= 0.0 || ih <= 0.0 } then { return; }
		local String is href: node:attr(name: 'href', default: '');
		if { href == '' } then { href: node:attr(name: 'xlink:href', default: ''); }
		if { href == '' } then { return; }
		local Float is op: parseFloatStr(s: node:attr(name: 'opacity', default: '1'), def: 1.0);
		if { op < 0.0 } then { op: 0.0; }
		if { op > 1.0 } then { op: 1.0; }
		local PixelCanvas is pc: decodeImageHref(href: href);
		local Int is z: orderCounter:get(index: 0);
		orderCounter:set(index: 0, item: z + 1);
		images:add(item: SvgImage(
			x: ix, y: iy, w: iw, h: ih, opacity: op, href: href, zOrder: z,
			pixelW: pc:width, pixelH: pc:height, argbAddr: pc:pixelsAddr()
		));
	}

	local Function is collectXmlShapes(
		XmlNode is node,
		Array of SvgShape is shapes,
		Array of SvgImage is images,
		Array of Int is orderCounter
	){
		local String is t: node:tag:toLower();
		local Int is prevShapes: shapes:length();
		if { t == 'path' } then {
			parsePathData(d: node:attr(name: 'd', default: ''), node: node, shapes: shapes);
		} else { if { t == 'line' } then {
			local Float is x1: parseFloatStr(s: node:attr(name: 'x1', default: '0'));
			local Float is y1: parseFloatStr(s: node:attr(name: 'y1', default: '0'));
			local Float is x2: parseFloatStr(s: node:attr(name: 'x2', default: '0'));
			local Float is y2: parseFloatStr(s: node:attr(name: 'y2', default: '0'));
			local SvgShape is sh: (xs: Array([x1, x2]), ys: Array([y1, y2]), closed: false);
			appendStyleFromNode(node: node, shape: sh);
			shapes:add(item: sh);
		} else { if { t == 'rect' } then {
			local Float is rx: parseFloatStr(s: node:attr(name: 'x', default: '0'));
			local Float is ry: parseFloatStr(s: node:attr(name: 'y', default: '0'));
			local Float is rw: parseFloatStr(s: node:attr(name: 'width', default: '0'));
			local Float is rh: parseFloatStr(s: node:attr(name: 'height', default: '0'));
			if { rw > 0.0 && rh > 0.0 } then {
				local SvgShape is sh: (
					xs: Array([rx, rx + rw, rx + rw, rx]),
					ys: Array([ry, ry, ry + rh, ry + rh]),
					closed: true
				);
				appendStyleFromNode(node: node, shape: sh);
				shapes:add(item: sh);
			}
		} else { if { t == 'polyline' || t == 'polygon' } then {
			local Array of Float is nums: parseNumberList(text: node:attr(name: 'points', default: ''));
			local Array of Float is pxs: Array();
			local Array of Float is pys: Array();
			local Int is pi: 0;
			while { pi + 1 < nums:length() } {
				pxs:add(item: nums:get(index: pi));
				pys:add(item: nums:get(index: pi + 1));
				pi: pi + 2;
			}
			if { pxs:length() >= 2 } then {
				local SvgShape is sh: (xs: pxs, ys: pys, closed: (t == 'polygon'));
				appendStyleFromNode(node: node, shape: sh);
				shapes:add(item: sh);
			}
		} else { if { t == 'circle' } then {
			addCircleShape(node: node, shapes: shapes);
		} else { if { t == 'image' } then {
			addImageElement(node: node, images: images, orderCounter: orderCounter);
		} } } } } }

		while { prevShapes < shapes:length() } {
			local Int is z: orderCounter:get(index: 0);
			shapes:get(index: prevShapes):zOrder: z;
			orderCounter:set(index: 0, item: z + 1);
			prevShapes: prevShapes + 1;
		}

		local Int is ci: 0;
		while { ci < node:children:length() } {
			collectXmlShapes(
				node: node:children:get(index: ci),
				shapes: shapes,
				images: images,
				orderCounter: orderCounter
			);
			ci: ci + 1;
		}
	}

	local Function is addCircleShape(XmlNode is node, Array of SvgShape is shapes){
		local Float is cx: parseFloatStr(s: node:attr(name: 'cx', default: '0'));
		local Float is cy: parseFloatStr(s: node:attr(name: 'cy', default: '0'));
		local Float is r: parseFloatStr(s: node:attr(name: 'r', default: '0'));
		if { r <= 0.0 } then { return; }
		local Array of Float is cxs: Array();
		local Array of Float is cys: Array();
		local Int is segs: 20;
		local Int is si: 0;
		while { si < segs } {
			local Float is ang: ((si as Float) * 6.283185307) / (segs as Float);
			cxs:add(item: cx + r * Math:cos(value: ang));
			cys:add(item: cy + r * Math:sin(value: ang));
			si: si + 1;
		}
		local SvgShape is sh: (xs: cxs, ys: cys, closed: true);
		appendStyleFromNode(node: node, shape: sh);
		shapes:add(item: sh);
	}

	## Computes/returns parse (`SvgDoc`) from [svgSrc].
	Function of SvgDoc is parse(String is svgSrc){
		if { docCache:has(key: svgSrc) } then {
			return docCache:get(key: svgSrc, default: SvgDoc());
		}
		local XmlNode is root: Xml():parseOrEmpty(input: svgSrc);
		local XmlNode is svgNode: if({ root:tag:toLower() == 'svg' }, { root }, { root:firstByTag(tagName: 'svg') });
		local Float is vx: 0.0;
		local Float is vy: 0.0;
		local Float is vw: 24.0;
		local Float is vh: 24.0;
		local String is vb: svgNode:attr(name: 'viewBox', default: '');
		if { vb != '' } then {
			local Array of Float is vnums: parseNumberList(text: vb);
			if { vnums:length() >= 4 } then {
				vx: vnums:get(index: 0);
				vy: vnums:get(index: 1);
				vw: vnums:get(index: 2);
				vh: vnums:get(index: 3);
			}
		} else {
			local Float is aw: parseFloatStr(s: svgNode:attr(name: 'width', default: '24'), def: 24.0);
			local Float is ah: parseFloatStr(s: svgNode:attr(name: 'height', default: '24'), def: 24.0);
			if { aw > 0.0 } then { vw: aw; }
			if { ah > 0.0 } then { vh: ah; }
		}
		if { vw <= 0.0 } then { vw: 24.0; }
		if { vh <= 0.0 } then { vh: 24.0; }
		local Array of SvgShape is shapes: Array();
		local Array of SvgImage is images: Array();
		local Array of Int is orderCounter: Array([0]);
		collectXmlShapes(node: svgNode, shapes: shapes, images: images, orderCounter: orderCounter);
		local SvgDoc is doc: (viewX: vx, viewY: vy, viewW: vw, viewH: vh, shapes: shapes, images: images);
		docCache:set(key: svgSrc, value: doc);
		return doc;
	}

	local Function of Boolean is pointInPolygon(Float is px, Float is py, Array of Float is xs, Array of Float is ys){
		local Int is n: xs:length();
		if { n < 3 } then { return false; }
		local Boolean is inside: false;
		local Int is i: 0;
		local Int is j: n - 1;
		while { i < n } {
			local Float is xi: xs:get(index: i);
			local Float is yi: ys:get(index: i);
			local Float is xj: xs:get(index: j);
			local Float is yj: ys:get(index: j);
			if { (yi > py) != (yj > py) } then {
				local Float is hitX: ((xj - xi) * (py - yi)) / (yj - yi) + xi;
				if { px < hitX } then { inside: !inside; }
			}
			j: i;
			i: i + 1;
		}
		return inside;
	}

	local Function of Float is distSqToSegment(Float is px, Float is py, Float is ax, Float is ay, Float is bx, Float is by){
		local Float is dx: bx - ax;
		local Float is dy: by - ay;
		local Float is len2: dx * dx + dy * dy;
		if { len2 <= 0.000001 } then {
			local Float is ex: px - ax;
			local Float is ey: py - ay;
			return ex * ex + ey * ey;
		}
		local Float is t: ((px - ax) * dx + (py - ay) * dy) / len2;
		if { t < 0.0 } then { t: 0.0; }
		if { t > 1.0 } then { t: 1.0; }
		local Float is cx: ax + t * dx;
		local Float is cy: ay + t * dy;
		local Float is ex: px - cx;
		local Float is ey: py - cy;
		return ex * ex + ey * ey;
	}

	local Function of Boolean is pointOnStroke(Float is px, Float is py, SvgShape is sh, Float is halfW){
		local Int is n: sh:xs:length();
		if { n < 2 } then { return false; }
		local Float is r2: halfW * halfW;
		local Int is count: if({ sh:closed }, { n }, { n - 1 });
		local Int is i: 0;
		while { i < count } {
			local Int is j: if({ i + 1 < n }, { i + 1 }, { 0 });
			local Float is d2: distSqToSegment(
				px: px, py: py,
				ax: sh:xs:get(index: i), ay: sh:ys:get(index: i),
				bx: sh:xs:get(index: j), by: sh:ys:get(index: j)
			);
			if { d2 <= r2 } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function of Int is blendSampleOver(Int is dst, Int is src){
		local Int is sa: (src >> 24) & 255;
		if { sa <= 0 } then { return dst; }
		if { sa >= 255 || dst == -1 } then { return src; }
		local Int is da: (dst >> 24) & 255;
		local Int is invSa: 255 - sa;
		local Int is sr: (src >> 16) & 255;
		local Int is sg: (src >> 8) & 255;
		local Int is sb: src & 255;
		local Int is dr: (dst >> 16) & 255;
		local Int is dg: (dst >> 8) & 255;
		local Int is db: dst & 255;
		local Int is outA: sa + ((da * invSa + 127) / 255);
		local Int is outR: (sr * sa + dr * invSa + 127) / 255;
		local Int is outG: (sg * sa + dg * invSa + 127) / 255;
		local Int is outB: (sb * sa + db * invSa + 127) / 255;
		return (outA << 24) | (outR << 16) | (outG << 8) | outB;
	}

	local Function of Int is sampleImageAt(SvgImage is img, Float is vpx, Float is vpy){
		if { img:argbAddr == 0 || img:pixelW <= 0 || img:pixelH <= 0 } then { return -1; }
		if { vpx < img:x || vpx >= img:x + img:w || vpy < img:y || vpy >= img:y + img:h } then { return -1; }
		local Float is u: (vpx - img:x) / img:w;
		local Float is v: (vpy - img:y) / img:h;
		local Int is sx: (u * (img:pixelW as Float)) as Int;
		local Int is sy: (v * (img:pixelH as Float)) as Int;
		if { sx < 0 } then { sx: 0; }
		if { sx >= img:pixelW } then { sx: img:pixelW - 1; }
		if { sy < 0 } then { sy: 0; }
		if { sy >= img:pixelH } then { sy: img:pixelH - 1; }
		local Int is px: Mem:loadI32(ptr: img:argbAddr, byteOffset: (sy * img:pixelW + sx) * 4);
		local Int is a: ((px >> 24) & 255);
		if { img:opacity < 1.0 } then {
			a: ((a as Float) * img:opacity) as Int;
			if { a < 0 } then { a: 0; }
			if { a > 255 } then { a: 255; }
		}
		if { a <= 0 } then { return -1; }
		return (a << 24) | (px & 16777215);
	}

	local Function of Int is sampleDocAt(SvgDoc is doc, Float is vpx, Float is vpy){
		local Int is sampleColor: -1;
		local Int is si: 0;
		local Int is ii: 0;
		local Int is sLen: doc:shapes:length();
		local Int is iLen: doc:images:length();
		while { si < sLen || ii < iLen } {
			local Boolean is takeShape: true;
			if { si >= sLen } then {
				takeShape: false;
			} else { if { ii < iLen } then {
				if { doc:images:get(index: ii):zOrder < doc:shapes:get(index: si):zOrder } then {
					takeShape: false;
				}
			} }
			if { takeShape } then {
				local SvgShape is sh: doc:shapes:get(index: si);
				if { sh:hasFill && pointInPolygon(px: vpx, py: vpy, xs: sh:xs, ys: sh:ys) } then {
					sampleColor: sh:fillColor;
				}
				if { sh:hasStroke && pointOnStroke(px: vpx, py: vpy, sh: sh, halfW: sh:strokeWidth * 0.5) } then {
					sampleColor: sh:strokeColor;
				}
				si: si + 1;
			} else {
				local Int is imgCol: sampleImageAt(img: doc:images:get(index: ii), vpx: vpx, vpy: vpy);
				if { imgCol != -1 } then {
					sampleColor: blendSampleOver(dst: sampleColor, src: imgCol);
				}
				ii: ii + 1;
			}
		}
		return sampleColor;
	}

	local Function of SvgBitmap is rasterizeDoc(SvgDoc is doc, String is cacheKey, Int is widthPx, Int is heightPx){
		if { widthPx <= 0 || heightPx <= 0 } then { return SvgBitmap(); }
		if { bitmapCache:has(key: cacheKey) } then {
			return bitmapCache:get(key: cacheKey, default: SvgBitmap());
		}

		local Int is totalPix: widthPx * heightPx;
		local Int is maskAddr: Mem:alloc(bytes: totalPix);
		local Int is argbAddr: Mem:alloc(bytes: totalPix * 4);
		Mem:set(dst: maskAddr, byteVal: 0, bytes: totalPix);
		Mem:set(dst: argbAddr, byteVal: 0, bytes: totalPix * 4);

		local Float is sxScale: doc:viewW / (widthPx as Float);
		local Float is syScale: doc:viewH / (heightPx as Float);
		local Int is py: 0;
		while { py < heightPx } {
			local Int is px: 0;
			while { px < widthPx } {
				local Int is hits: 0;
				local Int is aSum: 0;
				local Int is rSum: 0;
				local Int is gSum: 0;
				local Int is bSum: 0;
				local Int is sy: 0;
				while { sy < 4 } {
					local Float is vpy: doc:viewY + (((py as Float) + (((sy as Float) + 0.5) / 4.0)) * syScale);
					local Int is sx: 0;
					while { sx < 4 } {
						local Float is vpx: doc:viewX + (((px as Float) + (((sx as Float) + 0.5) / 4.0)) * sxScale);
						local Int is sampleColor: sampleDocAt(doc: doc, vpx: vpx, vpy: vpy);
						local Int is sa: if({ sampleColor != -1 }, { (sampleColor >> 24) & 255 }, { 0 });
						if { sa > 0 } then {
							hits: hits + 1;
							aSum: aSum + sa;
							rSum: rSum + ((sampleColor >> 16) & 255);
							gSum: gSum + ((sampleColor >> 8) & 255);
							bSum: bSum + (sampleColor & 255);
						}
						sx: sx + 1;
					}
					sy: sy + 1;
				}
				if { hits > 0 } then {
					local Int is cov: aSum / 16;
					if { cov > 255 } then { cov: 255; }
					local Int is idx: py * widthPx + px;
					Mem:storeByte(ptr: maskAddr, byteOffset: idx, val: cov);
					local Int is outR: ((rSum / hits) * cov + 127) / 255;
					local Int is outG: ((gSum / hits) * cov + 127) / 255;
					local Int is outB: ((bSum / hits) * cov + 127) / 255;
					Mem:storeI32(ptr: argbAddr, byteOffset: idx * 4, val: (cov << 24) | (outR << 16) | (outG << 8) | outB);
				}
				px: px + 1;
			}
			py: py + 1;
		}

		local SvgBitmap is bmp: (width: widthPx, height: heightPx, maskAddr: maskAddr, argbAddr: argbAddr);
		bitmapCache:set(key: cacheKey, value: bmp);
		return bmp;
	}

	## Computes/returns rasterize (`SvgBitmap`) from [svgSrc], [widthPx], [heightPx].
	Function of SvgBitmap is rasterize(String is svgSrc, Int is widthPx, Int is heightPx){
		if { widthPx <= 0 || heightPx <= 0 } then { return SvgBitmap(); }
		local String is cacheKey: "{{svgSrc}}:{{widthPx}}x{{heightPx}}";
		if { bitmapCache:has(key: cacheKey) } then {
			return bitmapCache:get(key: cacheKey, default: SvgBitmap());
		}
		return rasterizeDoc(doc: :parse(svgSrc: svgSrc), cacheKey: cacheKey, widthPx: widthPx, heightPx: heightPx);
	}

	## Rasterizes a pre-parsed [SvgAsset] at ([widthPx], [heightPx]) without re-parsing XML.
	Function of SvgBitmap is rasterizeAsset(SvgAsset is asset, Int is widthPx, Int is heightPx){
		if { asset:isEmpty() || widthPx <= 0 || heightPx <= 0 } then { return SvgBitmap(); }
		local String is cacheKey: "{{asset:svgSrc}}:{{widthPx}}x{{heightPx}}";
		if { bitmapCache:has(key: cacheKey) } then {
			return bitmapCache:get(key: cacheKey, default: SvgBitmap());
		}
		return rasterizeDoc(doc: asset:doc, cacheKey: cacheKey, widthPx: widthPx, heightPx: heightPx);
	}

	## Returns a cached [SvgBitmap] for [asset], or queues background rasterization when [asyncEnabled] is true.
	Function of SvgBitmap is tryGetAssetBitmap(SvgAsset is asset, Int is widthPx, Int is heightPx){
		if { asset:isEmpty() || widthPx <= 0 || heightPx <= 0 } then { return SvgBitmap(); }
		local String is cacheKey: "{{asset:svgSrc}}:{{widthPx}}x{{heightPx}}";
		if { bitmapCache:has(key: cacheKey) } then {
			return bitmapCache:get(key: cacheKey, default: SvgBitmap());
		}
		if { !asyncEnabled } then {
			return rasterizeAsset(asset: asset, widthPx: widthPx, heightPx: heightPx);
		}
		if { !pendingKeys:has(key: cacheKey) } then {
			pendingKeys:set(key: cacheKey, value: true);
			reqChannel:push(item: SvgRasterJob(cacheKey: cacheKey, svgSrc: asset:svgSrc, widthPx: widthPx, heightPx: heightPx));
		}
		return SvgBitmap();
	}

	## Returns a cached [SvgBitmap], or when [asyncEnabled] is true, queues background rasterization and returns an empty bitmap.
	Function of SvgBitmap is tryGetBitmap(String is svgSrc, Int is widthPx, Int is heightPx){
		if { svgSrc == '' || widthPx <= 0 || heightPx <= 0 } then { return SvgBitmap(); }
		local String is cacheKey: "{{svgSrc}}:{{widthPx}}x{{heightPx}}";
		if { bitmapCache:has(key: cacheKey) } then {
			return bitmapCache:get(key: cacheKey, default: SvgBitmap());
		}
		if { !asyncEnabled } then {
			return rasterize(svgSrc: svgSrc, widthPx: widthPx, heightPx: heightPx);
		}
		if { !pendingKeys:has(key: cacheKey) } then {
			pendingKeys:set(key: cacheKey, value: true);
			reqChannel:push(item: SvgRasterJob(cacheKey: cacheKey, svgSrc: svgSrc, widthPx: widthPx, heightPx: heightPx));
		}
		return SvgBitmap();
	}

	local Function is drawBitmap(
		DrawContext is ctx,
		SvgBitmap is bmp,
		Int is x,
		Int is y,
		Int is tintColor,
		Boolean is useTint,
		Int is opacity
	){
		if { bmp:width <= 0 || bmp:height <= 0 } then { return; }
		if { useTint } then {
			local Int is effTint: tintColor;
			if { opacity < 255 } then {
				local Int is ta: (tintColor >> 24) & 255;
				local Int is na: (ta * opacity) / 255;
				effTint: (na << 24) | (tintColor & 16777215);
			}
			ctx:blendTintedArgbBuffer(x: x, y: y, w: bmp:width, h: bmp:height, argbAddr: bmp:argbAddr, tintColor: effTint);
		} else {
			ctx:blendArgbBuffer(x: x, y: y, w: bmp:width, h: bmp:height, argbAddr: bmp:argbAddr, opacity: opacity);
		}
	}

	## Draws a pre-parsed [SvgAsset] onto [ctx] at ([x], [y]) sized ([widthPx], [heightPx]).
	Function is drawAsset(
		DrawContext is ctx,
		SvgAsset is asset,
		Int is x,
		Int is y,
		Int is widthPx,
		Int is heightPx,
		Int is tintColor: 0,
		Boolean is useTint: false,
		Int is opacity: 255
	){
		if { asset:isEmpty() || widthPx <= 0 || heightPx <= 0 || opacity <= 0 } then { return; }
		drawBitmap(
			ctx: ctx,
			bmp: tryGetAssetBitmap(asset: asset, widthPx: widthPx, heightPx: heightPx),
			x: x,
			y: y,
			tintColor: tintColor,
			useTint: useTint,
			opacity: opacity
		);
	}

	## Executes draw with [ctx], [svgSrc], [x], [y], ....
	Function is draw(
		DrawContext is ctx,
		String is svgSrc,
		Int is x,
		Int is y,
		Int is widthPx,
		Int is heightPx,
		Int is tintColor: 0,
		Boolean is useTint: false,
		Int is opacity: 255
	){
		if { svgSrc == '' || widthPx <= 0 || heightPx <= 0 || opacity <= 0 } then { return; }
		drawBitmap(
			ctx: ctx,
			bmp: tryGetBitmap(svgSrc: svgSrc, widthPx: widthPx, heightPx: heightPx),
			x: x,
			y: y,
			tintColor: tintColor,
			useTint: useTint,
			opacity: opacity
		);
	}
}
