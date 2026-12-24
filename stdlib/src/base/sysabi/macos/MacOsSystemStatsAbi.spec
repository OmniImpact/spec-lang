#! Package base:sysabi:macos
#! Best-effort macOS [SystemStatsAbi] placeholder to be validated natively.

Class of SystemStatsAbi is MacOsSystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sysabi', 'interfaces', SystemStatsAbi]
	];

	replace Function of Int is supportedCapabilities(){ return 0; }

	replace Function of Int is readMemoryStats(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}

	replace Function of Int is readGpuStats(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}

	replace Function of Int is readHardwareInfo(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}

	replace Function of Int is readCpuTempMillic(){ return -1; }

	replace Function of Int is readCoreCpuStats(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}

	replace Function of Int is readHostStatus(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}

	replace Function of Int is readNetworkStats(Int is outBuf, Int is outCap){
		if { outCap > 0 && outBuf != 0 } then { Mem:storeByte(ptr: outBuf, byteOffset: 0, val: 0); }
		return 0;
	}
}
