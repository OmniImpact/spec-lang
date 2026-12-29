#! Package base:sysabi:linux
#! Pure-Spec Linux [SystemStatsAbi] reading `/proc/meminfo` and DRM `/sys/class/drm/card*/device/*`.

Class of SystemStatsAbi is LinuxSystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Table]],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', SystemStatsAbi],
		['base', 'sysabi', 'linux', [LinuxLibcProcess, LinuxProcessLayout]]
	];

	local Function of String is readProcText(LinuxLibcProcess is lc, String is path){
		if { lc:fnOpen == 0 || lc:fnRead == 0 || lc:fnClose == 0 } then { return ''; }
		local Int is pCstr: CStructBuf:allocCStr(s: path);
		if { pCstr == 0 } then { return ''; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return ''; }
		local Int is cap: 8192;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then {
			DynLib:callI32(lc:fnClose, fd);
			return '';
		}
		local Array of String is chunks: Array();
		local Int is n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, cap - 1);
		while { n > 0 } {
			chunks:add(item: Mem:strFromBytes(srcAddr: buf, len: n));
			n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, cap - 1);
		}
		Mem:free(ptr: buf);
		DynLib:callI32(lc:fnClose, fd);
		return chunks:join(separator: '');
	}

	local Function of Int is parseUInt(String is s){
		local Int is val: 0;
		local Int is i: 0;
		local Int is n: s:length();
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then {
				val: val * 10 + (b - 48);
			}
			i++;
		}
		return val;
	}

	local Function of Int is writeLine(String is line, Int is outBuf, Int is outCap){
		local Int is need: line:length() + 1;
		if { outCap < need || outBuf == 0 } then { return -need; }
		local Int is n: line:length();
		times n { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: line:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: n, val: 0);
		return n;
	}

	local Function of Int is parseMeminfoValue(String is line){
		local Int is colon: line:indexOf(search: ':');
		if { colon < 0 } then { return 0; }
		local String is rest: line:substring(start: colon + 1, end: line:length()):trim();
		local Int is sp: rest:indexOf(search: ' ');
		local String is numStr: if({ sp > 0 }, { rest:substring(start: 0, end: sp) }, { rest });
		return parseUInt(s: numStr);
	}

	local Function of String is findGpuDeviceBase(LinuxLibcProcess is lc){
		local Int is cardIdx: 0;
		while { cardIdx < 8 } {
			local String is base: "/sys/class/drm/card{{cardIdx}}/device";
			local String is busy: readProcText(lc: lc, path: "{{base}}/gpu_busy_percent"):trim();
			local String is vtot: readProcText(lc: lc, path: "{{base}}/mem_info_vram_total"):trim();
			if { busy:length() > 0 || vtot:length() > 0 } then {
				return base;
			}
			cardIdx++;
		}
		return '';
	}

	local Function of Int is findCpuTempMillic(LinuxLibcProcess is lc){
		local Int is acpiFallback: -1;
		local Int is idx: 0;
		while { idx < 32 } {
			local String is base: "/sys/class/hwmon/hwmon{{idx}}";
			local String is name: readProcText(lc: lc, path: "{{base}}/name"):trim();
			if { name:length() > 0 } then {
				local String is raw: readProcText(lc: lc, path: "{{base}}/temp1_input"):trim();
				if { raw:length() > 0 } then {
					local Int is mc: parseUInt(s: raw);
					if { mc > 0 } then {
						if { name == 'k10temp' || name == 'coretemp' || name == 'zenpower' } then {
							return mc;
						}
						if { name == 'acpitz' && acpiFallback < 0 } then {
							acpiFallback: mc;
						}
					}
				}
			}
			idx++;
		}
		if { acpiFallback > 0 } then { return acpiFallback; }
		local String is tz: readProcText(lc: lc, path: '/sys/class/thermal/thermal_zone0/temp'):trim();
		if { tz:length() > 0 } then {
			local Int is tzMc: parseUInt(s: tz);
			if { tzMc > 0 } then { return tzMc; }
		}
		return -1;
	}

	replace Function of Int is supportedCapabilities(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local Int is caps: 1 | 16 | 32;
		local String is base: findGpuDeviceBase(lc: lc);
		if { base:length() > 0 } then {
			if { readProcText(lc: lc, path: "{{base}}/gpu_busy_percent"):trim():length() > 0 } then {
				caps: caps | 2;
			}
			if { readProcText(lc: lc, path: "{{base}}/mem_info_vram_total"):trim():length() > 0 } then {
				caps: caps | 4;
			}
		}
		if { findCpuTempMillic(lc: lc) > 0 } then {
			caps: caps | 8;
		}
		if { readCpuFreqMhzWith(lc: lc) > 0 } then {
			caps: caps | 64;
		}
		return caps;
	}

	replace Function of Int is readMemoryStats(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is raw: readProcText(lc: lc, path: '/proc/meminfo');
		if { raw:length() == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Int is totalKb: 0;
		local Int is freeKb: 0;
		local Int is availKb: 0;
		local Int is buffersKb: 0;
		local Int is cachedKb: 0;
		local Int is swapTotalKb: 0;
		local Int is swapFreeKb: 0;
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:startsWith(prefix: 'MemTotal:') } then { totalKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'MemFree:') } then { freeKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'MemAvailable:') } then { availKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'Buffers:') } then { buffersKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'Cached:') } then { cachedKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'SwapTotal:') } then { swapTotalKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'SwapFree:') } then { swapFreeKb: parseMeminfoValue(line: line); }
		}
		local String is out: "{{totalKb}}\t{{freeKb}}\t{{availKb}}\t{{buffersKb}}\t{{cachedKb}}\t{{swapTotalKb}}\t{{swapFreeKb}}";
		return writeLine(line: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of String is findGpuHwmonDir(LinuxLibcProcess is lc, String is base){
		local Int is idx: 0;
		while { idx < 32 } {
			local String is dir: "{{base}}/hwmon/hwmon{{idx}}";
			if { readProcText(lc: lc, path: "{{dir}}/name"):trim():length() > 0 } then {
				return dir;
			}
			idx++;
		}
		return '';
	}

	replace Function of Int is readGpuStats(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is base: findGpuDeviceBase(lc: lc);
		if { base:length() == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is busyStr: readProcText(lc: lc, path: "{{base}}/gpu_busy_percent"):trim();
		local String is usedStr: readProcText(lc: lc, path: "{{base}}/mem_info_vram_used"):trim();
		local String is totalStr: readProcText(lc: lc, path: "{{base}}/mem_info_vram_total"):trim();
		local Int is busy: if({ busyStr:length() > 0 }, { parseUInt(s: busyStr) }, { 0 });
		local Int is used: if({ usedStr:length() > 0 }, { parseUInt(s: usedStr) }, { 0 });
		local Int is total: if({ totalStr:length() > 0 }, { parseUInt(s: totalStr) }, { 0 });
		local Int is tempMc: -1;
		local Int is clockMhz: -1;
		local String is hwmonDir: findGpuHwmonDir(lc: lc, base: base);
		if { hwmonDir:length() > 0 } then {
			local String is tempStr: readProcText(lc: lc, path: "{{hwmonDir}}/temp1_input"):trim();
			if { tempStr:length() > 0 } then {
				local Int is parsedT: parseUInt(s: tempStr);
				if { parsedT > 0 } then { tempMc: parsedT; }
			}
			local String is freqStr: readProcText(lc: lc, path: "{{hwmonDir}}/freq1_input"):trim();
			if { freqStr:length() > 0 } then {
				local Int is hz: parseUInt(s: freqStr);
				if { hz > 0 } then { clockMhz: hz / 1000000; }
			}
		}
		local String is out: "{{busy}}\t{{used}}\t{{total}}\t{{tempMc}}\t{{clockMhz}}";
		return writeLine(line: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of String is stripHexPrefix(String is raw){
		local String is s: raw:trim():toLower();
		if { s:startsWith(prefix: '0x') } then {
			return s:substring(start: 2, end: s:length());
		}
		return s;
	}

	local Function of String is lookupPciDeviceName(LinuxLibcProcess is lc, String is vendorHex, String is deviceHex){
		if { vendorHex:length() == 0 || deviceHex:length() == 0 } then { return ''; }
		local String is db: readProcText(lc: lc, path: '/usr/share/misc/pci.ids');
		if { db:length() == 0 } then {
			db: readProcText(lc: lc, path: '/usr/share/hwdata/pci.ids');
		}
		if { db:length() == 0 } then { return ''; }
		local Boolean is inVendor: false;
		local String is devPrefix: "\t{{deviceHex}}";
		local Array of String is lines: db:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:length() > 0 && !line:startsWith(prefix: '#') } then {
				if { !line:startsWith(prefix: "\t") } then {
					if { inVendor } then { return ''; }
					if { line:toLower():startsWith(prefix: "{{vendorHex}} ") } then {
						inVendor: true;
					}
				} else {
					if { inVendor && !line:startsWith(prefix: "\t\t") && line:toLower():startsWith(prefix: devPrefix) } then {
						local Int is pLen: devPrefix:length();
						if { line:length() > pLen && line:byteAt(index: pLen, default: 0) == 32 } then {
							return line:substring(start: pLen + 1, end: line:length()):trim();
						}
					}
				}
			}
		}
		return '';
	}

	local Function of String is readCpuModel(LinuxLibcProcess is lc){
		local String is raw: readProcText(lc: lc, path: '/proc/cpuinfo');
		if { raw:length() == 0 } then { return ''; }
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:startsWith(prefix: 'model name') } then {
				local Int is colon: line:indexOf(search: ':');
				if { colon >= 0 } then {
					return line:substring(start: colon + 1, end: line:length()):trim();
				}
			}
		}
		return '';
	}

	local Function of String is readGpuModel(LinuxLibcProcess is lc){
		local String is base: findGpuDeviceBase(lc: lc);
		if { base:length() == 0 } then { return ''; }
		local String is vendor: stripHexPrefix(raw: readProcText(lc: lc, path: "{{base}}/vendor"));
		local String is device: stripHexPrefix(raw: readProcText(lc: lc, path: "{{base}}/device"));
		local String is name: lookupPciDeviceName(lc: lc, vendorHex: vendor, deviceHex: device);
		if { name:length() > 0 } then { return name; }
		if { vendor:length() > 0 && device:length() > 0 } then { return "{{vendor}}:{{device}}"; }
		return '';
	}

	local Function of String is unquoteVal(String is raw){
		local String is s: raw:trim();
		if { s:length() >= 2 && s:startsWith(prefix: '"') && s:endsWith(suffix: '"') } then {
			return s:substring(start: 1, end: s:length() - 1);
		}
		return s;
	}

	local Function of String is readOsName(LinuxLibcProcess is lc){
		local String is raw: readProcText(lc: lc, path: '/etc/os-release');
		if { raw:length() == 0 } then { return 'Linux'; }
		local String is pretty: '';
		local String is name: '';
		local String is verId: '';
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:startsWith(prefix: 'PRETTY_NAME=') } then {
				pretty: unquoteVal(raw: line:substring(start: 12, end: line:length()));
			}
			if { line:startsWith(prefix: 'NAME=') } then {
				name: unquoteVal(raw: line:substring(start: 5, end: line:length()));
			}
			if { line:startsWith(prefix: 'VERSION_ID=') } then {
				verId: unquoteVal(raw: line:substring(start: 11, end: line:length()));
			}
		}
		if { pretty:length() > 0 } then { return pretty; }
		if { name:length() > 0 && verId:length() > 0 } then { return "{{name}} {{verId}}"; }
		if { name:length() > 0 } then { return name; }
		return 'Linux';
	}

	local Function of Array of String is splitWhitespace(String is line){
		local Array of String is raw: line:split(delimiter: ' ');
		local Array of String is out: Array();
		times raw:length() { (Int is i)
			local String is tok: raw:get(index: i, default: ''):trim();
			if { tok:length() > 0 } then { out:add(item: tok); }
		}
		return out;
	}

	local Function of String is detectArch(LinuxLibcProcess is lc){
		local String is raw: readProcText(lc: lc, path: '/proc/cpuinfo');
		if { raw:contains(needle: ' lm ') || raw:contains(needle: "\tlm") } then { return 'x86_64'; }
		if { raw:contains(needle: 'CPU architecture: 8') || raw:contains(needle: 'aarch64') } then { return 'aarch64'; }
		return '';
	}

	replace Function of Int is readHardwareInfo(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is cpu: readCpuModel(lc: lc);
		local String is gpu: readGpuModel(lc: lc);
		local String is os: readOsName(lc: lc);
		local String is host: readProcText(lc: lc, path: '/proc/sys/kernel/hostname'):trim();
		local String is kernel: readProcText(lc: lc, path: '/proc/sys/kernel/osrelease'):trim();
		local String is arch: detectArch(lc: lc);
		return writeLine(line: "{{cpu}}\t{{gpu}}\t{{os}}\t{{host}}\t{{kernel}}\t{{arch}}", outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readCpuTempMillic(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return -1; }
		return findCpuTempMillic(lc: lc);
	}

	local Function of Int is readCpuFreqMhzWith(LinuxLibcProcess is lc){
		local String is khzRaw: readProcText(lc: lc, path: '/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq'):trim();
		if { khzRaw:length() > 0 } then {
			local Int is mhz: parseUInt(s: khzRaw) / 1000;
			if { mhz > 0 } then { return mhz; }
		}
		local String is info: readProcText(lc: lc, path: '/proc/cpuinfo');
		if { info:length() > 0 } then {
			local Array of String is lines: info:split(delimiter: "\n");
			times lines:length() { (Int is i)
				local String is line: lines:get(index: i, default: '');
				if { line:startsWith(prefix: 'cpu MHz') } then {
					local Int is colon: line:indexOf(search: ':');
					if { colon >= 0 } then {
						local String is val: line:substring(start: colon + 1, end: line:length()):trim();
						local Int is dot: val:indexOf(search: '.');
						local String is whole: if({ dot > 0 }, { val:substring(start: 0, end: dot) }, { val });
						local Int is mhz2: parseUInt(s: whole);
						if { mhz2 > 0 } then { return mhz2; }
					}
				}
			}
		}
		return -1;
	}

	replace Function of Int is readCpuFreqMhz(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return -1; }
		return readCpuFreqMhzWith(lc: lc);
	}

	replace Function of Int is readCoreCpuStats(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is raw: readProcText(lc: lc, path: '/proc/stat');
		if { raw:length() == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local Array of String is rows: Array();
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:startsWith(prefix: 'cpu') && line:length() > 3 } then {
				local Int is b3: line:byteAt(index: 3, default: 0);
				if { b3 >= 48 && b3 <= 57 } then {
					local Array of String is f: splitWhitespace(line: line);
					if { f:length() >= 5 } then {
						local Int is colLimit: if { f:length() < 9 } then { f:length() } else { 9 };
						local Int is total: 0;
						local Int is k: 1;
						while { k < colLimit } {
							total: total + parseUInt(s: f:get(index: k, default: '0'));
							k++;
						}
						local Int is idle: parseUInt(s: f:get(index: 4, default: '0'));
						if { f:length() >= 6 } then {
							idle: idle + parseUInt(s: f:get(index: 5, default: '0'));
						}
						rows:add(item: "{{total}}\t{{idle}}");
					}
				}
			}
		}
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readHostStatus(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is upRaw: readProcText(lc: lc, path: '/proc/uptime'):trim();
		local Int is uptimeSec: 0;
		if { upRaw:length() > 0 } then {
			local Int is dot: upRaw:indexOf(search: '.');
			local Int is sp: upRaw:indexOf(search: ' ');
			local Int is cut: if { dot > 0 } then { dot } else { if { sp > 0 } then { sp } else { upRaw:length() } };
			uptimeSec: parseUInt(s: upRaw:substring(start: 0, end: cut));
		}
		local String is loadRaw: readProcText(lc: lc, path: '/proc/loadavg'):trim();
		local Array of String is lf: splitWhitespace(line: loadRaw);
		local String is l1: lf:get(index: 0, default: '0.00');
		local String is l5: lf:get(index: 1, default: '0.00');
		local String is l15: lf:get(index: 2, default: '0.00');
		return writeLine(line: "{{uptimeSec}}\t{{l1}}\t{{l5}}\t{{l15}}", outBuf: outBuf, outCap: outCap);
	}

	local Function of String is readCStr(Int is addr){
		if { addr == 0 } then { return ''; }
		local Int is n: Mem:cstrLen(cstrAddr: addr);
		if { n <= 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: addr, len: n);
	}

	local Function is recordIfAddr(
		Int is cur,
		Int is family,
		Int is addrOff,
		Int is fnNtop,
		CStructBuf is txtBuf,
		[String: String] is out
	){
		local Int is namePtr: Mem:loadI64(ptr: cur, byteOffset: 8);
		local Int is saPtr: Mem:loadI64(ptr: cur, byteOffset: 24);
		if { namePtr == 0 || saPtr == 0 } then { return; }
		local Int is fam: Mem:loadByte(ptr: saPtr, byteOffset: 0) | (Mem:loadByte(ptr: saPtr, byteOffset: 1) << 8);
		if { fam != family } then { return; }
		local String is name: readCStr(addr: namePtr);
		if { name:length() == 0 || name == 'lo' || out:has(key: name) } then { return; }
		local Int is res: DynLib:callI64(fnNtop, family, (saPtr + addrOff) as RawPtr, txtBuf:addr() as RawPtr, 64);
		if { res != 0 } then {
			out:set(key: name, value: readCStr(addr: txtBuf:addr()));
		}
	}

	local Function of [String: String] is readIfAddrs(Int is family){
		local [String: String] is out: ();
		local Int is lib: DynLib:open(path: 'libc.so.6');
		if { lib == 0 } then { return out; }
		local Int is fnGet: DynLib:sym(handle: lib, name: 'getifaddrs');
		local Int is fnFree: DynLib:sym(handle: lib, name: 'freeifaddrs');
		local Int is fnNtop: DynLib:sym(handle: lib, name: 'inet_ntop');
		if { fnGet == 0 || fnFree == 0 || fnNtop == 0 } then { return out; }
		local CStructBuf is headBox: (bytes: 8);
		local CStructBuf is txtBuf: (bytes: 64);
		if { headBox:addr() == 0 || txtBuf:addr() == 0 } then {
			txtBuf:free();
			headBox:free();
			return out;
		}
		if { DynLib:callI32(fnGet, headBox:addr() as RawPtr) == 0 } then {
			local Int is head: headBox:getI64(offset: 0);
			local Int is cur: head;
			local Int is addrOff: if({ family == 2 }, { 4 }, { 8 });
			while { cur != 0 } {
				recordIfAddr(cur: cur, family: family, addrOff: addrOff, fnNtop: fnNtop, txtBuf: txtBuf, out: out);
				cur: Mem:loadI64(ptr: cur, byteOffset: 0);
			}
			if { head != 0 } then { DynLib:callVoid(fnFree, head as RawPtr); }
		}
		txtBuf:free();
		headBox:free();
		return out;
	}

	local Function of String is formatNetLine(
		LinuxLibcProcess is lc,
		String is rawLine,
		[String: String] is ipv4ByName,
		[String: String] is ipv6ByName
	){
		local String is line: rawLine:trim();
		local Int is colon: line:indexOf(search: ':');
		if { colon <= 0 } then { return ''; }
		local String is iface: line:substring(start: 0, end: colon):trim();
		if { iface:length() == 0 || iface == 'lo' } then { return ''; }
		local Array of String is f: splitWhitespace(line: line:substring(start: colon + 1, end: line:length()));
		if { f:length() < 9 } then { return ''; }
		local Int is rxBytes: parseUInt(s: f:get(index: 0, default: '0'));
		local Int is rxPackets: parseUInt(s: f:get(index: 1, default: '0'));
		local Int is rxErrors: parseUInt(s: f:get(index: 2, default: '0'));
		local Int is rxDrops: parseUInt(s: f:get(index: 3, default: '0'));
		local Int is txBytes: parseUInt(s: f:get(index: 8, default: '0'));
		local Int is txPackets: if({ f:length() > 9 }, { parseUInt(s: f:get(index: 9, default: '0')) }, { 0 });
		local Int is txErrors: if({ f:length() > 10 }, { parseUInt(s: f:get(index: 10, default: '0')) }, { 0 });
		local Int is txDrops: if({ f:length() > 11 }, { parseUInt(s: f:get(index: 11, default: '0')) }, { 0 });
		local String is state: readProcText(lc: lc, path: "/sys/class/net/{{iface}}/operstate"):trim();
		local Int is isUp: if { state == 'up' } then { 1 } else { 0 };
		local String is spRaw: readProcText(lc: lc, path: "/sys/class/net/{{iface}}/speed"):trim();
		local Int is speed: if { spRaw:length() > 0 && !spRaw:startsWith(prefix: '-') } then { parseUInt(s: spRaw) } else { 0 };
		local String is mac: readProcText(lc: lc, path: "/sys/class/net/{{iface}}/address"):trim();
		local String is ip4: ipv4ByName:get(key: iface, default: '');
		local String is ip6: ipv6ByName:get(key: iface, default: '');
		return "{{iface}}\t{{rxBytes}}\t{{txBytes}}\t{{isUp}}\t{{speed}}\t{{rxPackets}}\t{{txPackets}}\t{{rxErrors}}\t{{txErrors}}\t{{rxDrops}}\t{{txDrops}}\t{{mac}}\t{{ip4}}\t{{ip6}}";
	}

	replace Function of Int is readNetworkStats(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is raw: readProcText(lc: lc, path: '/proc/net/dev');
		if { raw:length() == 0 } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local [String: String] is ipv4ByName: readIfAddrs(family: 2);
		local [String: String] is ipv6ByName: readIfAddrs(family: 10);
		local Array of String is rows: Array();
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			if { i >= 2 } then {
				local String is row: formatNetLine(
					lc: lc, rawLine: lines:get(index: i, default: ''), ipv4ByName: ipv4ByName, ipv6ByName: ipv6ByName
				);
				if { row:length() > 0 } then { rows:add(item: row); }
			}
		}
		return writeLine(line: rows:join(separator: "\n"), outBuf: outBuf, outCap: outCap);
	}
}
