#! Package base:sysabi:linux
#! Pure-Spec Linux [SystemStatsAbi] reading `/proc/meminfo` and DRM `/sys/class/drm/card*/device/*`.

Class of SystemStatsAbi is LinuxSystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', Array],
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
		local Int is caps: 1;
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
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:startsWith(prefix: 'MemTotal:') } then { totalKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'MemFree:') } then { freeKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'MemAvailable:') } then { availKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'Buffers:') } then { buffersKb: parseMeminfoValue(line: line); }
			if { line:startsWith(prefix: 'Cached:') } then { cachedKb: parseMeminfoValue(line: line); }
		}
		local String is out: "{{totalKb}}\t{{freeKb}}\t{{availKb}}\t{{buffersKb}}\t{{cachedKb}}";
		return writeLine(line: out, outBuf: outBuf, outCap: outCap);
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
		local String is out: "{{busy}}\t{{used}}\t{{total}}";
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

	replace Function of Int is readHardwareInfo(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return writeLine(line: '', outBuf: outBuf, outCap: outCap); }
		local String is cpu: readCpuModel(lc: lc);
		local String is gpu: readGpuModel(lc: lc);
		local String is os: readOsName(lc: lc);
		return writeLine(line: "{{cpu}}\t{{gpu}}\t{{os}}", outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is readCpuTempMillic(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return -1; }
		return findCpuTempMillic(lc: lc);
	}
}
