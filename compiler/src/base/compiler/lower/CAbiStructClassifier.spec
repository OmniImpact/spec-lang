#! Package base:compiler:lower
#! Target-aware C-ABI struct-by-value classifier for `DynLib:callStruct`,
#! `DynLib:structVal`, `DynLib:callSret`, and `DynLib:byVal`.
##
## Classifies comma-separated C scalar field layouts (e.g. `'f64,f64'`,
## `'f64,f64,f64,f64'`, `'i32,f32,i32'`, `'i64,f64'`) into exact LLVM ABI
## descriptors (`reg:<llvmTy>`, `sret:<bytes>`, `byval:<bytes>`, `copyptr:<bytes>`)
## for System V x86-64 (Linux/macOS), AAPCS64/Darwin ARM64, and Win64.

Class is CAbiStructClassifier{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Process(), ProcessPipe]]
	];

	held String is HOST_ARCH: CAbiStructClassifier:detectHostArch();

	local held Function of String is detectHostArch(){
		local String is os: Process:osName();
		if { os == 'windows' } then {
			local String is pa: Process:getEnv(key: 'PROCESSOR_ARCHITECTURE', default: 'AMD64'):toUpper();
			if { pa:contains(needle: 'ARM64') || pa:contains(needle: 'AARCH64') } then {
				return 'arm64';
			}
			return 'x86_64';
		}
		local ProcessPipe is pp: ();
		if { pp:spawn(command: 'uname', args: Array(['-m'])) } then {
			local String is out: '';
			local Int is tries: 0;
			while { tries < 50 && (pp:isAlive() || out == '') } {
				local String is ch: pp:readChunk(maxBytes: 128);
				if { ch != '' } then { out: "{{out}}{{ch}}"; }
				else { Process:sleep(milliseconds: 5); }
				tries++;
			}
			pp:close();
			local String is m: out:trim():toLower();
			if { m == 'arm64' || m == 'aarch64' } then { return 'arm64'; }
		}
		return 'x86_64';
	}

	## Returns the cached host CPU architecture (`'arm64'` or `'x86_64'`).
	held Function of String is hostArch(){
		return CAbiStructClassifier:HOST_ARCH;
	}

	local held Function of Int is fieldSize(String is f){
		if { f == 'i8' || f == 'u8' } then { return 1; }
		if { f == 'i16' || f == 'u16' } then { return 2; }
		if { f == 'i32' || f == 'u32' || f == 'f32' } then { return 4; }
		return 8;
	}

	local held Function of Boolean is fieldIsFloat(String is f){
		return f == 'f32' || f == 'f64';
	}

	local held Function of Int is alignUp(Int is off, Int is align){
		if { align <= 1 } then { return off; }
		local Int is rem: off % align;
		if { rem == 0 } then { return off; }
		return off + (align - rem);
	}

	local held Function of String is intChunkType(Int is bytes){
		if { bytes <= 1 } then { return 'i8'; }
		if { bytes <= 2 } then { return 'i16'; }
		if { bytes <= 4 } then { return 'i32'; }
		return 'i64';
	}

	local held Function of String is sseChunkType(Array of String is fields, Array of Int is offs, Int is lo, Int is hi){
		local Int is f32Count: 0;
		local Int is f64Count: 0;
		times fields:length() { (Int is i)
			local String is f: fields:get(index: i, default: '');
			local Int is fo: offs:get(index: i, default: 0);
			local Int is fEnd: fo + CAbiStructClassifier:fieldSize(f: f);
			if { fo < hi && fEnd > lo } then {
				if { f == 'f32' } then { f32Count++; }
				if { f == 'f64' } then { f64Count++; }
			}
		}
		if { f64Count > 0 } then { return 'double'; }
		if { f32Count >= 2 } then { return '<2 x float>'; }
		return 'float';
	}

	## Classifies a large struct of [size] bytes passed or returned by value.
	held Function of String is classifyLarge(Int is size, Boolean is isReturn, String is targetOs, String is targetArch){
		if { isReturn } then { return "sret:{{size}}"; }
		if { targetOs == 'windows' || targetArch == 'arm64' } then {
			return "copyptr:{{size}}";
		}
		return "byval:{{size}}";
	}

	## Classifies a C struct described by comma-separated scalar fields [layout]
	## (e.g. `'f64,f64'`, `'f64,f64,f64,f64'`, `'i32,f32,i32'`, `'i64,f64'`)
	## for [isReturn] on ([targetOs], [targetArch]).
	held Function of String is classifyLayout(String is layout, Boolean is isReturn, String is targetOs, String is targetArch){
		local Array of String is rawParts: layout:split(delimiter: ',');
		local Array of String is fields: Array();
		local Array of Int is offs: Array();
		local Int is cur: 0;
		local Int is maxAlign: 1;
		local Boolean is allF64: true;
		local Boolean is allF32: true;

		times rawParts:length() { (Int is i)
			local String is f: rawParts:get(index: i, default: ''):trim():toLower();
			if { f != '' } then {
				local Int is sz: CAbiStructClassifier:fieldSize(f: f);
				cur: CAbiStructClassifier:alignUp(off: cur, align: sz);
				fields:add(item: f);
				offs:add(item: cur);
				cur: cur + sz;
				if { sz > maxAlign } then { maxAlign: sz; }
				if { f != 'f64' } then { allF64: false; }
				if { f != 'f32' } then { allF32: false; }
			}
		}
		local Int is totalSize: CAbiStructClassifier:alignUp(off: cur, align: maxAlign);
		if { fields:length() == 0 || totalSize <= 0 } then { return 'void'; }

		# Win64 x64: power-of-2 <= 8 bytes in integer register; all others sret / copyptr.
		if { targetOs == 'windows' } then {
			if { totalSize == 1 } then { return 'reg:i8'; }
			if { totalSize == 2 } then { return 'reg:i16'; }
			if { totalSize == 4 } then { return 'reg:i32'; }
			if { totalSize == 8 } then { return 'reg:i64'; }
			return CAbiStructClassifier:classifyLarge(size: totalSize, isReturn: isReturn, targetOs: targetOs, targetArch: targetArch);
		}

		# AAPCS64 / Darwin ARM64: HFAs (1..4 f32/f64) in FP regs; <=16B in int regs; >16B sret / copyptr.
		if { targetArch == 'arm64' } then {
			local Int is n: fields:length();
			if { allF64 && n <= 4 } then {
				if { n == 1 } then { return 'reg:double'; }
				return "reg:[{{n}} x double]";
			}
			if { allF32 && n <= 4 } then {
				if { n == 1 } then { return 'reg:float'; }
				return "reg:[{{n}} x float]";
			}
			if { totalSize <= 8 } then {
				return "reg:{{CAbiStructClassifier:intChunkType(bytes: totalSize)}}";
			}
			if { totalSize <= 16 } then {
				local String is hiTy: CAbiStructClassifier:intChunkType(bytes: totalSize - 8);
				return "reg:{ i64, {{hiTy}} }";
			}
			return CAbiStructClassifier:classifyLarge(size: totalSize, isReturn: isReturn, targetOs: targetOs, targetArch: targetArch);
		}

		# System V AMD64 (Linux / Intel macOS): >16B via sret / byval; <=16B classified per eightbyte.
		if { totalSize > 16 } then {
			return CAbiStructClassifier:classifyLarge(size: totalSize, isReturn: isReturn, targetOs: targetOs, targetArch: targetArch);
		}
		local Boolean is c0Int: false;
		local Boolean is c1Int: false;
		times fields:length() { (Int is i)
			local String is f: fields:get(index: i, default: '');
			local Int is fo: offs:get(index: i, default: 0);
			local Int is fEnd: fo + CAbiStructClassifier:fieldSize(f: f);
			if { !CAbiStructClassifier:fieldIsFloat(f: f) } then {
				if { fo < 8 } then { c0Int: true; }
				if { fEnd > 8 } then { c1Int: true; }
			}
		}
		local String is c0Ty: if({ c0Int }, {
			CAbiStructClassifier:intChunkType(bytes: if({ totalSize < 8 }, { totalSize }, { 8 }))
		}, {
			CAbiStructClassifier:sseChunkType(fields: fields, offs: offs, lo: 0, hi: 8)
		});
		if { totalSize <= 8 } then {
			return "reg:{{c0Ty}}";
		}
		local String is c1Ty: if({ c1Int }, {
			CAbiStructClassifier:intChunkType(bytes: totalSize - 8)
		}, {
			CAbiStructClassifier:sseChunkType(fields: fields, offs: offs, lo: 8, hi: 16)
		});
		return "reg:{ {{c0Ty}}, {{c1Ty}} }";
	}
}
