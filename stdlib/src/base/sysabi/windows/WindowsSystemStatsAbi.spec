#! Package base:sysabi:windows
#! Pure-Spec Windows [SystemStatsAbi] backed by Win32 `kernel32.dll`, `ntdll.dll`,
#! `advapi32.dll`, and `iphlpapi.dll`.

Class of SystemStatsAbi is WindowsSystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', SystemStatsAbi]
	];

	# Verified Windows x64 UCRT64 struct sizes and field offsets.
	local Int is SIZE_MEMORYSTATUSEX: 64;
	local Int is OFF_MEM_TOTAL_PHYS: 8;
	local Int is OFF_MEM_AVAIL_PHYS: 16;
	local Int is OFF_MEM_TOTAL_PAGEFILE: 24;
	local Int is OFF_MEM_AVAIL_PAGEFILE: 32;

	local Int is SYS_PROC_PERF_INFO: 8;
	local Int is SIZE_PROC_PERF_INFO: 48;
	local Int is OFF_PPI_IDLE_TIME: 0;
	local Int is OFF_PPI_KERNEL_TIME: 8;
	local Int is OFF_PPI_USER_TIME: 16;

	local Int is SIZE_RTL_OSVERSIONINFOW: 276;
	local Int is OFF_OSV_MAJOR: 4;
	local Int is OFF_OSV_MINOR: 8;
	local Int is OFF_OSV_BUILD: 12;

	local Int is SIZE_SYSTEM_INFO: 48;
	local Int is OFF_SI_PROC_ARCH: 0;
	local Int is OFF_SI_NUM_PROCS: 32;

	local Int is HKEY_LOCAL_MACHINE: -2147483646;
	local Int is RRF_RT_REG_SZ: 2;
	local Int is RRF_RT_REG_QWORD_OR_BIN: 72;
	local Int is RRF_RT_REG_DWORD_OR_BIN: 24;

	local Int is SIZE_PERF_INFO: 104;
	local Int is OFF_PI_SYSTEM_CACHE: 48;
	local Int is OFF_PI_PAGE_SIZE: 80;

	local Int is OFF_IFTABLE_NUM_ENTRIES: 0;
	local Int is OFF_IFTABLE_TABLE: 8;
	local Int is SIZE_MIB_IF_ROW2: 1352;
	local Int is OFF_IFROW_ALIAS: 28;
	local Int is OFF_IFROW_PHYS_ADDR_LEN: 1068;
	local Int is OFF_IFROW_PHYS_ADDR: 1072;
	local Int is OFF_IFROW_TYPE: 1128;
	local Int is OFF_IFROW_FLAGS: 1152;
	local Int is OFF_IFROW_OPER_STATUS: 1156;
	local Int is OFF_IFROW_TX_SPEED: 1192;
	local Int is OFF_IFROW_RX_SPEED: 1200;
	local Int is OFF_IFROW_IN_OCTETS: 1208;
	local Int is OFF_IFROW_IN_UCAST_PKTS: 1216;
	local Int is OFF_IFROW_IN_NUCAST_PKTS: 1224;
	local Int is OFF_IFROW_IN_DISCARDS: 1232;
	local Int is OFF_IFROW_IN_ERRORS: 1240;
	local Int is OFF_IFROW_OUT_OCTETS: 1280;
	local Int is OFF_IFROW_OUT_UCAST_PKTS: 1288;
	local Int is OFF_IFROW_OUT_NUCAST_PKTS: 1296;
	local Int is OFF_IFROW_OUT_DISCARDS: 1304;
	local Int is OFF_IFROW_OUT_ERRORS: 1312;
	local Int is IF_TYPE_SOFTWARE_LOOPBACK: 24;
	local Int is IF_TYPE_TUNNEL: 131;
	local Int is IF_OPER_STATUS_UP: 1;
	local Int is IF_FLAG_FILTER: 2;

	local Int is PDH_FMT_LONG: 256;
	local Int is PDH_FMT_DOUBLE: 512;
	local Int is PDH_FMT_LARGE: 1024;
	local Int is SIZE_PDH_FMT_ITEM: 24;
	local Int is OFF_PDH_ITEM_STATUS: 8;
	local Int is OFF_PDH_ITEM_LONG: 16;

	local Int is KMTQAITYPE_ADAPTERPERFDATA: 62;
	local Int is KMTQAITYPE_NODEPERFDATA: 63;
	local Int is SIZE_D3DKMT_ENUMADAPTERS2: 16;
	local Int is SIZE_D3DKMT_ADAPTERINFO: 20;
	local Int is SIZE_D3DKMT_QUERYADAPTERINFO: 24;
	local Int is SIZE_D3DKMT_ADAPTER_PERFDATA: 64;
	local Int is SIZE_D3DKMT_NODE_PERFDATA: 56;
	local Int is OFF_APD_MEM_FREQ: 8;
	local Int is OFF_APD_TEMP: 56;
	local Int is OFF_NPD_FREQ: 8;

	held Int is fnTable: WindowsSystemStatsAbi():buildFnTable();

	Function of Int is buildFnTable(){
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		local Int is nt: DynLib:open(path: 'ntdll.dll');
		local Int is adv: DynLib:open(path: 'advapi32.dll');
		local Int is ip: DynLib:open(path: 'iphlpapi.dll');
		local Int is pdh: DynLib:open(path: 'pdh.dll');
		local Int is gdi: DynLib:open(path: 'gdi32.dll');
		local Int is t: Mem:alloc(bytes: 224);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: if({ k32 != 0 }, { DynLib:sym(handle: k32, name: 'GlobalMemoryStatusEx') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 8, val: if({ k32 != 0 }, { DynLib:sym(handle: k32, name: 'GetTickCount64') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 16, val: if({ k32 != 0 }, { DynLib:sym(handle: k32, name: 'GetSystemInfo') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 24, val: if({ k32 != 0 }, { DynLib:sym(handle: k32, name: 'GetComputerNameW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 32, val: if({ nt != 0 }, { DynLib:sym(handle: nt, name: 'NtQuerySystemInformation') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 40, val: if({ nt != 0 }, { DynLib:sym(handle: nt, name: 'RtlGetVersion') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 48, val: if({ adv != 0 }, { DynLib:sym(handle: adv, name: 'RegGetValueW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 56, val: if({ ip != 0 }, { DynLib:sym(handle: ip, name: 'GetIfTable2') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 64, val: if({ ip != 0 }, { DynLib:sym(handle: ip, name: 'FreeMibTable') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 72, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhOpenQueryW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 80, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhAddEnglishCounterW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 88, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhCollectQueryData') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 96, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhGetFormattedCounterArrayW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 104, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhCloseQuery') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 112, val: if({ k32 != 0 }, { DynLib:sym(handle: k32, name: 'K32GetPerformanceInfo') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 120, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 128, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 136, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 144, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 152, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 160, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhGetFormattedCounterValue') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 168, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 176, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 184, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 192, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 200, val: if({ gdi != 0 }, { DynLib:sym(handle: gdi, name: 'D3DKMTEnumAdapters2') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 208, val: if({ gdi != 0 }, { DynLib:sym(handle: gdi, name: 'D3DKMTQueryAdapterInfo') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 216, val: if({ gdi != 0 }, { DynLib:sym(handle: gdi, name: 'D3DKMTCloseAdapter') }, { 0 }));
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsSystemStatsAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	local Function of Int is writeLine(String is line, Int is outBuf, Int is outCap){
		local Int is len: line:byteLength();
		local Int is need: len + 1;
		if { outCap < need || outBuf == 0 } then { return -need; }
		times len { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: line:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: len, val: 0);
		return len;
	}

	local Function of Int is allocWide(String is s){
		local Int is n: s:byteLength();
		local Int is buf: Mem:alloc(bytes: (n + 1) * 2);
		if { buf == 0 } then { return 0; }
		times n { (Int is i)
			local Int is ch: s:byteAt(index: i, default: 0);
			Mem:storeByte(ptr: buf, byteOffset: i * 2, val: ch);
			Mem:storeByte(ptr: buf, byteOffset: i * 2 + 1, val: 0);
		}
		Mem:storeByte(ptr: buf, byteOffset: n * 2, val: 0);
		Mem:storeByte(ptr: buf, byteOffset: n * 2 + 1, val: 0);
		return buf;
	}

	local Function of String is readUtf16(Int is wPtr, Int is maxChars, Boolean is sanitize){
		local Array of String is chars: Array();
		local Int is i: 0;
		while { i < maxChars } {
			local Int is lo: Mem:loadByte(ptr: wPtr, byteOffset: i * 2);
			local Int is hi: Mem:loadByte(ptr: wPtr, byteOffset: i * 2 + 1);
			local Int is ch: lo | (hi << 8);
			if { ch == 0 } then { breakLoop(); }
			if { sanitize && (ch == 9 || ch == 10 || ch == 13) } then { ch: 32; }
			chars:add(item: String:fromCodePoint(code: ch));
			i++;
		}
		return chars:join(separator: '');
	}

	local Function of String is readRegString(String is subKey, String is valueName){
		local Int is fnReg: fnAt(slot: 6);
		if { fnReg == 0 } then { return ''; }
		local Int is wSub: allocWide(s: subKey);
		local Int is wVal: allocWide(s: valueName);
		local Int is bufBytes: 512;
		local Int is buf: Mem:alloc(bytes: bufBytes);
		local CStructBuf is szBox: (bytes: 8);
		local String is out: '';
		if { wSub != 0 && wVal != 0 && buf != 0 && szBox:addr() != 0 } then {
			szBox:setI32(offset: 0, val: bufBytes);
			local Int is rc: DynLib:callI32(
				fnReg,
				HKEY_LOCAL_MACHINE as RawPtr,
				wSub as RawPtr,
				wVal as RawPtr,
				RRF_RT_REG_SZ,
				0 as RawPtr,
				buf as RawPtr,
				szBox:addr() as RawPtr
			);
			if { rc == 0 } then {
				out: readUtf16(wPtr: buf, maxChars: 255, sanitize: true):trim();
			}
		}
		szBox:free();
		if { buf != 0 } then { Mem:free(ptr: buf); }
		if { wVal != 0 } then { Mem:free(ptr: wVal); }
		if { wSub != 0 } then { Mem:free(ptr: wSub); }
		return out;
	}

	local Function of Int is logicalCpuCount(){
		local Int is fnSys: fnAt(slot: 2);
		if { fnSys == 0 } then { return 1; }
		local CStructBuf is si: (bytes: SIZE_SYSTEM_INFO);
		local Int is n: 1;
		if { si:addr() != 0 } then {
			DynLib:callVoid(fnSys, si:addr() as RawPtr);
			local Int is procs: si:getU32(offset: OFF_SI_NUM_PROCS);
			if { procs > 0 } then { n: procs; }
		}
		si:free();
		return n;
	}

	local Function of String is detectArch(){
		local Int is fnSys: fnAt(slot: 2);
		if { fnSys == 0 } then { return ''; }
		local CStructBuf is si: (bytes: SIZE_SYSTEM_INFO);
		local String is arch: '';
		if { si:addr() != 0 } then {
			DynLib:callVoid(fnSys, si:addr() as RawPtr);
			local Int is lo: Mem:loadByte(ptr: si:addr(), byteOffset: OFF_SI_PROC_ARCH);
			local Int is hi: Mem:loadByte(ptr: si:addr(), byteOffset: OFF_SI_PROC_ARCH + 1);
			local Int is code: lo | (hi << 8);
			if { code == 9 } then { arch: 'x86_64'; }
			if { code == 12 } then { arch: 'aarch64'; }
			if { code == 0 } then { arch: 'x86'; }
		}
		si:free();
		return arch;
	}

	local Function of String is readHostname(){
		local Int is fnHost: fnAt(slot: 3);
		if { fnHost == 0 } then { return ''; }
		local Int is bufChars: 256;
		local Int is buf: Mem:alloc(bytes: bufChars * 2);
		local CStructBuf is szBox: (bytes: 8);
		local String is out: '';
		if { buf != 0 && szBox:addr() != 0 } then {
			szBox:setI32(offset: 0, val: bufChars);
			local Int is ok: DynLib:callI32(fnHost, buf as RawPtr, szBox:addr() as RawPtr);
			if { ok != 0 } then {
				out: readUtf16(wPtr: buf, maxChars: 255, sanitize: true):trim();
			}
		}
		szBox:free();
		if { buf != 0 } then { Mem:free(ptr: buf); }
		return out;
	}

	local Function is setSlot(Int is slot, Int is val){
		local Int is t: WindowsSystemStatsAbi:fnTable;
		if { t != 0 } then { Mem:storeI64(ptr: t, byteOffset: slot * 8, val: val); }
	}

	local Function of Int is readRegInt(String is subKey, String is valueName, Int is flags, Int is wantBytes){
		local Int is fnReg: fnAt(slot: 6);
		if { fnReg == 0 } then { return 0; }
		local Int is wSub: allocWide(s: subKey);
		local Int is wVal: allocWide(s: valueName);
		local CStructBuf is valBox: (bytes: 16);
		local CStructBuf is szBox: (bytes: 8);
		local Int is out: 0;
		if { wSub != 0 && wVal != 0 && valBox:addr() != 0 && szBox:addr() != 0 } then {
			szBox:setI32(offset: 0, val: wantBytes);
			local Int is rc: DynLib:callI32(
				fnReg,
				HKEY_LOCAL_MACHINE as RawPtr,
				wSub as RawPtr,
				wVal as RawPtr,
				flags,
				0 as RawPtr,
				valBox:addr() as RawPtr,
				szBox:addr() as RawPtr
			);
			if { rc == 0 } then {
				out: if({ wantBytes >= 8 }, { valBox:getI64(offset: 0) }, { valBox:getU32(offset: 0) });
			}
		}
		szBox:free();
		valBox:free();
		if { wVal != 0 } then { Mem:free(ptr: wVal); }
		if { wSub != 0 } then { Mem:free(ptr: wSub); }
		return out;
	}

	local Function of Int is readGpuVramTotalBytes(){
		local String is key: "SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000";
		local Int is qw: readRegInt(subKey: key, valueName: 'HardwareInformation.qwMemorySize', flags: RRF_RT_REG_QWORD_OR_BIN, wantBytes: 8);
		if { qw > 0 } then { return qw; }
		local Int is dw: readRegInt(subKey: key, valueName: 'HardwareInformation.MemorySize', flags: RRF_RT_REG_DWORD_OR_BIN, wantBytes: 4);
		if { dw > 0 } then { return dw; }
		return 0;
	}

	local Function of Int is addPdhCounter(Int is qHandle, String is path){
		local Int is fnAdd: fnAt(slot: 10);
		if { fnAdd == 0 || qHandle == 0 } then { return 0; }
		local Int is wPath: allocWide(s: path);
		if { wPath == 0 } then { return 0; }
		local CStructBuf is cBox: (bytes: 8);
		local Int is cHandle: 0;
		if { cBox:addr() != 0 } then {
			if { DynLib:callI32(fnAdd, qHandle as RawPtr, wPath as RawPtr, 0, cBox:addr() as RawPtr) == 0 } then {
				cHandle: cBox:getI64(offset: 0);
			}
		}
		cBox:free();
		Mem:free(ptr: wPath);
		return cHandle;
	}

	local Function of Boolean is ensureGpuQuery(){
		if { fnAt(slot: 15) != 0 } then { return true; }
		local Int is fnOpen: fnAt(slot: 9);
		local Int is fnCollect: fnAt(slot: 11);
		if { fnOpen == 0 || fnCollect == 0 } then { return false; }
		local CStructBuf is qBox: (bytes: 8);
		local Int is qHandle: 0;
		if { qBox:addr() != 0 } then {
			if { DynLib:callI32(fnOpen, 0 as RawPtr, 0, qBox:addr() as RawPtr) == 0 } then {
				qHandle: qBox:getI64(offset: 0);
			}
		}
		qBox:free();
		if { qHandle == 0 } then { return false; }
		local Int is cUtil: addPdhCounter(qHandle: qHandle, path: "\\GPU Engine(*)\\Utilization Percentage");
		local Int is cDed: addPdhCounter(qHandle: qHandle, path: "\\GPU Adapter Memory(*)\\Dedicated Usage");
		if { cUtil == 0 && cDed == 0 } then { return false; }
		setSlot(slot: 15, val: qHandle);
		setSlot(slot: 16, val: cUtil);
		setSlot(slot: 17, val: cDed);
		setSlot(slot: 18, val: readGpuVramTotalBytes());
		setSlot(slot: 19, val: 0);
		return true;
	}

	local Function of Int is readSystemCacheKb(){
		local Int is fnPerf: fnAt(slot: 14);
		if { fnPerf == 0 } then { return 0; }
		local CStructBuf is pi: (bytes: SIZE_PERF_INFO);
		local Int is kb: 0;
		if { pi:addr() != 0 } then {
			pi:setI32(offset: 0, val: SIZE_PERF_INFO);
			if { DynLib:callI32(fnPerf, pi:addr() as RawPtr, SIZE_PERF_INFO) != 0 } then {
				local Int is cachePages: pi:getI64(offset: OFF_PI_SYSTEM_CACHE);
				local Int is pageSize: pi:getI64(offset: OFF_PI_PAGE_SIZE);
				if { cachePages > 0 && pageSize > 0 } then {
					kb: (cachePages * pageSize) / 1024;
				}
			}
		}
		pi:free();
		return kb;
	}

	replace Function of Int is supportedCapabilities(){
		local Int is caps: 0;
		if { fnAt(slot: 0) != 0 } then { caps: caps | 1; }
		if { ensureGpuQuery() } then {
			if { fnAt(slot: 16) != 0 } then { caps: caps | 2; }
			if { fnAt(slot: 17) != 0 } then { caps: caps | 4; }
		}
		if { readCpuTempMillic() > 0 } then { caps: caps | 8; }
		if { fnAt(slot: 4) != 0 } then { caps: caps | 16; }
		if { fnAt(slot: 7) != 0 && fnAt(slot: 8) != 0 } then { caps: caps | 32; }
		if { ensureCpuFreqQuery() } then { caps: caps | 64; }
		return caps;
	}

	replace Function of Int is readMemoryStats(Int is outBuf, Int is outCap){
		local Int is fnMem: fnAt(slot: 0);
		if { fnMem == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local CStructBuf is ms: (bytes: SIZE_MEMORYSTATUSEX);
		local String is out: '';
		if { ms:addr() != 0 } then {
			ms:setI32(offset: 0, val: SIZE_MEMORYSTATUSEX);
			local Int is ok: DynLib:callI32(fnMem, ms:addr() as RawPtr);
			if { ok != 0 } then {
				local Int is totalPhys: ms:getI64(offset: OFF_MEM_TOTAL_PHYS);
				local Int is availPhys: ms:getI64(offset: OFF_MEM_AVAIL_PHYS);
				local Int is totalCommit: ms:getI64(offset: OFF_MEM_TOTAL_PAGEFILE);
				local Int is availCommit: ms:getI64(offset: OFF_MEM_AVAIL_PAGEFILE);
				local Int is totalKb: totalPhys / 1024;
				local Int is availKb: availPhys / 1024;
				local Int is cachedKb: readSystemCacheKb();
				if { cachedKb > availKb } then { cachedKb: availKb; }
				local Int is freeKb: availKb - cachedKb;
				local Int is swapTotalBytes: totalCommit - totalPhys;
				if { swapTotalBytes < 0 } then { swapTotalBytes: 0; }
				local Int is swapFreeBytes: availCommit - availPhys;
				if { swapFreeBytes < 0 } then { swapFreeBytes: 0; }
				if { swapFreeBytes > swapTotalBytes } then { swapFreeBytes: swapTotalBytes; }
				local Int is swapTotalKb: swapTotalBytes / 1024;
				local Int is swapFreeKb: swapFreeBytes / 1024;
				out: "{{totalKb}}\t{{freeKb}}\t{{availKb}}\t0\t{{cachedKb}}\t{{swapTotalKb}}\t{{swapFreeKb}}";
			}
		}
		ms:free();
		return writeLine(line: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of Int is sumPdhDoublePct(Int is buf, Int is count){
		local Float is sum: 0.0;
		times count { (Int is i)
			local Int is item: buf + i * SIZE_PDH_FMT_ITEM;
			if { Mem:loadU32(ptr: item, byteOffset: OFF_PDH_ITEM_STATUS) == 0 } then {
				local Float is v: Mem:loadF64(ptr: item, byteOffset: OFF_PDH_ITEM_LONG);
				if { v > 0.0 } then { sum: sum + v; }
			}
		}
		local Int is pct: (sum + 0.5) as Int;
		if { pct < 0 } then { return 0; }
		if { pct > 100 } then { return 100; }
		return pct;
	}

	local Function of Int is maxPdhLargeVal(Int is buf, Int is count){
		local Int is best: 0;
		times count { (Int is i)
			local Int is item: buf + i * SIZE_PDH_FMT_ITEM;
			if { Mem:loadU32(ptr: item, byteOffset: OFF_PDH_ITEM_STATUS) == 0 } then {
				local Int is v: Mem:loadI64(ptr: item, byteOffset: OFF_PDH_ITEM_LONG);
				if { v > best } then { best: v; }
			}
		}
		return best;
	}

	local Function of Int is readPdhArray(Int is counterPtr, Int is fmt, Boolean is isDoubleSum){
		local Int is fnGet: fnAt(slot: 12);
		if { fnGet == 0 || counterPtr == 0 } then { return 0; }
		local CStructBuf is szBox: (bytes: 8);
		local CStructBuf is cntBox: (bytes: 8);
		local Int is res: 0;
		if { szBox:addr() != 0 && cntBox:addr() != 0 } then {
			DynLib:callI32(fnGet, counterPtr as RawPtr, fmt, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, 0 as RawPtr);
			local Int is sz: szBox:getU32(offset: 0);
			if { sz >= SIZE_PDH_FMT_ITEM && sz <= 262144 } then {
				local Int is buf: Mem:alloc(bytes: sz);
				if { buf != 0 } then {
					if { DynLib:callI32(fnGet, counterPtr as RawPtr, fmt, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, buf as RawPtr) == 0 } then {
						local Int is cnt: cntBox:getU32(offset: 0);
						res: if({ isDoubleSum }, { sumPdhDoublePct(buf: buf, count: cnt) }, { maxPdhLargeVal(buf: buf, count: cnt) });
					}
					Mem:free(ptr: buf);
				}
			}
		}
		cntBox:free();
		szBox:free();
		return res;
	}

	local Function is queryD3dkmtAdapterPerf(
		Int is fnQuery,
		Int is hAdapter,
		CStructBuf is qai,
		CStructBuf is apd,
		CStructBuf is npd,
		Array of Int is outPair
	){
		if { qai:addr() == 0 || apd:addr() == 0 } then { return; }
		local Int is bestTempMc: outPair:get(index: 0, default: -1);
		local Int is bestClockMhz: outPair:get(index: 1, default: -1);
		if { bestTempMc >= 0 && bestClockMhz >= 0 } then { return; }
		Mem:set(dst: apd:addr(), byteVal: 0, bytes: SIZE_D3DKMT_ADAPTER_PERFDATA);
		qai:setI32(offset: 0, val: hAdapter);
		qai:setI32(offset: 4, val: KMTQAITYPE_ADAPTERPERFDATA);
		qai:setI64(offset: 8, val: apd:addr());
		qai:setI32(offset: 16, val: SIZE_D3DKMT_ADAPTER_PERFDATA);
		if { DynLib:callI32(fnQuery, qai:addr() as RawPtr) == 0 } then {
			local Int is rawT: apd:getU32(offset: OFF_APD_TEMP);
			if { bestTempMc < 0 && rawT > 0 && rawT < 1500 } then { bestTempMc: rawT * 100; }
			local Int is memHz: apd:getI64(offset: OFF_APD_MEM_FREQ);
			if { bestClockMhz < 0 && memHz >= 1000000 } then { bestClockMhz: memHz / 1000000; }
		}
		if { npd:addr() != 0 } then {
			Mem:set(dst: npd:addr(), byteVal: 0, bytes: SIZE_D3DKMT_NODE_PERFDATA);
			qai:setI32(offset: 0, val: hAdapter);
			qai:setI32(offset: 4, val: KMTQAITYPE_NODEPERFDATA);
			qai:setI64(offset: 8, val: npd:addr());
			qai:setI32(offset: 16, val: SIZE_D3DKMT_NODE_PERFDATA);
			if { DynLib:callI32(fnQuery, qai:addr() as RawPtr) == 0 } then {
				local Int is nodeHz: npd:getI64(offset: OFF_NPD_FREQ);
				if { nodeHz >= 1000000 } then { bestClockMhz: nodeHz / 1000000; }
			}
		}
		outPair:set(index: 0, item: bestTempMc);
		outPair:set(index: 1, item: bestClockMhz);
	}

	local Function is queryD3dkmtGpuPerf(Array of Int is outPair){
		local Int is fnEnum: fnAt(slot: 25);
		local Int is fnQuery: fnAt(slot: 26);
		local Int is fnClose: fnAt(slot: 27);
		if { fnEnum == 0 || fnQuery == 0 } then { return; }
		local CStructBuf is ea: (bytes: SIZE_D3DKMT_ENUMADAPTERS2);
		if { ea:addr() == 0 } then { return; }
		if { DynLib:callI32(fnEnum, ea:addr() as RawPtr) != 0 } then { ea:free(); return; }
		local Int is n: ea:getU32(offset: 0);
		if { n <= 0 || n > 256 } then { ea:free(); return; }
		local Int is arrPtr: Mem:alloc(bytes: n * SIZE_D3DKMT_ADAPTERINFO);
		if { arrPtr == 0 } then { ea:free(); return; }
		Mem:set(dst: arrPtr, byteVal: 0, bytes: n * SIZE_D3DKMT_ADAPTERINFO);
		ea:setI64(offset: 8, val: arrPtr);
		if { DynLib:callI32(fnEnum, ea:addr() as RawPtr) == 0 } then {
			local Int is actual: ea:getU32(offset: 0);
			if { actual > n } then { actual: n; }
			local CStructBuf is qai: (bytes: SIZE_D3DKMT_QUERYADAPTERINFO);
			local CStructBuf is apd: (bytes: SIZE_D3DKMT_ADAPTER_PERFDATA);
			local CStructBuf is npd: (bytes: SIZE_D3DKMT_NODE_PERFDATA);
			local CStructBuf is closeBuf: (bytes: 4);
			local Int is i: 0;
			while { i < actual } {
				local Int is hAdapter: Mem:loadU32(ptr: arrPtr, byteOffset: i * SIZE_D3DKMT_ADAPTERINFO);
				if { hAdapter != 0 } then {
					queryD3dkmtAdapterPerf(fnQuery: fnQuery, hAdapter: hAdapter, qai: qai, apd: apd, npd: npd, outPair: outPair);
					if { fnClose != 0 && closeBuf:addr() != 0 } then {
						closeBuf:setI32(offset: 0, val: hAdapter);
						DynLib:callI32(fnClose, closeBuf:addr() as RawPtr);
					}
				}
				i++;
			}
			closeBuf:free();
			npd:free();
			apd:free();
			qai:free();
		}
		Mem:free(ptr: arrPtr);
		ea:free();
	}

	replace Function of Int is readGpuStats(Int is outBuf, Int is outCap){
		if { !ensureGpuQuery() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is fnCollect: fnAt(slot: 11);
		local Int is qHandle: fnAt(slot: 15);
		if { fnCollect == 0 || qHandle == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		if { DynLib:callI32(fnCollect, qHandle as RawPtr) != 0 } then {
			return writeLine(line: '', outBuf: outBuf, outCap: outCap);
		}
		local Int is busy: 0;
		if { fnAt(slot: 19) == 0 } then {
			setSlot(slot: 19, val: 1);
		} else {
			busy: readPdhArray(counterPtr: fnAt(slot: 16), fmt: PDH_FMT_DOUBLE, isDoubleSum: true);
		}
		local Int is vramUsed: readPdhArray(counterPtr: fnAt(slot: 17), fmt: PDH_FMT_LARGE, isDoubleSum: false);
		local Int is vramTotal: fnAt(slot: 18);
		if { vramTotal > 0 && vramUsed > vramTotal } then { vramUsed: vramTotal; }
		local Array of Int is perfPair: Array([-1, -1]);
		queryD3dkmtGpuPerf(outPair: perfPair);
		local Int is tempMc: perfPair:get(index: 0, default: -1);
		local Int is clockMhz: perfPair:get(index: 1, default: -1);
		return writeLine(line: "{{busy}}\t{{vramUsed}}\t{{vramTotal}}\t{{tempMc}}\t{{clockMhz}}", outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readHardwareInfo(Int is outBuf, Int is outCap){
		local String is cpu: readRegString(subKey: "HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0", valueName: 'ProcessorNameString');
		local String is gpu: readRegString(subKey: "SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0000", valueName: 'DriverDesc');
		local String is osName: readRegString(subKey: "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", valueName: 'ProductName');
		local String is kernel: '';
		local Int is fnVer: fnAt(slot: 5);
		if { fnVer != 0 } then {
			local CStructBuf is ver: (bytes: 288);
			if { ver:addr() != 0 } then {
				ver:setI32(offset: 0, val: SIZE_RTL_OSVERSIONINFOW);
				local Int is status: DynLib:callI32(fnVer, ver:addr() as RawPtr);
				if { status == 0 } then {
					local Int is maj: ver:getU32(offset: OFF_OSV_MAJOR);
					local Int is min: ver:getU32(offset: OFF_OSV_MINOR);
					local Int is bld: ver:getU32(offset: OFF_OSV_BUILD);
					kernel: "{{maj}}.{{min}}.{{bld}}";
					if { maj == 10 && bld >= 22000 && osName:startsWith(prefix: 'Windows 10') } then {
						osName: "Windows 11{{osName:substring(start: 10, end: osName:length())}}";
					}
					if { osName:length() == 0 } then {
						osName: if({ maj == 10 && bld >= 22000 }, { 'Windows 11' }, { "Windows {{maj}}.{{min}}" });
					}
				}
			}
			ver:free();
		}
		if { osName:length() == 0 } then { osName: 'Windows'; }
		local String is host: readHostname();
		local String is arch: detectArch();
		return writeLine(line: "{{cpu}}\t{{gpu}}\t{{osName}}\t{{host}}\t{{kernel}}\t{{arch}}", outBuf: outBuf, outCap: outCap);
	}

	local Function of Int is maxValidPdhTempMillic(Int is buf, Int is count, Int is mult){
		local Int is best: -1;
		times count { (Int is i)
			local Int is item: buf + i * SIZE_PDH_FMT_ITEM;
			local Int is cStatus: Mem:loadU32(ptr: item, byteOffset: OFF_PDH_ITEM_STATUS);
			if { cStatus == 0 } then {
				local Int is rawVal: Mem:loadI32(ptr: item, byteOffset: OFF_PDH_ITEM_LONG);
				local Int is mc: rawVal * mult - 273150;
				if { mc > 0 && mc < 150000 && mc > best } then { best: mc; }
			}
		}
		return best;
	}

	local Function of Int is readMaxPdhTempMillic(Int is counterPtr, Int is mult){
		local Int is fnGet: fnAt(slot: 12);
		if { fnGet == 0 || counterPtr == 0 } then { return -1; }
		local CStructBuf is szBox: (bytes: 8);
		local CStructBuf is cntBox: (bytes: 8);
		local Int is best: -1;
		if { szBox:addr() != 0 && cntBox:addr() != 0 } then {
			DynLib:callI32(fnGet, counterPtr as RawPtr, PDH_FMT_LONG, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, 0 as RawPtr);
			local Int is sz: szBox:getU32(offset: 0);
			if { sz >= SIZE_PDH_FMT_ITEM && sz <= 65536 } then {
				local Int is buf: Mem:alloc(bytes: sz);
				if { buf != 0 } then {
					local Int is st: DynLib:callI32(fnGet, counterPtr as RawPtr, PDH_FMT_LONG, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, buf as RawPtr);
					if { st == 0 } then {
						best: maxValidPdhTempMillic(buf: buf, count: cntBox:getU32(offset: 0), mult: mult);
					}
					Mem:free(ptr: buf);
				}
			}
		}
		cntBox:free();
		szBox:free();
		return best;
	}

	local Function of Int is queryPdhTemp(String is counterPath, Int is mult){
		local Int is fnOpen: fnAt(slot: 9);
		local Int is fnAdd: fnAt(slot: 10);
		local Int is fnCollect: fnAt(slot: 11);
		local Int is fnClose: fnAt(slot: 13);
		if { fnOpen == 0 || fnAdd == 0 || fnCollect == 0 || fnClose == 0 } then { return -1; }
		local CStructBuf is qBox: (bytes: 8);
		local CStructBuf is cBox: (bytes: 8);
		local Int is wPath: allocWide(s: counterPath);
		local Int is mc: -1;
		if { qBox:addr() != 0 && cBox:addr() != 0 && wPath != 0 } then {
			if { DynLib:callI32(fnOpen, 0 as RawPtr, 0, qBox:addr() as RawPtr) == 0 } then {
				local Int is qHandle: qBox:getI64(offset: 0);
				if { qHandle != 0 } then {
					if { DynLib:callI32(fnAdd, qHandle as RawPtr, wPath as RawPtr, 0, cBox:addr() as RawPtr) == 0 } then {
						local Int is cHandle: cBox:getI64(offset: 0);
						if { cHandle != 0 && DynLib:callI32(fnCollect, qHandle as RawPtr) == 0 } then {
							mc: readMaxPdhTempMillic(counterPtr: cHandle, mult: mult);
						}
					}
					DynLib:callI32(fnClose, qHandle as RawPtr);
				}
			}
		}
		if { wPath != 0 } then { Mem:free(ptr: wPath); }
		cBox:free();
		qBox:free();
		return mc;
	}

	local Function of Boolean is ensureCpuFreqQuery(){
		if { fnAt(slot: 21) != 0 } then { return true; }
		local Int is fnOpen: fnAt(slot: 9);
		local Int is fnCollect: fnAt(slot: 11);
		local Int is fnVal: fnAt(slot: 20);
		if { fnOpen == 0 || fnCollect == 0 || fnVal == 0 } then { return false; }
		local CStructBuf is qBox: (bytes: 8);
		local Int is qHandle: 0;
		if { qBox:addr() != 0 } then {
			if { DynLib:callI32(fnOpen, 0 as RawPtr, 0, qBox:addr() as RawPtr) == 0 } then {
				qHandle: qBox:getI64(offset: 0);
			}
		}
		qBox:free();
		if { qHandle == 0 } then { return false; }
		local Int is cBase: addPdhCounter(qHandle: qHandle, path: "\\Processor Information(_Total)\\Processor Frequency");
		local Int is cPerf: addPdhCounter(qHandle: qHandle, path: "\\Processor Information(_Total)\\% Processor Performance");
		if { cBase == 0 } then { return false; }
		setSlot(slot: 21, val: qHandle);
		setSlot(slot: 22, val: cBase);
		setSlot(slot: 23, val: cPerf);
		setSlot(slot: 24, val: 0);
		return true;
	}

	replace Function of Int is readCpuFreqMhz(){
		if { !ensureCpuFreqQuery() } then { return -1; }
		local Int is fnCollect: fnAt(slot: 11);
		local Int is fnVal: fnAt(slot: 20);
		local Int is qHandle: fnAt(slot: 21);
		local Int is cBase: fnAt(slot: 22);
		local Int is cPerf: fnAt(slot: 23);
		if { fnCollect == 0 || fnVal == 0 || qHandle == 0 || cBase == 0 } then { return -1; }
		if { DynLib:callI32(fnCollect, qHandle as RawPtr) != 0 } then { return -1; }
		local CStructBuf is vBox: (bytes: 16);
		local Int is baseMhz: 0;
		local Float is perfPct: 100.0;
		if { vBox:addr() != 0 } then {
			if { DynLib:callI32(fnVal, cBase as RawPtr, PDH_FMT_LONG, 0 as RawPtr, vBox:addr() as RawPtr) == 0 } then {
				if { vBox:getU32(offset: 0) == 0 } then {
					baseMhz: vBox:getU32(offset: 8);
				}
			}
			if { fnAt(slot: 24) == 0 } then {
				setSlot(slot: 24, val: 1);
			} else if { cPerf != 0 } then {
				if { DynLib:callI32(fnVal, cPerf as RawPtr, PDH_FMT_DOUBLE, 0 as RawPtr, vBox:addr() as RawPtr) == 0 } then {
					if { vBox:getU32(offset: 0) == 0 } then {
						local Float is p: Mem:loadF64(ptr: vBox:addr(), byteOffset: 8);
						if { p > 5.0 && p < 400.0 } then { perfPct: p; }
					}
				}
			}
		}
		vBox:free();
		if { baseMhz <= 0 } then { return -1; }
		local Int is liveMhz: ((baseMhz as Float) * (perfPct / 100.0) + 0.5) as Int;
		return if({ liveMhz > 0 }, { liveMhz }, { baseMhz });
	}

	replace Function of Int is readCpuTempMillic(){
		local Int is hi: queryPdhTemp(counterPath: "\\Thermal Zone Information(*)\\High Precision Temperature", mult: 100);
		if { hi > 0 } then { return hi; }
		return queryPdhTemp(counterPath: "\\Thermal Zone Information(*)\\Temperature", mult: 1000);
	}

	replace Function of Int is readCoreCpuStats(Int is outBuf, Int is outCap){
		local Int is fnNtq: fnAt(slot: 4);
		if { fnNtq == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is nProcs: logicalCpuCount();
		if { nProcs <= 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is bufLen: nProcs * SIZE_PROC_PERF_INFO;
		local Int is buf: Mem:alloc(bytes: bufLen);
		local CStructBuf is retLenBox: (bytes: 8);
		local Array of String is rows: Array();
		if { buf != 0 && retLenBox:addr() != 0 } then {
			local Int is status: DynLib:callI32(fnNtq, SYS_PROC_PERF_INFO, buf as RawPtr, bufLen, retLenBox:addr() as RawPtr);
			if { status == 0 } then {
				local Int is actualBytes: retLenBox:getU32(offset: 0);
				local Int is count: actualBytes / SIZE_PROC_PERF_INFO;
				if { count > nProcs } then { count: nProcs; }
				times count { (Int is i)
					local Int is base: buf + i * SIZE_PROC_PERF_INFO;
					local Int is idle: Mem:loadI64(ptr: base, byteOffset: OFF_PPI_IDLE_TIME);
					local Int is kernel: Mem:loadI64(ptr: base, byteOffset: OFF_PPI_KERNEL_TIME);
					local Int is user: Mem:loadI64(ptr: base, byteOffset: OFF_PPI_USER_TIME);
					local Int is total: kernel + user;
					if { idle < 0 } then { idle: 0; }
					if { total < idle } then { total: idle; }
					rows:add(item: "{{total}}\t{{idle}}");
				}
			}
		}
		retLenBox:free();
		if { buf != 0 } then { Mem:free(ptr: buf); }
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readHostStatus(Int is outBuf, Int is outCap){
		local Int is fnTick: fnAt(slot: 1);
		local Int is uptimeSec: 0;
		if { fnTick != 0 } then {
			local Int is ms: DynLib:callI64(fnTick);
			if { ms > 0 } then { uptimeSec: ms / 1000; }
		}
		return writeLine(line: "{{uptimeSec}}\t0.00\t0.00\t0.00", outBuf: outBuf, outCap: outCap);
	}

	local Function of String is formatHexByte(Int is v){
		local String is digits: '0123456789abcdef';
		local Int is hi: (v >> 4) & 15;
		local Int is lo: v & 15;
		return "{{digits:substring(start: hi, end: hi + 1)}}{{digits:substring(start: lo, end: lo + 1)}}";
	}

	local Function of String is formatIfRow(Int is row){
		local Int is ifType: Mem:loadU32(ptr: row, byteOffset: OFF_IFROW_TYPE);
		local Int is flags: Mem:loadByte(ptr: row, byteOffset: OFF_IFROW_FLAGS);
		if { ifType == IF_TYPE_SOFTWARE_LOOPBACK || ifType == IF_TYPE_TUNNEL || (flags & IF_FLAG_FILTER) != 0 } then { return ''; }
		local String is name: readUtf16(wPtr: row + OFF_IFROW_ALIAS, maxChars: 256, sanitize: true):trim();
		if { name:length() == 0 } then { return ''; }
		local Int is rxBytes: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_IN_OCTETS);
		local Int is txBytes: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_OUT_OCTETS);
		local Int is rxPkts: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_IN_UCAST_PKTS) + Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_IN_NUCAST_PKTS);
		local Int is txPkts: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_OUT_UCAST_PKTS) + Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_OUT_NUCAST_PKTS);
		local Int is rxDrops: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_IN_DISCARDS);
		local Int is txDrops: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_OUT_DISCARDS);
		local Int is rxErrs: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_IN_ERRORS);
		local Int is txErrs: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_OUT_ERRORS);
		local Int is operStatus: Mem:loadU32(ptr: row, byteOffset: OFF_IFROW_OPER_STATUS);
		local Int is isUp: if({ operStatus == IF_OPER_STATUS_UP }, { 1 }, { 0 });
		local Int is rxSpeed: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_RX_SPEED);
		local Int is txSpeed: Mem:loadI64(ptr: row, byteOffset: OFF_IFROW_TX_SPEED);
		local Int is rawSpeed: if({ rxSpeed > txSpeed }, { rxSpeed }, { txSpeed });
		local Int is speedMbps: if({ rawSpeed > 0 && rawSpeed < 1000000000000000 }, { rawSpeed / 1000000 }, { 0 });
		if { rxBytes < 0 } then { rxBytes: 0; }
		if { txBytes < 0 } then { txBytes: 0; }
		if { rxPkts < 0 } then { rxPkts: 0; }
		if { txPkts < 0 } then { txPkts: 0; }
		if { rxDrops < 0 } then { rxDrops: 0; }
		if { txDrops < 0 } then { txDrops: 0; }
		if { rxErrs < 0 } then { rxErrs: 0; }
		if { txErrs < 0 } then { txErrs: 0; }
		local Int is macLen: Mem:loadU32(ptr: row, byteOffset: OFF_IFROW_PHYS_ADDR_LEN);
		local String is mac: '';
		if { macLen == 6 } then {
			local Array of String is parts: Array();
			times 6 { (Int is mi)
				parts:add(item: formatHexByte(v: Mem:loadByte(ptr: row, byteOffset: OFF_IFROW_PHYS_ADDR + mi)));
			}
			mac: parts:join(separator: ':');
		}
		return "{{name}}\t{{rxBytes}}\t{{txBytes}}\t{{isUp}}\t{{speedMbps}}\t{{rxPkts}}\t{{txPkts}}\t{{rxErrs}}\t{{txErrs}}\t{{rxDrops}}\t{{txDrops}}\t{{mac}}\t\t";
	}

	replace Function of Int is readNetworkStats(Int is outBuf, Int is outCap){
		local Int is fnGetIf: fnAt(slot: 7);
		local Int is fnFreeIf: fnAt(slot: 8);
		if { fnGetIf == 0 || fnFreeIf == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local CStructBuf is tablePtrBox: (bytes: 8);
		local Array of String is rows: Array();
		if { tablePtrBox:addr() != 0 } then {
			local Int is rc: DynLib:callI32(fnGetIf, tablePtrBox:addr() as RawPtr);
			local Int is tablePtr: tablePtrBox:getI64(offset: 0);
			if { rc == 0 && tablePtr != 0 } then {
				local Int is numEntries: Mem:loadU32(ptr: tablePtr, byteOffset: OFF_IFTABLE_NUM_ENTRIES);
				local Int is rowBase: tablePtr + OFF_IFTABLE_TABLE;
				times numEntries { (Int is i)
					local String is line: formatIfRow(row: rowBase + i * SIZE_MIB_IF_ROW2);
					if { line:length() > 0 } then { rows:add(item: line); }
				}
				DynLib:callVoid(fnFreeIf, tablePtr as RawPtr);
			}
		}
		tablePtrBox:free();
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}
}
