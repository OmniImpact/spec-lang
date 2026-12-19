#! Package base:sys:font
#! Pure-Spec Windows system font directory scanner and TTF style/codepoint matcher.

Class is WinFontScan{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as Dir(), as File(), as Mem(), as Process(), SpinLock]]
	];

	held SpinLock is scanLock: ();
	held [Int] is scanDone: [0];
	held Array of String is fontPaths: Array();
	held [Int] is fontFlags: [];
	held [Int] is fontScores: [];

	local held Function of Int is u16(Int is buf, Int is off){
		local Int is hi: Mem:loadByte(ptr: buf, byteOffset: off) & 255;
		local Int is lo: Mem:loadByte(ptr: buf, byteOffset: off + 1) & 255;
		return (hi << 8) | lo;
	}

	local held Function of Int is i16(Int is buf, Int is off){
		local Int is v: WinFontScan:u16(buf: buf, off: off);
		return if({ v >= 32768 }, { v - 65536 }, { v });
	}

	local held Function of Int is u32(Int is buf, Int is off){
		local Int is b0: Mem:loadByte(ptr: buf, byteOffset: off) & 255;
		local Int is b1: Mem:loadByte(ptr: buf, byteOffset: off + 1) & 255;
		local Int is b2: Mem:loadByte(ptr: buf, byteOffset: off + 2) & 255;
		local Int is b3: Mem:loadByte(ptr: buf, byteOffset: off + 3) & 255;
		return (b0 << 24) | (b1 << 16) | (b2 << 8) | b3;
	}

	local held Function of Int is cstrOf(String is s){
		local Int is addr: Mem:objToAddr(obj: s);
		return if({ addr != 0 }, { Mem:loadI64(ptr: addr, byteOffset: 0) }, { 0 });
	}

	local held Function of Boolean is readAt(Int is fh, Int is offset, Int is buf, Int is len){
		if { File:rawSeek(handle: fh, offset: offset, whence: 0) != 0 } then { return false; }
		return File:rawReadChunk(handle: fh, dstAddr: buf, maxBytes: len) == len;
	}

	local held Function of String is defaultFontsDir(){
		local String is winDir: Process:getEnv(key: 'WINDIR', default: '');
		if { winDir == '' } then { winDir: Process:getEnv(key: 'SystemRoot', default: ''); }
		if { winDir == '' } then { return ''; }
		return "{{winDir}}\\Fonts";
	}

	## Inspects a TTF/OTF file at [path] and returns `[flags, score]` (or `[]` if unsuitable).
	## `flags` bits: `1`=mono, `2`=bold, `4`=italic.
	held Function of [Int] is inspectTtf(String is path){
		if { path == '' } then { return []; }
		local Int is fh: File:rawOpen(pathCstr: WinFontScan:cstrOf(s: path), modeCstr: WinFontScan:cstrOf(s: 'rb'));
		if { fh == 0 } then { return []; }
		Defer:push(action: { File:rawClose(handle: fh); });
		local Int is buf: Mem:alloc(bytes: 1024);
		if { buf == 0 } then { return []; }
		Defer:push(action: { Mem:free(ptr: buf); });
		if { File:rawReadChunk(handle: fh, dstAddr: buf, maxBytes: 12) != 12 } then { return []; }
		local Int is ver: WinFontScan:u32(buf: buf, off: 0);
		if { ver != 65536 && ver != 1330926671 } then { return []; }
		local Int is numTables: WinFontScan:u16(buf: buf, off: 4);
		if { numTables <= 0 || numTables > 64 } then { return []; }
		if { File:rawReadChunk(handle: fh, dstAddr: buf, maxBytes: numTables * 16) != numTables * 16 } then { return []; }

		local Int is offOs2: 0;
		local Int is lenOs2: 0;
		local Int is offPost: 0;
		local Int is lenPost: 0;
		local Int is offHead: 0;
		local Int is lenHead: 0;
		local Boolean is hasCmap: false;
		times numTables { (Int is i)
			local Int is r: i * 16;
			local Int is tag: WinFontScan:u32(buf: buf, off: r);
			local Int is off: WinFontScan:u32(buf: buf, off: r + 8);
			local Int is len: WinFontScan:u32(buf: buf, off: r + 12);
			match [
				{ tag == 1330851634 }: { offOs2: off; lenOs2: len; },
				{ tag == 1886352244 }: { offPost: off; lenPost: len; },
				{ tag == 1751474532 }: { offHead: off; lenHead: len; },
				{ tag == 1668112752 }: { hasCmap: true; },
				else: {}
			]
		}
		if { !hasCmap || offOs2 == 0 || lenOs2 < 68 } then { return []; }
		if { !WinFontScan:readAt(fh: fh, offset: offOs2, buf: buf, len: 68) } then { return []; }

		local Int is weight: WinFontScan:u16(buf: buf, off: 4);
		local Int is widthCls: WinFontScan:u16(buf: buf, off: 6);
		local Int is pan0: Mem:loadByte(ptr: buf, byteOffset: 32) & 255;
		local Int is pan1: Mem:loadByte(ptr: buf, byteOffset: 33) & 255;
		local Int is pan3: Mem:loadByte(ptr: buf, byteOffset: 35) & 255;
		local Int is ur1: WinFontScan:u32(buf: buf, off: 42);
		local Int is fsSel: WinFontScan:u16(buf: buf, off: 62);
		if { pan0 == 5 || (ur1 & 1) == 0 } then { return []; }

		local Int is fixedPitch: 0;
		if { offPost != 0 && lenPost >= 16 && WinFontScan:readAt(fh: fh, offset: offPost, buf: buf, len: 16) } then {
			fixedPitch: WinFontScan:u32(buf: buf, off: 12);
		}
		local Int is macStyle: 0;
		if { offHead != 0 && lenHead >= 48 && WinFontScan:readAt(fh: fh, offset: offHead, buf: buf, len: 48) } then {
			macStyle: WinFontScan:u16(buf: buf, off: 44);
		}

		local Boolean is isMono: fixedPitch != 0 || pan3 == 9;
		local Boolean is isBold: (fsSel & 32) != 0 || (macStyle & 1) != 0 || weight >= 600;
		local Boolean is isItalic: (fsSel & 1) != 0 || (macStyle & 2) != 0;
		local Int is score: 100;
		if { pan0 == 2 } then { score: score + 50; }
		else if { pan0 == 4 } then { score: score - 20; }
		if { widthCls == 5 } then { score: score + 30; }
		if { weight == if({ isBold }, { 700 }, { 400 }) } then { score: score + 20; }
		if { !isMono && pan1 >= 11 && pan1 <= 15 } then { score: score + 25; }
		if { isMono && fixedPitch != 0 && pan3 == 9 } then { score: score + 25; }

		local Int is flags: if({ isMono }, { 1 }, { 0 }) | if({ isBold }, { 2 }, { 0 }) | if({ isItalic }, { 4 }, { 0 });
		return [flags, score];
	}

	local held Function of Boolean is cmapLookupF4(Int is sub, Int is subLen, Int is cp){
		if { cp > 65535 || subLen < 16 } then { return false; }
		local Int is segX2: WinFontScan:u16(buf: sub, off: 6);
		if { (segX2 & 1) != 0 } then { return false; }
		local Int is segCount: segX2 / 2;
		if { segCount <= 0 || 16 + segCount * 8 > subLen } then { return false; }
		local Int is endOff: 14;
		local Int is startOff: endOff + segX2 + 2;
		local Int is deltaOff: startOff + segX2;
		local Int is rangeOff: deltaOff + segX2;
		local Int is lo: 0;
		local Int is hi: segCount - 1;
		while { lo <= hi } {
			local Int is mid: (lo + hi) / 2;
			local Int is ec: WinFontScan:u16(buf: sub, off: endOff + mid * 2);
			if { cp > ec } then {
				lo: mid + 1;
			} else {
				local Int is sc: WinFontScan:u16(buf: sub, off: startOff + mid * 2);
				if { cp < sc } then {
					hi: mid - 1;
				} else {
					if { ec == 65535 && sc == 65535 } then { return false; }
					local Int is ro: WinFontScan:u16(buf: sub, off: rangeOff + mid * 2);
					local Int is delta: WinFontScan:i16(buf: sub, off: deltaOff + mid * 2);
					if { ro == 0 } then { return ((cp + delta) & 65535) != 0; }
					local Int is gOff: rangeOff + mid * 2 + ro + (cp - sc) * 2;
					if { gOff + 2 > subLen } then { return false; }
					local Int is gid: WinFontScan:u16(buf: sub, off: gOff);
					return gid != 0 && ((gid + delta) & 65535) != 0;
				}
			}
		}
		return false;
	}

	local held Function of Boolean is cmapLookupF12(Int is sub, Int is subLen, Int is cp){
		if { subLen < 16 } then { return false; }
		local Int is nGroups: WinFontScan:u32(buf: sub, off: 12);
		if { nGroups <= 0 || 16 + nGroups * 12 > subLen } then { return false; }
		local Int is lo: 0;
		local Int is hi: nGroups;
		while { lo < hi } {
			local Int is mid: lo + (hi - lo) / 2;
			local Int is g: 16 + mid * 12;
			local Int is sc: WinFontScan:u32(buf: sub, off: g);
			local Int is ec: WinFontScan:u32(buf: sub, off: g + 4);
			if { cp < sc } then {
				hi: mid;
			} else if { cp > ec } then {
				lo: mid + 1;
			} else {
				local Int is sg: WinFontScan:u32(buf: sub, off: g + 8);
				return (sg + (cp - sc)) != 0;
			}
		}
		return false;
	}

	## Returns `true` if the TTF/OTF file at [path] contains a non-zero glyph mapping for [cp].
	held Function of Boolean is ttfHasCodepoint(String is path, Int is cp){
		if { path == '' || cp < 0 } then { return false; }
		local Int is fh: File:rawOpen(pathCstr: WinFontScan:cstrOf(s: path), modeCstr: WinFontScan:cstrOf(s: 'rb'));
		if { fh == 0 } then { return false; }
		Defer:push(action: { File:rawClose(handle: fh); });
		local Int is hdr: Mem:alloc(bytes: 1024);
		if { hdr == 0 } then { return false; }
		Defer:push(action: { Mem:free(ptr: hdr); });
		if { File:rawReadChunk(handle: fh, dstAddr: hdr, maxBytes: 12) != 12 } then { return false; }
		local Int is ver: WinFontScan:u32(buf: hdr, off: 0);
		if { ver != 65536 && ver != 1330926671 } then { return false; }
		local Int is numTables: WinFontScan:u16(buf: hdr, off: 4);
		if { numTables <= 0 || numTables > 64 } then { return false; }
		if { File:rawReadChunk(handle: fh, dstAddr: hdr, maxBytes: numTables * 16) != numTables * 16 } then { return false; }

		local Int is offCmap: 0;
		local Int is lenCmap: 0;
		times numTables { (Int is i)
			local Int is r: i * 16;
			if { offCmap == 0 && WinFontScan:u32(buf: hdr, off: r) == 1668112752 } then {
				offCmap: WinFontScan:u32(buf: hdr, off: r + 8);
				lenCmap: WinFontScan:u32(buf: hdr, off: r + 12);
			}
		}
		if { offCmap == 0 || lenCmap < 4 || lenCmap > 16777216 } then { return false; }
		local Int is cmap: Mem:alloc(bytes: lenCmap);
		if { cmap == 0 } then { return false; }
		Defer:push(action: { Mem:free(ptr: cmap); });
		if { !WinFontScan:readAt(fh: fh, offset: offCmap, buf: cmap, len: lenCmap) } then { return false; }

		local Int is nSub: WinFontScan:u16(buf: cmap, off: 2);
		if { 4 + nSub * 8 > lenCmap } then { return false; }
		local Int is offF12: 0;
		local Int is offF4: 0;
		times nSub { (Int is i)
			local Int is rec: 4 + i * 8;
			local Int is pid: WinFontScan:u16(buf: cmap, off: rec);
			local Int is eid: WinFontScan:u16(buf: cmap, off: rec + 2);
			local Int is subOff: WinFontScan:u32(buf: cmap, off: rec + 4);
			if { subOff + 4 <= lenCmap } then {
				local Int is fmt: WinFontScan:u16(buf: cmap, off: subOff);
				if { fmt == 12 && ((pid == 3 && eid == 10) || (pid == 0 && eid == 4)) } then {
					offF12: subOff;
				} else if { fmt == 4 && ((pid == 3 && eid == 1) || pid == 0) } then {
					if { offF4 == 0 || (pid == 3 && eid == 1) } then { offF4: subOff; }
				}
			}
		}
		if { offF12 != 0 && WinFontScan:cmapLookupF12(sub: cmap + offF12, subLen: lenCmap - offF12, cp: cp) } then {
			return true;
		}
		if { offF4 != 0 && cp <= 65535 } then {
			return WinFontScan:cmapLookupF4(sub: cmap + offF4, subLen: lenCmap - offF4, cp: cp);
		}
		return false;
	}

	local held Function is ensureScannedLocked(){
		if { WinFontScan:scanDone:get(index: 0, default: 0) != 0 } then { return; }
		WinFontScan:scanDone:set(index: 0, item: 1);
		local String is fontsDir: WinFontScan:defaultFontsDir();
		if { fontsDir == '' || !Dir:isDir(path: fontsDir) } then { return; }
		local Array of String is files: Dir:dirList(path: fontsDir);
		each files { (String is name)
			local String is lower: name:toLower();
			if { lower:endsWith(suffix: '.ttf') } then {
				local String is full: "{{fontsDir}}\\{{name}}";
				local [Int] is info: WinFontScan:inspectTtf(path: full);
				if { info:length() == 2 } then {
					WinFontScan:fontPaths:add(item: full);
					WinFontScan:fontFlags:push(item: info:get(index: 0, default: 0));
					WinFontScan:fontScores:push(item: info:get(index: 1, default: 0));
				}
			}
		}
	}

	## Finds the best matching Windows system font for [mono], [bold], [italic].
	held Function of String is findStyledPath(Boolean is mono, Boolean is bold, Boolean is italic){
		WinFontScan:scanLock:lock();
		Defer:push(action: { WinFontScan:scanLock:unlock(); });
		WinFontScan:ensureScannedLocked();
		local Int is n: WinFontScan:fontPaths:length();
		if { n == 0 } then { return ''; }
		local Int is wantMono: if({ mono }, { 1 }, { 0 });
		local Int is wantBold: if({ bold }, { 2 }, { 0 });
		local Int is wantItalic: if({ italic }, { 4 }, { 0 });
		local String is bestPath: '';
		local Int is bestRank: -100000;
		times n { (Int is i)
			local Int is fl: WinFontScan:fontFlags:get(index: i, default: 0);
			if { (fl & 1) == wantMono } then {
				local Int is rank: WinFontScan:fontScores:get(index: i, default: 0);
				if { (fl & 2) == wantBold } then { rank: rank + 200; }
				if { (fl & 4) == wantItalic } then { rank: rank + 200; }
				if { rank > bestRank } then {
					bestRank: rank;
					bestPath: WinFontScan:fontPaths:get(index: i, default: '');
				}
			}
		}
		return bestPath;
	}

	## Finds a Windows system font file containing a glyph for Unicode codepoint [cp].
	held Function of String is findFallbackPath(Int is cp){
		if { cp <= 0 } then { return ''; }
		local String is fontsDir: WinFontScan:defaultFontsDir();
		if { fontsDir == '' || !Dir:isDir(path: fontsDir) } then { return ''; }
		local [String] is priority: [
			'seguiemj.ttf', 'seguisym.ttf', 'segoeui.ttf', 'seguihis.ttf', 'arial.ttf',
			'tahoma.ttf', 'consola.ttf', 'times.ttf', 'Nirmala.ttf', 'malgun.ttf',
			'leelawui.ttf', 'ebrima.ttf', 'gadugi.ttf', 'sylfaen.ttf', 'mvboli.ttf',
			'javatext.ttf', 'mmrtext.ttf', 'taile.ttf', 'phagspa.ttf'
		];
		local String is hit: '';
		each priority { (String is name)
			local String is full: "{{fontsDir}}\\{{name}}";
			if { WinFontScan:ttfHasCodepoint(path: full, cp: cp) } then {
				hit: full;
				breakLoop();
			}
		}
		if { hit != '' } then { return hit; }
		local Array of String is files: Dir:dirList(path: fontsDir);
		each files { (String is name)
			if { name:toLower():endsWith(suffix: '.ttf') } then {
				local String is full: "{{fontsDir}}\\{{name}}";
				if { WinFontScan:ttfHasCodepoint(path: full, cp: cp) } then {
					hit: full;
					breakLoop();
				}
			}
		}
		return hit;
	}
}
