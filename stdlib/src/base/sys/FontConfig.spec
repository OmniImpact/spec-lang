#! Package base:sys
#! Pure-Spec Linux Fontconfig (`libfontconfig.so.1`) font discovery via `DynLib`.

Class is FontConfig{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as Defer(), as DynLib(), as Mem(), SpinLock]]
	];

	held SpinLock is fcLock: ();
	# fcFns slots:
	# 0=lib, 1=attempted, 2=FcInit, 3=FcNameParse, 4=FcPatternCreate, 5=FcCharSetCreate,
	# 6=FcCharSetAddChar, 7=FcCharSetDestroy, 8=FcPatternAddCharSet, 9=FcPatternGetCharSet,
	# 10=FcCharSetHasChar, 11=FcConfigSubstitute, 12=FcDefaultSubstitute, 13=FcFontMatch,
	# 14=FcPatternGetString, 15=FcPatternDestroy
	held [Int] is fcFns: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];

	local held Function of Boolean is ensureLocked(){
		if { FontConfig:fcFns:get(index: 0, default: 0) != 0 } then { return true; }
		if { FontConfig:fcFns:get(index: 1, default: 0) != 0 } then { return false; }
		FontConfig:fcFns:set(index: 1, item: 1);
		local Int is lib: DynLib:open(path: 'libfontconfig.so.1');
		if { lib == 0 } then { return false; }
		local [String] is names: [
			'FcInit', 'FcNameParse', 'FcPatternCreate', 'FcCharSetCreate',
			'FcCharSetAddChar', 'FcCharSetDestroy', 'FcPatternAddCharSet', 'FcPatternGetCharSet',
			'FcCharSetHasChar', 'FcConfigSubstitute', 'FcDefaultSubstitute', 'FcFontMatch',
			'FcPatternGetString', 'FcPatternDestroy'
		];
		local Boolean is allOk: true;
		times names:length() { (Int is i)
			local Int is p: DynLib:sym(handle: lib, name: names:get(index: i));
			FontConfig:fcFns:set(index: i + 2, item: p);
			if { p == 0 } then { allOk: false; }
		}
		if { !allOk } then {
			DynLib:close(handle: lib);
			return false;
		}
		FontConfig:fcFns:set(index: 0, item: lib);
		DynLib:callI32_0(fnPtr: FontConfig:fcFns:get(index: 2, default: 0));
		return true;
	}

	local held Function of String is extractFilePath(Int is matchPat){
		local Int is fileKey: CStructBuf:allocCStr(s: 'file');
		local CStructBuf is outPtr: (bytes: 8);
		local Int is fnGetStr: FontConfig:fcFns:get(index: 14, default: 0);
		local Int is rc: DynLib:callI32_4(fnPtr: fnGetStr, a0: matchPat, a1: fileKey, a2: 0, a3: outPtr:addr());
		local Int is fileCstr: outPtr:getI64(offset: 0);
		outPtr:free();
		Mem:free(ptr: fileKey);
		if { rc != 0 || fileCstr == 0 } then { return ''; }
		local Int is len: Mem:cstrLen(cstrAddr: fileCstr);
		return if({ len > 0 }, { Mem:strFromBytes(srcAddr: fileCstr, len: len) }, { '' });
	}

	## Returns the default sans-serif font path from Fontconfig, or `''`.
	held Function of String is defaultSansPath(){
		FontConfig:fcLock:lock();
		Defer:push(action: { FontConfig:fcLock:unlock(); });
		if { !FontConfig:ensureLocked() } then { return ''; }
		local Int is sansStr: CStructBuf:allocCStr(s: 'sans');
		local Int is pat: DynLib:callI64_1(fnPtr: FontConfig:fcFns:get(index: 3, default: 0), a0: sansStr);
		Mem:free(ptr: sansStr);
		if { pat == 0 } then { return ''; }
		DynLib:callI32_3(fnPtr: FontConfig:fcFns:get(index: 11, default: 0), a0: 0, a1: pat, a2: 0);
		DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 12, default: 0), a0: pat);
		local CStructBuf is resBuf: (bytes: 4);
		local Int is matchPat: DynLib:callI64_3(fnPtr: FontConfig:fcFns:get(index: 13, default: 0), a0: 0, a1: pat, a2: resBuf:addr());
		resBuf:free();
		DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 15, default: 0), a0: pat);
		if { matchPat == 0 } then { return ''; }
		local String is out: FontConfig:extractFilePath(matchPat: matchPat);
		DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 15, default: 0), a0: matchPat);
		return out;
	}

	## Finds a Fontconfig font file containing Unicode codepoint [cp], or `''`.
	held Function of String is findFallbackPath(Int is cp){
		if { cp <= 0 } then { return ''; }
		FontConfig:fcLock:lock();
		Defer:push(action: { FontConfig:fcLock:unlock(); });
		if { !FontConfig:ensureLocked() } then { return ''; }
		local Int is cs: DynLib:callI64_0(fnPtr: FontConfig:fcFns:get(index: 5, default: 0));
		local Int is pat: DynLib:callI64_0(fnPtr: FontConfig:fcFns:get(index: 4, default: 0));
		local String is out: '';
		if { cs != 0 && pat != 0 } then {
			local Int is csKey: CStructBuf:allocCStr(s: 'charset');
			DynLib:callI32_2(fnPtr: FontConfig:fcFns:get(index: 6, default: 0), a0: cs, a1: cp);
			DynLib:callI32_3(fnPtr: FontConfig:fcFns:get(index: 8, default: 0), a0: pat, a1: csKey, a2: cs);
			DynLib:callI32_3(fnPtr: FontConfig:fcFns:get(index: 11, default: 0), a0: 0, a1: pat, a2: 0);
			DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 12, default: 0), a0: pat);
			local CStructBuf is tmp: (bytes: 16);
			local Int is matchPat: DynLib:callI64_3(fnPtr: FontConfig:fcFns:get(index: 13, default: 0), a0: 0, a1: pat, a2: tmp:addr());
			if { matchPat != 0 } then {
				local Int is rcCs: DynLib:callI32_4(fnPtr: FontConfig:fcFns:get(index: 9, default: 0), a0: matchPat, a1: csKey, a2: 0, a3: tmp:addr() + 8);
				local Int is mCs: tmp:getI64(offset: 8);
				if { rcCs == 0 && mCs != 0 && DynLib:callI32_2(fnPtr: FontConfig:fcFns:get(index: 10, default: 0), a0: mCs, a1: cp) != 0 } then {
					out: FontConfig:extractFilePath(matchPat: matchPat);
				}
				DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 15, default: 0), a0: matchPat);
			}
			tmp:free();
			Mem:free(ptr: csKey);
		}
		if { pat != 0 } then { DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 15, default: 0), a0: pat); }
		if { cs != 0 } then { DynLib:callVoid_1(fnPtr: FontConfig:fcFns:get(index: 7, default: 0), a0: cs); }
		return out;
	}
}
