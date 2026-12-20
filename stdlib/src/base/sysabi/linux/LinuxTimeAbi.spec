#! Package base:sysabi:linux
#! Linux implementation of [TimeAbi] backed by POSIX `clock_gettime`, `nanosleep`, and `localtime_r`/`gmtime_r`.

Class of TimeAbi is LinuxTimeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sysabi', 'interfaces', TimeAbi],
		['base', 'sysabi', 'linux', LibCTime],
		['base', 'sysabi', 'c', TimeMath]
	];

	replace Function of Int is monotonicNs(){
		local Int is ts: Mem:alloc(bytes: 16);
		local Int32 is rc: LibCTime:clock_gettime(clkId: 1 as Int32, tp: ts as RawPtr);
		local Int is out: 0;
		if { (rc as Int) == 0 } then {
			out: Mem:loadI64(ptr: ts, byteOffset: 0) * 1000000000 + Mem:loadI64(ptr: ts, byteOffset: 8);
		}
		Mem:free(ptr: ts);
		return out;
	}

	replace Function of Int is epochNs(){
		local Int is ts: Mem:alloc(bytes: 16);
		local Int32 is rc: LibCTime:clock_gettime(clkId: 0 as Int32, tp: ts as RawPtr);
		local Int is out: 0;
		if { (rc as Int) == 0 } then {
			out: Mem:loadI64(ptr: ts, byteOffset: 0) * 1000000000 + Mem:loadI64(ptr: ts, byteOffset: 8);
		}
		Mem:free(ptr: ts);
		return out;
	}

	replace Function is sleepNs(Int is ns){
		if { ns <= 0 } then { return; }
		local Int is ts: Mem:alloc(bytes: 16);
		Mem:storeI64(ptr: ts, byteOffset: 0, val: ns / 1000000000);
		Mem:storeI64(ptr: ts, byteOffset: 8, val: ns % 1000000000);
		local Boolean is sleeping: true;
		while { sleeping } {
			local Int32 is rc: LibCTime:nanosleep(req: ts as RawPtr, rem: ts as RawPtr);
			if { (rc as Int) == -1 } then {
				local RawPtr is errP: LibCTime:__errno_location();
				local Int is errNo: Mem:loadI32(ptr: errP as Int, byteOffset: 0);
				if { errNo != 4 } then { sleeping: false; }
			} else {
				sleeping: false;
			}
		}
		Mem:free(ptr: ts);
	}

	replace Function of Int is localOffsetSec(Int is epochSec){
		local Int is tBuf: Mem:alloc(bytes: 8);
		local Int is localTm: Mem:alloc(bytes: 64);
		local Int is utcTm: Mem:alloc(bytes: 64);
		Mem:storeI64(ptr: tBuf, byteOffset: 0, val: epochSec);
		local RawPtr is lOk: LibCTime:localtime_r(timep: tBuf as RawPtr, result: localTm as RawPtr);
		local RawPtr is uOk: LibCTime:gmtime_r(timep: tBuf as RawPtr, result: utcTm as RawPtr);
		local Int is off: 0;
		if { (lOk as Int) != 0 && (uOk as Int) != 0 } then {
			off: TimeMath:offsetFromTm(localTm: localTm as RawPtr, utcTm: utcTm as RawPtr);
		}
		Mem:free(ptr: utcTm);
		Mem:free(ptr: localTm);
		Mem:free(ptr: tBuf);
		return off;
	}
}
