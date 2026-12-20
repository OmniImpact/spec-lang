#! Package base:sysabi:windows
#! Windows implementation of [TimeAbi] backed by Win32 QPC, `GetSystemTimeAsFileTime`, `Sleep`, and UCRT `_localtime64_s`/`_gmtime64_s`.

Class of TimeAbi is WindowsTimeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sysabi', 'interfaces', TimeAbi],
		['base', 'sysabi', 'windows', Win32Time],
		['base', 'sysabi', 'c', TimeMath]
	];

	replace Function of Int is monotonicNs(){
		local Int is buf: Mem:alloc(bytes: 16);
		local Int32 is fOk: Win32Time:QueryPerformanceFrequency(lpFrequency: buf as RawPtr);
		local Int32 is cOk: Win32Time:QueryPerformanceCounter(lpPerformanceCount: (buf + 8) as RawPtr);
		local Int is freq: Mem:loadI64(ptr: buf, byteOffset: 0);
		local Int is count: Mem:loadI64(ptr: buf, byteOffset: 8);
		Mem:free(ptr: buf);
		if { (fOk as Int) != 0 && (cOk as Int) != 0 && freq > 0 } then {
			local Int is whole: count / freq;
			local Int is rem: count % freq;
			return whole * 1000000000 + (rem * 1000000000) / freq;
		}
		return 0;
	}

	replace Function of Int is epochNs(){
		local Int is buf: Mem:alloc(bytes: 8);
		Win32Time:GetSystemTimeAsFileTime(lpSystemTimeAsFileTime: buf as RawPtr);
		local Int is ticks: Mem:loadI64(ptr: buf, byteOffset: 0);
		Mem:free(ptr: buf);
		local Int is winEpochTicks: 116444736000000000;
		if { ticks < winEpochTicks } then { return 0; }
		return (ticks - winEpochTicks) * 100;
	}

	replace Function is sleepNs(Int is ns){
		if { ns <= 0 } then { return; }
		local Int is start: monotonicNs();
		local Int is ms: ns / 1000000;
		if { start <= 0 } then {
			local Int is clampedMs: if({ ms > 4294967295 }, { 4294967295 }, { if({ ms > 0 }, { ms }, { 1 }) });
			Win32Time:Sleep(dwMilliseconds: (clampedMs & 4294967295) as UInt32);
			return;
		}
		local Int is target: start + ns;
		if { ms > 1 } then {
			local Int is coarse: ms - 1;
			if { coarse > 4294967295 } then { coarse: 4294967295; }
			Win32Time:Sleep(dwMilliseconds: (coarse & 4294967295) as UInt32);
		}
		while { monotonicNs() < target } {
			Win32Time:Sleep(dwMilliseconds: 0 as UInt32);
		}
	}

	replace Function of Int is localOffsetSec(Int is epochSec){
		local Int is tBuf: Mem:alloc(bytes: 8);
		local Int is localTm: Mem:alloc(bytes: 64);
		local Int is utcTm: Mem:alloc(bytes: 64);
		Mem:storeI64(ptr: tBuf, byteOffset: 0, val: epochSec);
		local Int32 is lRc: Win32Time:_localtime64_s(tmDest: localTm as RawPtr, sourceTime: tBuf as RawPtr);
		local Int32 is uRc: Win32Time:_gmtime64_s(tmDest: utcTm as RawPtr, sourceTime: tBuf as RawPtr);
		local Int is off: 0;
		if { (lRc as Int) == 0 && (uRc as Int) == 0 } then {
			off: TimeMath:offsetFromTm(localTm: localTm as RawPtr, utcTm: utcTm as RawPtr);
		}
		Mem:free(ptr: utcTm);
		Mem:free(ptr: localTm);
		Mem:free(ptr: tBuf);
		return off;
	}
}
