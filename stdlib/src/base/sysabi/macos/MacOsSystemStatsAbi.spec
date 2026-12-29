#! Package base:sysabi:macos
#! Pure-Spec macOS [SystemStatsAbi] backed by `libSystem.B.dylib` (sysctl/Mach) and IOKit.

Class of SystemStatsAbi is MacOsSystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', SystemStatsAbi],
		['base', 'sysabi', 'macos', [MacOsIoKit, MacOsLibSystem]]
	];

	local SpinLock is ioReportLock: ();
	local Boolean is ioReportTried: false;
	local Boolean is ioReportReady: false;
	local Int is hIoReport: 0;
	local Int is fnIrCopyChannels: 0;
	local Int is fnIrCreateSub: 0;
	local Int is fnIrCreateSamples: 0;
	local Int is fnIrCreateDelta: 0;
	local Int is fnIrStateCount: 0;
	local Int is fnIrStateName: 0;
	local Int is fnIrStateRes: 0;
	local Int is irSub: 0;
	local Int is irSubbedChannels: 0;
	local Int is prevGpuSample: 0;
	local Array of Int is gpuFreqTableMhz: Array();

	# Darwin Mach & sysctl constants (verified on macOS arm64 27.2.0).
	local Int is HOST_VM_INFO64: 4;
	local Int is HOST_VM_INFO64_COUNT: 104;
	local Int is SIZE_VM_STATS64: 416;
	local Int is OFF_VM_FREE_COUNT: 0;
	local Int is OFF_VM_ACTIVE_COUNT: 4;
	local Int is OFF_VM_INACTIVE_COUNT: 8;
	local Int is OFF_VM_WIRE_COUNT: 12;
	local Int is OFF_VM_PURGEABLE_COUNT: 88;
	local Int is OFF_VM_SPECULATIVE_COUNT: 92;
	local Int is OFF_VM_COMPRESSOR_COUNT: 128;
	local Int is OFF_VM_EXTERNAL_COUNT: 136;

	local Int is PROCESSOR_CPU_LOAD_INFO: 2;
	local Int is CPU_STATE_MAX: 4;
	local Int is CPU_STATE_USER: 0;
	local Int is CPU_STATE_SYSTEM: 1;
	local Int is CPU_STATE_IDLE: 2;
	local Int is CPU_STATE_NICE: 3;

	local Int is CTL_NET: 4;
	local Int is PF_ROUTE: 17;
	local Int is NET_RT_IFLIST2: 6;
	local Int is RTM_IFINFO2: 18;
	local Int is SIZE_IF_MSGHDR2: 160;
	local Int is OFF_IFM_MSGLEN: 0;
	local Int is OFF_IFM_TYPE: 3;
	local Int is OFF_IFM_FLAGS: 8;
	local Int is OFF_IFM_BAUDRATE: 48;
	local Int is OFF_IFM_IPACKETS: 64;
	local Int is OFF_IFM_IERRORS: 72;
	local Int is OFF_IFM_OPACKETS: 80;
	local Int is OFF_IFM_OERRORS: 88;
	local Int is OFF_IFM_IBYTES: 96;
	local Int is OFF_IFM_OBYTES: 104;
	local Int is OFF_IFM_IQDROPS: 128;
	local Int is AF_LINK: 18;
	local Int is IFF_UP: 1;
	local Int is IFF_LOOPBACK: 8;
	local Int is IFF_RUNNING: 64;

	local Function of Int is writeLine(String is line, Int is outBuf, Int is outCap){
		local Int is need: line:byteLength() + 1;
		if { outCap < need || outBuf == 0 } then { return -need; }
		local Int is n: line:byteLength();
		times n { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: line:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: n, val: 0);
		return n;
	}

	local Function of String is sysctlString(String is name){
		local Int is fn: MacOsLibSystem:shared:sym(name: 'sysctlbyname');
		if { fn == 0 } then { return ''; }
		local Int is cName: CStructBuf:allocCStr(s: name);
		if { cName == 0 } then { return ''; }
		local CStructBuf is lenBox: (bytes: 8);
		local String is out: '';
		if { lenBox:addr() != 0 } then {
			local Int is rc: DynLib:callI32(fn, cName as RawPtr, 0 as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
			local Int is sz: lenBox:getI64(offset: 0);
			if { rc == 0 && sz > 0 && sz < 4096 } then {
				local Int is buf: Mem:alloc(bytes: sz + 1);
				if { buf != 0 } then {
					lenBox:setI64(offset: 0, val: sz);
					local Int is rc2: DynLib:callI32(fn, cName as RawPtr, buf as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
					if { rc2 == 0 } then {
						Mem:storeByte(ptr: buf, byteOffset: sz, val: 0);
						local Int is len: Mem:cstrLen(cstrAddr: buf);
						if { len > 0 } then {
							out: Mem:strFromBytes(srcAddr: buf, len: len);
						}
					}
					Mem:free(ptr: buf);
				}
			}
		}
		lenBox:free();
		Mem:free(ptr: cName);
		return out;
	}

	local Function of Int is sysctlI64(String is name){
		local Int is fn: MacOsLibSystem:shared:sym(name: 'sysctlbyname');
		if { fn == 0 } then { return 0; }
		local Int is cName: CStructBuf:allocCStr(s: name);
		if { cName == 0 } then { return 0; }
		local CStructBuf is valBox: (bytes: 8);
		local CStructBuf is lenBox: (bytes: 8);
		local Int is out: 0;
		if { valBox:addr() != 0 && lenBox:addr() != 0 } then {
			lenBox:setI64(offset: 0, val: 8);
			local Int is rc: DynLib:callI32(fn, cName as RawPtr, valBox:addr() as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
			if { rc == 0 } then {
				out: valBox:getI64(offset: 0);
			}
		}
		lenBox:free();
		valBox:free();
		Mem:free(ptr: cName);
		return out;
	}

	local Function of Boolean is sysctlBytes(String is name, CStructBuf is dst, Int is size){
		local Int is fn: MacOsLibSystem:shared:sym(name: 'sysctlbyname');
		if { fn == 0 || dst:addr() == 0 } then { return false; }
		local Int is cName: CStructBuf:allocCStr(s: name);
		if { cName == 0 } then { return false; }
		local CStructBuf is lenBox: (bytes: 8);
		local Boolean is ok: false;
		if { lenBox:addr() != 0 } then {
			lenBox:setI64(offset: 0, val: size);
			local Int is rc: DynLib:callI32(fn, cName as RawPtr, dst:addr() as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
			ok: rc == 0;
		}
		lenBox:free();
		Mem:free(ptr: cName);
		return ok;
	}

	local Function of Int is taskSelfPort(){
		local Int is fnTrap: MacOsLibSystem:shared:sym(name: 'task_self_trap');
		if { fnTrap != 0 } then {
			return DynLib:callU32(fnTrap);
		}
		local Int is symSelf: MacOsLibSystem:shared:sym(name: 'mach_task_self_');
		if { symSelf != 0 } then {
			return Mem:loadU32(ptr: symSelf, byteOffset: 0);
		}
		return 0;
	}

	local Function of Int is readHostPageSize(Int is hostPort){
		local Int is fn: MacOsLibSystem:shared:sym(name: 'host_page_size');
		if { fn == 0 || hostPort == 0 } then { return 16384; }
		local CStructBuf is psBox: (bytes: 8);
		local Int is ps: 16384;
		if { psBox:addr() != 0 } then {
			local Int is kr: DynLib:callI32(fn, hostPort, psBox:addr() as RawPtr);
			if { kr == 0 } then {
				local Int is v: psBox:getI64(offset: 0);
				if { v > 0 } then { ps: v; }
			}
		}
		psBox:free();
		return ps;
	}

	local Function of String is formatFixed2(Int is rawVal, Int is fscale){
		if { fscale <= 0 } then { return '0.00'; }
		local Int is scaled: (rawVal * 100 + fscale / 2) / fscale;
		if { scaled < 0 } then { scaled: 0; }
		local Int is whole: scaled / 100;
		local Int is frac: scaled % 100;
		local String is fracStr: if({ frac < 10 }, { "0{{frac}}" }, { "{{frac}}" });
		return "{{whole}}.{{fracStr}}";
	}

	local Function of String is readGpuModel(){
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is it: io:matchingServices(className: 'IOAccelerator');
		if { it == 0 } then { return ''; }
		local String is model: '';
		local Int is svc: io:next(iterator: it);
		while { svc != 0 && model:length() == 0 } {
			local Int is prop: io:createProperty(entry: svc, key: 'model');
			if { prop != 0 } then {
				model: io:asString(ref: prop):trim();
				io:release(ref: prop);
			}
			io:releaseObj(obj: svc);
			if { model:length() == 0 } then {
				svc: io:next(iterator: it);
			} else {
				svc: 0;
			}
		}
		io:releaseObj(obj: it);
		return model;
	}

	replace Function of Int is supportedCapabilities(){
		# 1=MEMORY, 16=CORE_CPU, 32=NETWORK
		local Int is caps: 1 | 16 | 32;
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is it: io:matchingServices(className: 'IOAccelerator');
		if { it != 0 } then {
			local Int is svc: io:next(iterator: it);
			while { svc != 0 && (caps & 6) != 6 } {
				local Int is perf: io:createProperty(entry: svc, key: 'PerformanceStatistics');
				if { perf != 0 } then {
					if { io:dictValue(dict: perf, key: 'Device Utilization %') != 0 } then {
						caps: caps | 2;
					}
					if { io:dictValue(dict: perf, key: 'In use system memory') != 0 &&
						io:dictValue(dict: perf, key: 'Alloc system memory') != 0 } then {
						caps: caps | 4;
					}
					io:release(ref: perf);
				}
				io:releaseObj(obj: svc);
				svc: io:next(iterator: it);
			}
			io:releaseObj(obj: it);
		}
		if { readCpuTempMillicSafe() > 0 } then {
			caps: caps | 8;
		}
		if { readCpuFreqMhz() > 0 } then {
			caps: caps | 64;
		}
		return caps;
	}

	replace Function of Int is readMemoryStats(Int is outBuf, Int is outCap){
		local Int is totalBytes: sysctlI64(name: 'hw.memsize');
		if { totalBytes <= 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is totalKb: totalBytes / 1024;
		local Int is freeKb: 0;
		local Int is availKb: 0;
		local Int is buffersKb: 0;
		local Int is cachedKb: 0;

		local Int is fnHostSelf: MacOsLibSystem:shared:sym(name: 'mach_host_self');
		local Int is fnHostStats: MacOsLibSystem:shared:sym(name: 'host_statistics64');
		local Int is fnDealloc: MacOsLibSystem:shared:sym(name: 'mach_port_deallocate');
		if { fnHostSelf != 0 && fnHostStats != 0 } then {
			local Int is host: DynLib:callU32(fnHostSelf);
			local Int is pageSize: readHostPageSize(hostPort: host);
			local CStructBuf is vmBox: (bytes: SIZE_VM_STATS64);
			local CStructBuf is cntBox: (bytes: 8);
			if { vmBox:addr() != 0 && cntBox:addr() != 0 } then {
				cntBox:setI32(offset: 0, val: HOST_VM_INFO64_COUNT);
				local Int is kr: DynLib:callI32(fnHostStats, host, HOST_VM_INFO64, vmBox:addr() as RawPtr, cntBox:addr() as RawPtr);
				if { kr == 0 } then {
					local Int is freePages: vmBox:getU32(offset: OFF_VM_FREE_COUNT);
					local Int is activePages: vmBox:getU32(offset: OFF_VM_ACTIVE_COUNT);
					local Int is inactivePages: vmBox:getU32(offset: OFF_VM_INACTIVE_COUNT);
					local Int is wirePages: vmBox:getU32(offset: OFF_VM_WIRE_COUNT);
					local Int is purgeablePages: vmBox:getU32(offset: OFF_VM_PURGEABLE_COUNT);
					local Int is specPages: vmBox:getU32(offset: OFF_VM_SPECULATIVE_COUNT);
					local Int is compPages: vmBox:getU32(offset: OFF_VM_COMPRESSOR_COUNT);
					local Int is extPages: vmBox:getU32(offset: OFF_VM_EXTERNAL_COUNT);

					cachedKb: ((extPages + purgeablePages) * pageSize) / 1024;
					availKb: ((freePages + inactivePages + specPages) * pageSize) / 1024;
					local Int is usedKb: ((activePages + wirePages + compPages) * pageSize) / 1024;
					freeKb: totalKb - usedKb - cachedKb;
					if { freeKb < 0 } then { freeKb: 0; }
				}
			}
			cntBox:free();
			vmBox:free();
			if { fnDealloc != 0 && host != 0 } then {
				DynLib:callI32(fnDealloc, taskSelfPort(), host);
			}
		}

		local Int is swapTotalKb: 0;
		local Int is swapFreeKb: 0;
		local CStructBuf is swBox: (bytes: 32);
		if { sysctlBytes(name: 'vm.swapusage', dst: swBox, size: 32) } then {
			swapTotalKb: swBox:getI64(offset: 0) / 1024;
			swapFreeKb: swBox:getI64(offset: 8) / 1024;
		}
		swBox:free();

		local String is out: "{{totalKb}}\t{{freeKb}}\t{{availKb}}\t{{buffersKb}}\t{{cachedKb}}\t{{swapTotalKb}}\t{{swapFreeKb}}";
		return writeLine(line: out, outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readGpuStats(Int is outBuf, Int is outCap){
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is it: io:matchingServices(className: 'IOAccelerator');
		if { it == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Boolean is found: false;
		local Int is busy: 0;
		local Int is used: 0;
		local Int is total: 0;
		local Int is svc: io:next(iterator: it);
		while { svc != 0 && !found } {
			local Int is perf: io:createProperty(entry: svc, key: 'PerformanceStatistics');
			if { perf != 0 } then {
				local Int is utilRef: io:dictValue(dict: perf, key: 'Device Utilization %');
				local Int is usedRef: io:dictValue(dict: perf, key: 'In use system memory');
				local Int is allocRef: io:dictValue(dict: perf, key: 'Alloc system memory');
				if { utilRef != 0 || usedRef != 0 || allocRef != 0 } then {
					busy: io:asInt(ref: utilRef, fallback: 0);
					used: io:asInt(ref: usedRef, fallback: 0);
					total: io:asInt(ref: allocRef, fallback: 0);
					if { total > 0 && used > total } then { used: total; }
					found: true;
				}
				io:release(ref: perf);
			}
			io:releaseObj(obj: svc);
			if { !found } then {
				svc: io:next(iterator: it);
			} else {
				svc: 0;
			}
		}
		io:releaseObj(obj: it);
		if { !found } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is tempMc: readHidTempMillicSafe(wantGpu: true);
		local Int is clockMhz: readGpuClockMhzSafe();
		return writeLine(line: "{{busy}}\t{{used}}\t{{total}}\t{{tempMc}}\t{{clockMhz}}", outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readHardwareInfo(Int is outBuf, Int is outCap){
		local String is cpu: sysctlString(name: 'machdep.cpu.brand_string');
		local String is gpu: readGpuModel();
		local String is ver: sysctlString(name: 'kern.osproductversion');
		local String is os: if({ ver:length() > 0 }, { "macOS {{ver}}" }, { 'macOS' });
		local String is host: sysctlString(name: 'kern.hostname');
		local String is kernel: sysctlString(name: 'kern.osrelease');
		local String is arch: sysctlString(name: 'hw.machine');
		return writeLine(line: "{{cpu}}\t{{gpu}}\t{{os}}\t{{host}}\t{{kernel}}\t{{arch}}", outBuf: outBuf, outCap: outCap);
	}

	local Int is IOHID_EVENT_TEMP: 15;
	local Int is IOHID_FIELD_TEMP_LEVEL: 983040;
	local Int is CF_NUMBER_SINT32: 3;

	local Function of Int is hidSymIo(String is name){
		return MacOsIoKit:shared:symIo(name: name);
	}

	local Function of Int is hidSymCf(String is name){
		return MacOsIoKit:shared:symCf(name: name);
	}

	local Function of Int is createCfInt(Int is fnNumCreate, Int is val){
		local CStructBuf is box: (bytes: 8);
		if { box:addr() == 0 } then { return 0; }
		box:setI32(offset: 0, val: val);
		local Int is ref: DynLib:callPtr(fnNumCreate, 0 as RawPtr, CF_NUMBER_SINT32, box:addr() as RawPtr) as Int;
		box:free();
		return ref;
	}

	local Function of Int is createHidTempMatchDict(Int is fnNumCreate, Int is fnDictCreate, Int is fnCfRelease){
		local Int is keyCb: hidSymCf(name: 'kCFTypeDictionaryKeyCallBacks');
		local Int is valCb: hidSymCf(name: 'kCFTypeDictionaryValueCallBacks');
		if { keyCb == 0 || valCb == 0 } then { return 0; }
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is kPage: io:cfStr(text: 'PrimaryUsagePage');
		local Int is kUsage: io:cfStr(text: 'PrimaryUsage');
		local Int is vPage: createCfInt(fnNumCreate: fnNumCreate, val: 65280);
		local Int is vUsage: createCfInt(fnNumCreate: fnNumCreate, val: 5);
		local Int is dict: 0;
		local CStructBuf is keys: (bytes: 16);
		local CStructBuf is vals: (bytes: 16);
		if { kPage != 0 && kUsage != 0 && vPage != 0 && vUsage != 0 && keys:addr() != 0 && vals:addr() != 0 } then {
			keys:setI64(offset: 0, val: kPage);
			keys:setI64(offset: 8, val: kUsage);
			vals:setI64(offset: 0, val: vPage);
			vals:setI64(offset: 8, val: vUsage);
			dict: DynLib:callPtr(fnDictCreate, 0 as RawPtr, keys:addr() as RawPtr, vals:addr() as RawPtr, 2, keyCb as RawPtr, valCb as RawPtr) as Int;
		}
		vals:free();
		keys:free();
		if { vUsage != 0 } then { DynLib:callVoid(fnCfRelease, vUsage as RawPtr); }
		if { vPage != 0 } then { DynLib:callVoid(fnCfRelease, vPage as RawPtr); }
		if { kUsage != 0 } then { DynLib:callVoid(fnCfRelease, kUsage as RawPtr); }
		if { kPage != 0 } then { DynLib:callVoid(fnCfRelease, kPage as RawPtr); }
		return dict;
	}

	local Function of Int is classifyTempSensor(String is name){
		if { name:startsWith(prefix: 'pACC MTR Temp Sensor') || name:startsWith(prefix: 'eACC MTR Temp Sensor') } then {
			return 1;
		}
		if { name:startsWith(prefix: 'PMU tdie') } then { return 2; }
		if { name:startsWith(prefix: 'SOC MTR Temp Sensor') || name:startsWith(prefix: 'PMGR SOC Die Temp Sensor') } then {
			return 3;
		}
		if { name:startsWith(prefix: 'GPU MTR Temp Sensor') } then { return 4; }
		return 0;
	}

	local Function of Int is readHidSensorMillic(
		Int is svc, Int is kProduct, Int is fnCopyProp, Int is fnCopyEv, Int is fnGetFloat, Int is fnRelease
	){
		if { svc == 0 } then { return -1; }
		local Int is nameRef: DynLib:callPtr(fnCopyProp, svc as RawPtr, kProduct as RawPtr) as Int;
		local Int is evRef: DynLib:callPtr(fnCopyEv, svc as RawPtr, IOHID_EVENT_TEMP, 0, 0) as Int;
		local Int is encoded: -1;
		if { nameRef != 0 && evRef != 0 } then {
			local String is sName: MacOsIoKit:shared:asString(ref: nameRef);
			local Int is tier: classifyTempSensor(name: sName);
			if { tier > 0 } then {
				local Float is degC: DynLib:callF64(fnGetFloat, evRef as RawPtr, IOHID_FIELD_TEMP_LEVEL);
				if { degC > 0.0 && degC < 150.0 } then {
					encoded: tier * 1000000 + ((degC * 1000.0) as Int);
				}
			}
		}
		if { evRef != 0 } then { DynLib:callVoid(fnRelease, evRef as RawPtr); }
		if { nameRef != 0 } then { DynLib:callVoid(fnRelease, nameRef as RawPtr); }
		return encoded;
	}

	local Function of Int is collectHidTemps(
		Int is services, Int is kProduct, Int is fnArrCount, Int is fnArrAt,
		Int is fnCopyProp, Int is fnCopyEv, Int is fnGetFloat, Int is fnRelease,
		Boolean is wantGpu
	){
		local Int is n: DynLib:callI64(fnArrCount, services as RawPtr);
		if { n <= 0 } then { return -1; }
		local Int is count: if({ n > 256 }, { 256 }, { n });
		local Int is coreSum: 0;
		local Int is coreCnt: 0;
		local Int is pmuSum: 0;
		local Int is pmuCnt: 0;
		local Int is socSum: 0;
		local Int is socCnt: 0;
		local Int is gpuSum: 0;
		local Int is gpuCnt: 0;
		times count { (Int is i)
			local Int is svc: DynLib:callPtr(fnArrAt, services as RawPtr, i) as Int;
			local Int is enc: readHidSensorMillic(
				svc: svc, kProduct: kProduct, fnCopyProp: fnCopyProp,
				fnCopyEv: fnCopyEv, fnGetFloat: fnGetFloat, fnRelease: fnRelease
			);
			if { enc > 0 } then {
				local Int is tier: enc / 1000000;
				local Int is mc: enc % 1000000;
				if { tier == 1 } then { coreSum: coreSum + mc; coreCnt++; }
				else if { tier == 2 } then { pmuSum: pmuSum + mc; pmuCnt++; }
				else if { tier == 3 } then { socSum: socSum + mc; socCnt++; }
				else { gpuSum: gpuSum + mc; gpuCnt++; }
			}
		}
		if { wantGpu } then {
			return if({ gpuCnt > 0 }, { gpuSum / gpuCnt }, { -1 });
		}
		if { coreCnt > 0 } then { return coreSum / coreCnt; }
		if { pmuCnt > 0 } then { return pmuSum / pmuCnt; }
		if { socCnt > 0 } then { return socSum / socCnt; }
		return -1;
	}

	local Function of Int is readHidTempMillicSafe(Boolean is wantGpu){
		local MacOsIoKit is io: MacOsIoKit:shared;
		if { !io:ensureLoaded() } then { return -1; }
		local Int is fnCreate: hidSymIo(name: 'IOHIDEventSystemClientCreate');
		local Int is fnSetMatch: hidSymIo(name: 'IOHIDEventSystemClientSetMatching');
		local Int is fnCopySvcs: hidSymIo(name: 'IOHIDEventSystemClientCopyServices');
		local Int is fnCopyProp: hidSymIo(name: 'IOHIDServiceClientCopyProperty');
		local Int is fnCopyEv: hidSymIo(name: 'IOHIDServiceClientCopyEvent');
		local Int is fnGetFloat: hidSymIo(name: 'IOHIDEventGetFloatValue');
		local Int is fnNumCreate: hidSymCf(name: 'CFNumberCreate');
		local Int is fnDictCreate: hidSymCf(name: 'CFDictionaryCreate');
		local Int is fnArrCount: hidSymCf(name: 'CFArrayGetCount');
		local Int is fnArrAt: hidSymCf(name: 'CFArrayGetValueAtIndex');
		local Int is fnRelease: hidSymCf(name: 'CFRelease');
		if { fnCreate == 0 || fnSetMatch == 0 || fnCopySvcs == 0 || fnCopyProp == 0 ||
			fnCopyEv == 0 || fnGetFloat == 0 || fnNumCreate == 0 || fnDictCreate == 0 ||
			fnArrCount == 0 || fnArrAt == 0 || fnRelease == 0 } then {
			return -1;
		}
		local Int is client: DynLib:callPtr(fnCreate, 0 as RawPtr) as Int;
		if { client == 0 } then { return -1; }
		local Int is match: createHidTempMatchDict(fnNumCreate: fnNumCreate, fnDictCreate: fnDictCreate, fnCfRelease: fnRelease);
		if { match == 0 } then {
			DynLib:callVoid(fnRelease, client as RawPtr);
			return -1;
		}
		DynLib:callVoid(fnSetMatch, client as RawPtr, match as RawPtr);
		local Int is services: DynLib:callPtr(fnCopySvcs, client as RawPtr) as Int;
		local Int is kProduct: io:cfStr(text: 'Product');
		local Int is result: -1;
		if { services != 0 && kProduct != 0 } then {
			result: collectHidTemps(
				services: services, kProduct: kProduct, fnArrCount: fnArrCount, fnArrAt: fnArrAt,
				fnCopyProp: fnCopyProp, fnCopyEv: fnCopyEv, fnGetFloat: fnGetFloat, fnRelease: fnRelease,
				wantGpu: wantGpu
			);
		}
		if { kProduct != 0 } then { DynLib:callVoid(fnRelease, kProduct as RawPtr); }
		if { services != 0 } then { DynLib:callVoid(fnRelease, services as RawPtr); }
		DynLib:callVoid(fnRelease, match as RawPtr);
		DynLib:callVoid(fnRelease, client as RawPtr);
		return result;
	}

	local Function of Int is readCpuTempMillicSafe(){
		return readHidTempMillicSafe(wantGpu: false);
	}

	local Function is loadGpuFreqTable(){
		gpuFreqTableMhz: Array();
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is it: io:matchingServices(className: 'AppleARMIODevice');
		if { it == 0 } then { return; }
		local String is raw: '';
		local Int is svc: io:next(iterator: it);
		while { svc != 0 && raw:byteLength() == 0 } {
			raw: io:readDataProperty(entry: svc, key: 'voltage-states9');
			io:releaseObj(obj: svc);
			if { raw:byteLength() == 0 } then { svc: io:next(iterator: it); } else { svc: 0; }
		}
		io:releaseObj(obj: it);
		local Int is nPairs: raw:byteLength() / 8;
		times nPairs { (Int is i)
			local Int is off: i * 8;
			local Int is b0: raw:byteAt(index: off, default: 0) & 255;
			local Int is b1: raw:byteAt(index: off + 1, default: 0) & 255;
			local Int is b2: raw:byteAt(index: off + 2, default: 0) & 255;
			local Int is b3: raw:byteAt(index: off + 3, default: 0) & 255;
			local Int is freqHz: b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
			if { freqHz > 0 } then {
				gpuFreqTableMhz:add(item: freqHz / 1000000);
			}
		}
	}

	local Function of Boolean is initIoReportSubscription(){
		loadGpuFreqTable();
		local MacOsIoKit is io: MacOsIoKit:shared;
		if { gpuFreqTableMhz:length() == 0 || !io:ensureLoaded() } then { return false; }
		hIoReport: DynLib:open(path: '/usr/lib/libIOReport.dylib');
		if { hIoReport == 0 } then { return false; }
		fnIrCopyChannels: DynLib:sym(handle: hIoReport, name: 'IOReportCopyChannelsInGroup');
		fnIrCreateSub: DynLib:sym(handle: hIoReport, name: 'IOReportCreateSubscription');
		fnIrCreateSamples: DynLib:sym(handle: hIoReport, name: 'IOReportCreateSamples');
		fnIrCreateDelta: DynLib:sym(handle: hIoReport, name: 'IOReportCreateSamplesDelta');
		fnIrStateCount: DynLib:sym(handle: hIoReport, name: 'IOReportStateGetCount');
		fnIrStateName: DynLib:sym(handle: hIoReport, name: 'IOReportStateGetNameForIndex');
		fnIrStateRes: DynLib:sym(handle: hIoReport, name: 'IOReportStateGetResidency');
		if { fnIrCopyChannels == 0 || fnIrCreateSub == 0 || fnIrCreateSamples == 0 ||
			fnIrCreateDelta == 0 || fnIrStateCount == 0 || fnIrStateName == 0 || fnIrStateRes == 0 } then {
			return false;
		}
		local Int is grp: io:cfStr(text: 'GPU Stats');
		local Int is subGrp: io:cfStr(text: 'GPU Performance States');
		local Int is ch: DynLib:callPtr(fnIrCopyChannels, grp as RawPtr, subGrp as RawPtr, 0, 0, 0) as Int;
		io:release(ref: subGrp);
		io:release(ref: grp);
		if { ch == 0 } then { return false; }
		local CStructBuf is subBox: (bytes: 8);
		if { subBox:addr() != 0 } then {
			irSub: DynLib:callPtr(fnIrCreateSub, 0 as RawPtr, ch as RawPtr, subBox:addr() as RawPtr, 0, 0 as RawPtr) as Int;
			irSubbedChannels: subBox:getI64(offset: 0);
		}
		subBox:free();
		io:release(ref: ch);
		return irSub != 0 && irSubbedChannels != 0;
	}

	local Function of Boolean is ensureIoReportReady(){
		ioReportLock:lock();
		if { !ioReportTried } then {
			ioReportTried: true;
			ioReportReady: initIoReportSubscription();
		}
		local Boolean is ready: ioReportReady;
		ioReportLock:unlock();
		return ready;
	}

	local Function of Int is parsePStateIndex(String is stateName){
		if { stateName:length() < 2 || stateName:byteAt(index: 0, default: 0) != 80 } then { return -1; }
		local Int is val: 0;
		local Int is i: 1;
		while { i < stateName:length() } {
			local Int is b: stateName:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then {
				val: val * 10 + (b - 48);
			} else {
				return -1;
			}
			i++;
		}
		return val;
	}

	local Function of Int is weightedGpuMhzFromDelta(Int is delta){
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is fnArrCount: hidSymCf(name: 'CFArrayGetCount');
		local Int is fnArrAt: hidSymCf(name: 'CFArrayGetValueAtIndex');
		if { delta == 0 || fnArrCount == 0 || fnArrAt == 0 } then { return -1; }
		local Int is arr: io:dictValue(dict: delta, key: 'IOReportChannels');
		if { arr == 0 } then { return -1; }
		local Int is chCount: DynLib:callI64(fnArrCount, arr as RawPtr);
		local Int is weighted: 0;
		local Int is active: 0;
		times chCount { (Int is ci)
			local Int is ch: DynLib:callPtr(fnArrAt, arr as RawPtr, ci) as Int;
			if { ch != 0 } then {
				local Int is stCnt: DynLib:callI32(fnIrStateCount, ch as RawPtr);
				times stCnt { (Int is si)
					local Int is nameRef: DynLib:callPtr(fnIrStateName, ch as RawPtr, si) as Int;
					local Int is pIdx: parsePStateIndex(stateName: io:asString(ref: nameRef));
					local Int is fIdx: pIdx - 1;
					if { fIdx >= 0 && fIdx < gpuFreqTableMhz:length() } then {
						local Int is res: DynLib:callI64(fnIrStateRes, ch as RawPtr, si);
						if { res > 0 } then {
							weighted: weighted + res * gpuFreqTableMhz:get(index: fIdx, default: 0);
							active: active + res;
						}
					}
				}
			}
		}
		if { active <= 0 } then { return -1; }
		return weighted / active;
	}

	local Function of Int is readGpuClockMhzSafe(){
		if { !ensureIoReportReady() } then { return -1; }
		local MacOsIoKit is io: MacOsIoKit:shared;
		ioReportLock:lock();
		local Int is cur: DynLib:callPtr(fnIrCreateSamples, irSub as RawPtr, irSubbedChannels as RawPtr, 0 as RawPtr) as Int;
		local Int is mhz: -1;
		if { cur != 0 && prevGpuSample != 0 } then {
			local Int is delta: DynLib:callPtr(fnIrCreateDelta, prevGpuSample as RawPtr, cur as RawPtr, 0 as RawPtr) as Int;
			if { delta != 0 } then {
				mhz: weightedGpuMhzFromDelta(delta: delta);
				io:release(ref: delta);
			}
		}
		if { cur != 0 } then {
			if { prevGpuSample != 0 } then { io:release(ref: prevGpuSample); }
			prevGpuSample: cur;
		}
		ioReportLock:unlock();
		return mhz;
	}

	replace Function of Int is readCpuTempMillic(){
		return readCpuTempMillicSafe();
	}

	replace Function of Int is readCoreCpuStats(Int is outBuf, Int is outCap){
		local Int is fnHostSelf: MacOsLibSystem:shared:sym(name: 'mach_host_self');
		local Int is fnProcInfo: MacOsLibSystem:shared:sym(name: 'host_processor_info');
		local Int is fnVmDealloc: MacOsLibSystem:shared:sym(name: 'vm_deallocate');
		local Int is fnPortDealloc: MacOsLibSystem:shared:sym(name: 'mach_port_deallocate');
		if { fnHostSelf == 0 || fnProcInfo == 0 } then {
			return writeLine(line: '', outBuf: outBuf, outCap: outCap);
		}
		local Int is host: DynLib:callU32(fnHostSelf);
		local CStructBuf is numCpuBox: (bytes: 8);
		local CStructBuf is infoPtrBox: (bytes: 8);
		local CStructBuf is infoCntBox: (bytes: 8);
		local Array of String is rows: Array();
		if { numCpuBox:addr() != 0 && infoPtrBox:addr() != 0 && infoCntBox:addr() != 0 } then {
			local Int is kr: DynLib:callI32(
				fnProcInfo,
				host,
				PROCESSOR_CPU_LOAD_INFO,
				numCpuBox:addr() as RawPtr,
				infoPtrBox:addr() as RawPtr,
				infoCntBox:addr() as RawPtr
			);
			if { kr == 0 } then {
				local Int is nCpu: numCpuBox:getU32(offset: 0);
				local Int is infoPtr: infoPtrBox:getI64(offset: 0);
				local Int is infoCnt: infoCntBox:getU32(offset: 0);
				if { infoPtr != 0 && nCpu > 0 } then {
					times nCpu { (Int is c)
						if { (c + 1) * CPU_STATE_MAX <= infoCnt } then {
							local Int is base: infoPtr + (c * CPU_STATE_MAX * 4);
							local Int is user: Mem:loadU32(ptr: base, byteOffset: CPU_STATE_USER * 4);
							local Int is sys: Mem:loadU32(ptr: base, byteOffset: CPU_STATE_SYSTEM * 4);
							local Int is idle: Mem:loadU32(ptr: base, byteOffset: CPU_STATE_IDLE * 4);
							local Int is nice: Mem:loadU32(ptr: base, byteOffset: CPU_STATE_NICE * 4);
							local Int is total: user + sys + idle + nice;
							rows:add(item: "{{total}}\t{{idle}}");
						}
					}
				}
				if { infoPtr != 0 && fnVmDealloc != 0 } then {
					DynLib:callI32(fnVmDealloc, taskSelfPort(), infoPtr, infoCnt * 4);
				}
			}
		}
		infoCntBox:free();
		infoPtrBox:free();
		numCpuBox:free();
		if { fnPortDealloc != 0 && host != 0 } then {
			DynLib:callI32(fnPortDealloc, taskSelfPort(), host);
		}
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readHostStatus(Int is outBuf, Int is outCap){
		local Int is uptimeSec: 0;
		local Int is fnTime: MacOsLibSystem:shared:sym(name: 'time');
		local CStructBuf is btBox: (bytes: 16);
		if { fnTime != 0 && sysctlBytes(name: 'kern.boottime', dst: btBox, size: 16) } then {
			local Int is bootSec: btBox:getI64(offset: 0);
			local Int is nowSec: DynLib:callI64(fnTime, 0 as RawPtr);
			if { nowSec > bootSec && bootSec > 0 } then {
				uptimeSec: nowSec - bootSec;
			}
		}
		btBox:free();

		local String is l1: '0.00';
		local String is l5: '0.00';
		local String is l15: '0.00';
		local CStructBuf is laBox: (bytes: 24);
		if { sysctlBytes(name: 'vm.loadavg', dst: laBox, size: 24) } then {
			local Int is fscale: laBox:getI64(offset: 16);
			l1: formatFixed2(rawVal: laBox:getU32(offset: 0), fscale: fscale);
			l5: formatFixed2(rawVal: laBox:getU32(offset: 4), fscale: fscale);
			l15: formatFixed2(rawVal: laBox:getU32(offset: 8), fscale: fscale);
		}
		laBox:free();

		return writeLine(line: "{{uptimeSec}}\t{{l1}}\t{{l5}}\t{{l15}}", outBuf: outBuf, outCap: outCap);
	}

	local Function of String is formatHexByte(Int is v){
		local String is digits: '0123456789abcdef';
		local Int is hi: (v >> 4) & 15;
		local Int is lo: v & 15;
		return "{{digits:substring(start: hi, end: hi + 1)}}{{digits:substring(start: lo, end: lo + 1)}}";
	}

	local Function of String is formatMac(Int is ptr, Int is aLen){
		if { aLen != 6 } then { return ''; }
		local Array of String is parts: Array();
		times 6 { (Int is i)
			parts:add(item: formatHexByte(v: Mem:loadByte(ptr: ptr, byteOffset: i)));
		}
		return parts:join(separator: ':');
	}

	local Function of String is formatIfInfo2(Int is base, Int is msgLen){
		if { msgLen < SIZE_IF_MSGHDR2 + 8 } then { return ''; }
		local Int is msgType: Mem:loadByte(ptr: base, byteOffset: OFF_IFM_TYPE);
		if { msgType != RTM_IFINFO2 } then { return ''; }
		local Int is flags: Mem:loadU32(ptr: base, byteOffset: OFF_IFM_FLAGS);
		if { (flags & IFF_LOOPBACK) != 0 } then { return ''; }
		local Int is sdl: base + SIZE_IF_MSGHDR2;
		local Int is fam: Mem:loadByte(ptr: sdl, byteOffset: 1);
		local Int is nLen: Mem:loadByte(ptr: sdl, byteOffset: 5);
		local Int is aLen: Mem:loadByte(ptr: sdl, byteOffset: 6);
		if { fam != AF_LINK || nLen <= 0 || nLen >= 64 || SIZE_IF_MSGHDR2 + 8 + nLen > msgLen } then { return ''; }
		local String is name: Mem:strFromBytes(srcAddr: sdl + 8, len: nLen);
		if { name == 'lo0' } then { return ''; }
		local Int is rxBytes: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_IBYTES);
		local Int is txBytes: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_OBYTES);
		local Int is rxPkts: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_IPACKETS);
		local Int is txPkts: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_OPACKETS);
		local Int is rxErrs: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_IERRORS);
		local Int is txErrs: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_OERRORS);
		local Int is rxDrops: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_IQDROPS);
		local Int is baud: Mem:loadI64(ptr: base, byteOffset: OFF_IFM_BAUDRATE);
		local Int is speedMbps: if({ baud > 0 }, { baud / 1000000 }, { 0 });
		local Int is isUp: if({ (flags & IFF_UP) != 0 && (flags & IFF_RUNNING) != 0 }, { 1 }, { 0 });
		local String is mac: if({ SIZE_IF_MSGHDR2 + 8 + nLen + aLen <= msgLen }, { formatMac(ptr: sdl + 8 + nLen, aLen: aLen) }, { '' });
		return "{{name}}\t{{rxBytes}}\t{{txBytes}}\t{{isUp}}\t{{speedMbps}}\t{{rxPkts}}\t{{txPkts}}\t{{rxErrs}}\t{{txErrs}}\t{{rxDrops}}\t0\t{{mac}}\t\t";
	}

	local Function is parseIfList(Int is buf, Int is filled, Array of String is rows){
		local Int is off: 0;
		while { off + SIZE_IF_MSGHDR2 <= filled } {
			local Int is lo: Mem:loadByte(ptr: buf + off, byteOffset: OFF_IFM_MSGLEN);
			local Int is hi: Mem:loadByte(ptr: buf + off, byteOffset: OFF_IFM_MSGLEN + 1);
			local Int is msgLen: lo | (hi << 8);
			if { msgLen <= 0 || off + msgLen > filled } then { breakLoop(); }
			local String is row: formatIfInfo2(base: buf + off, msgLen: msgLen);
			if { row:length() > 0 } then { rows:add(item: row); }
			off: off + msgLen;
		}
	}

	replace Function of Int is readNetworkStats(Int is outBuf, Int is outCap){
		local Int is fnSysctl: MacOsLibSystem:shared:sym(name: 'sysctl');
		if { fnSysctl == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }

		local CStructBuf is mib: (bytes: 24);
		local CStructBuf is lenBox: (bytes: 8);
		local Array of String is rows: Array();
		if { mib:addr() == 0 || lenBox:addr() == 0 } then {
			lenBox:free();
			mib:free();
			return writeLine(line: '', outBuf: outBuf, outCap: outCap);
		}
		mib:setI32(offset: 0, val: CTL_NET);
		mib:setI32(offset: 4, val: PF_ROUTE);
		mib:setI32(offset: 8, val: 0);
		mib:setI32(offset: 12, val: 0);
		mib:setI32(offset: 16, val: NET_RT_IFLIST2);
		mib:setI32(offset: 20, val: 0);

		local Int is rc: DynLib:callI32(fnSysctl, mib:addr() as RawPtr, 6, 0 as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
		local Int is bufSz: lenBox:getI64(offset: 0);
		if { rc == 0 && bufSz > 0 } then {
			local Int is cap: bufSz + 4096;
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf != 0 } then {
				lenBox:setI64(offset: 0, val: cap);
				local Int is rc2: DynLib:callI32(fnSysctl, mib:addr() as RawPtr, 6, buf as RawPtr, lenBox:addr() as RawPtr, 0 as RawPtr, 0);
				local Int is filled: lenBox:getI64(offset: 0);
				if { rc2 == 0 && filled > 0 } then {
					parseIfList(buf: buf, filled: filled, rows: rows);
				}
				Mem:free(ptr: buf);
			}
		}
		lenBox:free();
		mib:free();
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readCpuFreqMhz(){
		local Int is hz: sysctlI64(name: 'hw.cpufrequency');
		if { hz <= 0 } then { return -1; }
		return hz / 1000000;
	}
}
