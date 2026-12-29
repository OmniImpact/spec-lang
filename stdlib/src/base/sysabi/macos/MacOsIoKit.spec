#! Package base:sysabi:macos
#! Shared lazily-loaded IOKit + CoreFoundation helpers for macOS telemetry ABIs.

## Lazily-loaded IOKit and CoreFoundation dynamic symbol cache and helpers.
Class is MacOsIoKit{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), SpinLock]]
	];

	held MacOsIoKit is shared: ();

	local SpinLock is initLock: ();
	local Boolean is loaded: false;
	local Boolean is ok: false;

	local Int is hIoKit: 0;
	local Int is hCf: 0;

	local Int is fnServiceMatching: 0;
	local Int is fnGetMatchingServices: 0;
	local Int is fnIteratorNext: 0;
	local Int is fnObjectRelease: 0;
	local Int is fnCreateCfProperty: 0;
	local Int is fnGetChildEntry: 0;
	local Int is fnGetParentEntry: 0;
	local Int is fnBsdNameMatching: 0;
	local Int is fnGetMatchingService: 0;
	local Int is fnObjectGetClass: 0;

	local Int is fnCfStrCreate: 0;
	local Int is fnCfStrGetCStr: 0;
	local Int is fnCfStrTypeId: 0;
	local Int is fnCfNumTypeId: 0;
	local Int is fnCfDataTypeId: 0;
	local Int is fnCfDictTypeId: 0;
	local Int is fnCfGetTypeId: 0;
	local Int is fnCfNumGetValue: 0;
	local Int is fnCfDictGetValue: 0;
	local Int is fnCfDataBytePtr: 0;
	local Int is fnCfDataLength: 0;
	local Int is fnCfRelease: 0;

	local Int is CF_ENCODING_UTF8: 134217984;
	local Int is CF_NUMBER_SINT64: 4;

	## Lazily opens IOKit and CoreFoundation frameworks and resolves required symbols.
	Function of Boolean is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			hIoKit: DynLib:open(path: '/System/Library/Frameworks/IOKit.framework/IOKit');
			hCf: DynLib:open(path: '/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation');
			if { hIoKit != 0 && hCf != 0 } then {
				fnServiceMatching: DynLib:sym(handle: hIoKit, name: 'IOServiceMatching');
				fnGetMatchingServices: DynLib:sym(handle: hIoKit, name: 'IOServiceGetMatchingServices');
				fnIteratorNext: DynLib:sym(handle: hIoKit, name: 'IOIteratorNext');
				fnObjectRelease: DynLib:sym(handle: hIoKit, name: 'IOObjectRelease');
				fnCreateCfProperty: DynLib:sym(handle: hIoKit, name: 'IORegistryEntryCreateCFProperty');
				fnGetChildEntry: DynLib:sym(handle: hIoKit, name: 'IORegistryEntryGetChildEntry');
				fnGetParentEntry: DynLib:sym(handle: hIoKit, name: 'IORegistryEntryGetParentEntry');
				fnBsdNameMatching: DynLib:sym(handle: hIoKit, name: 'IOBSDNameMatching');
				fnGetMatchingService: DynLib:sym(handle: hIoKit, name: 'IOServiceGetMatchingService');
				fnObjectGetClass: DynLib:sym(handle: hIoKit, name: 'IOObjectGetClass');

				fnCfStrCreate: DynLib:sym(handle: hCf, name: 'CFStringCreateWithCString');
				fnCfStrGetCStr: DynLib:sym(handle: hCf, name: 'CFStringGetCString');
				fnCfStrTypeId: DynLib:sym(handle: hCf, name: 'CFStringGetTypeID');
				fnCfNumTypeId: DynLib:sym(handle: hCf, name: 'CFNumberGetTypeID');
				fnCfDataTypeId: DynLib:sym(handle: hCf, name: 'CFDataGetTypeID');
				fnCfDictTypeId: DynLib:sym(handle: hCf, name: 'CFDictionaryGetTypeID');
				fnCfGetTypeId: DynLib:sym(handle: hCf, name: 'CFGetTypeID');
				fnCfNumGetValue: DynLib:sym(handle: hCf, name: 'CFNumberGetValue');
				fnCfDictGetValue: DynLib:sym(handle: hCf, name: 'CFDictionaryGetValue');
				fnCfDataBytePtr: DynLib:sym(handle: hCf, name: 'CFDataGetBytePtr');
				fnCfDataLength: DynLib:sym(handle: hCf, name: 'CFDataGetLength');
				fnCfRelease: DynLib:sym(handle: hCf, name: 'CFRelease');

				ok: fnServiceMatching != 0 &&
					fnGetMatchingServices != 0 &&
					fnIteratorNext != 0 &&
					fnObjectRelease != 0 &&
					fnCreateCfProperty != 0 &&
					fnCfStrCreate != 0 &&
					fnCfStrGetCStr != 0 &&
					fnCfGetTypeId != 0 &&
					fnCfRelease != 0;
			}
			loaded: true;
		}
		local Boolean is ready: ok;
		initLock:unlock();
		return ready;
	}

	## Resolves symbol [name] from the cached `IOKit` framework handle, or `0`.
	Function of Int is symIo(String is name){
		if { !ensureLoaded() || hIoKit == 0 } then { return 0; }
		return DynLib:sym(handle: hIoKit, name: name);
	}

	## Resolves symbol [name] from the cached `CoreFoundation` framework handle, or `0`.
	Function of Int is symCf(String is name){
		if { !ensureLoaded() || hCf == 0 } then { return 0; }
		return DynLib:sym(handle: hCf, name: name);
	}

	## Creates a CoreFoundation UTF-8 string for [text] (caller must call [release]).
	Function of Int is cfStr(String is text){
		if { fnCfStrCreate == 0 } then { return 0; }
		local Int is c: CStructBuf:allocCStr(s: text);
		if { c == 0 } then { return 0; }
		local Int is ref: DynLib:callPtr(fnCfStrCreate, 0 as RawPtr, c as RawPtr, CF_ENCODING_UTF8) as Int;
		Mem:free(ptr: c);
		return ref;
	}

	## Releases a CoreFoundation object pointer when non-zero.
	Function is release(Int is ref){
		if { ref != 0 && fnCfRelease != 0 } then {
			DynLib:callVoid(fnCfRelease, ref as RawPtr);
		}
	}

	## Releases an IOKit object handle when non-zero.
	Function is releaseObj(Int is obj){
		if { obj != 0 && fnObjectRelease != 0 } then {
			DynLib:callI32(fnObjectRelease, obj);
		}
	}

	## Returns an IOKit iterator for all services matching [className], or `0` on failure.
	Function of Int is matchingServices(String is className){
		if { !ensureLoaded() } then { return 0; }
		local Int is c: CStructBuf:allocCStr(s: className);
		if { c == 0 } then { return 0; }
		local Int is match: DynLib:callPtr(fnServiceMatching, c as RawPtr) as Int;
		Mem:free(ptr: c);
		if { match == 0 } then { return 0; }
		local CStructBuf is itBox: (bytes: 8);
		local Int is it: 0;
		if { itBox:addr() != 0 } then {
			local Int is kr: DynLib:callI32(fnGetMatchingServices, 0, match as RawPtr, itBox:addr() as RawPtr);
			if { kr == 0 } then {
				it: itBox:getU32(offset: 0);
			}
		} else {
			release(ref: match);
		}
		itBox:free();
		return it;
	}

	## Advances an IOKit service iterator, returning `0` when exhausted.
	Function of Int is next(Int is iterator){
		if { iterator == 0 || fnIteratorNext == 0 } then { return 0; }
		return DynLib:callU32(fnIteratorNext, iterator);
	}

	## Returns the first child entry of [entry] in the `IOService` plane, or `0`.
	Function of Int is firstChild(Int is entry){
		if { entry == 0 || fnGetChildEntry == 0 } then { return 0; }
		local Int is plane: CStructBuf:allocCStr(s: 'IOService');
		if { plane == 0 } then { return 0; }
		local CStructBuf is childBox: (bytes: 8);
		local Int is child: 0;
		if { childBox:addr() != 0 } then {
			local Int is kr: DynLib:callI32(fnGetChildEntry, entry, plane as RawPtr, childBox:addr() as RawPtr);
			if { kr == 0 } then {
				child: childBox:getU32(offset: 0);
			}
		}
		childBox:free();
		Mem:free(ptr: plane);
		return child;
	}

	## Returns the first parent entry of [entry] in the `IOService` plane, or `0`.
	Function of Int is firstParent(Int is entry){
		if { entry == 0 || fnGetParentEntry == 0 } then { return 0; }
		local Int is plane: CStructBuf:allocCStr(s: 'IOService');
		if { plane == 0 } then { return 0; }
		local CStructBuf is parBox: (bytes: 8);
		local Int is par: 0;
		if { parBox:addr() != 0 } then {
			local Int is kr: DynLib:callI32(fnGetParentEntry, entry, plane as RawPtr, parBox:addr() as RawPtr);
			if { kr == 0 } then {
				par: parBox:getU32(offset: 0);
			}
		}
		parBox:free();
		Mem:free(ptr: plane);
		return par;
	}

	## Returns the single IOKit service matching BSD device name [bsdName] (e.g. `disk3s1`), or `0`.
	Function of Int is serviceForBsdName(String is bsdName){
		if { bsdName == '' || !ensureLoaded() || fnBsdNameMatching == 0 || fnGetMatchingService == 0 } then { return 0; }
		local Int is c: CStructBuf:allocCStr(s: bsdName);
		if { c == 0 } then { return 0; }
		local Int is match: DynLib:callPtr(fnBsdNameMatching, 0, 0, c as RawPtr) as Int;
		Mem:free(ptr: c);
		if { match == 0 } then { return 0; }
		return DynLib:callU32(fnGetMatchingService, 0, match as RawPtr);
	}

	## Returns the IOKit class name of [obj], or `''` if unavailable.
	Function of String is classNameOf(Int is obj){
		if { obj == 0 || fnObjectGetClass == 0 } then { return ''; }
		local Int is buf: Mem:alloc(bytes: 128);
		if { buf == 0 } then { return ''; }
		local Int is kr: DynLib:callI32(fnObjectGetClass, obj, buf as RawPtr);
		local String is out: '';
		if { kr == 0 } then {
			local Int is len: Mem:cstrLen(cstrAddr: buf);
			if { len > 0 } then {
				out: Mem:strFromBytes(srcAddr: buf, len: len);
			}
		}
		Mem:free(ptr: buf);
		return out;
	}

	## Reads a raw CFData property named [key] from [entry] as a [String] byte buffer (or `''`).
	Function of String is readDataProperty(Int is entry, String is key){
		if { entry == 0 || fnCfDataTypeId == 0 || fnCfDataBytePtr == 0 || fnCfDataLength == 0 } then { return ''; }
		local Int is ref: createProperty(entry: entry, key: key);
		if { ref == 0 } then { return ''; }
		local String is out: '';
		if { DynLib:callI64(fnCfGetTypeId, ref as RawPtr) == DynLib:callI64(fnCfDataTypeId) } then {
			local Int is p: DynLib:callPtr(fnCfDataBytePtr, ref as RawPtr) as Int;
			local Int is n: DynLib:callI64(fnCfDataLength, ref as RawPtr);
			if { p != 0 && n > 0 } then {
				out: Mem:strFromBytes(srcAddr: p, len: n);
			}
		}
		release(ref: ref);
		return out;
	}

	## Reads a CF property named [key] from an IOKit registry [entry] (caller must call [release]).
	Function of Int is createProperty(Int is entry, String is key){
		if { entry == 0 || fnCreateCfProperty == 0 } then { return 0; }
		local Int is kRef: cfStr(text: key);
		if { kRef == 0 } then { return 0; }
		local Int is val: DynLib:callPtr(fnCreateCfProperty, entry, kRef as RawPtr, 0 as RawPtr, 0) as Int;
		release(ref: kRef);
		return val;
	}

	## Looks up [key] inside a CFDictionary [dict] without retaining the result.
	Function of Int is dictValue(Int is dict, String is key){
		if { dict == 0 || fnCfGetTypeId == 0 || fnCfDictGetValue == 0 || fnCfDictTypeId == 0 } then { return 0; }
		local Int is tid: DynLib:callI64(fnCfGetTypeId, dict as RawPtr);
		local Int is dTid: DynLib:callI64(fnCfDictTypeId);
		if { tid != dTid } then { return 0; }
		local Int is kRef: cfStr(text: key);
		if { kRef == 0 } then { return 0; }
		local Int is val: DynLib:callPtr(fnCfDictGetValue, dict as RawPtr, kRef as RawPtr) as Int;
		release(ref: kRef);
		return val;
	}

	## Extracts a 64-bit signed integer from a CFNumber [ref], returning [fallback] if absent/invalid.
	Function of Int is asInt(Int is ref, Int is fallback){
		if { ref == 0 || fnCfGetTypeId == 0 || fnCfNumGetValue == 0 || fnCfNumTypeId == 0 } then { return fallback; }
		local Int is tid: DynLib:callI64(fnCfGetTypeId, ref as RawPtr);
		local Int is nTid: DynLib:callI64(fnCfNumTypeId);
		if { tid != nTid } then { return fallback; }
		local CStructBuf is box: (bytes: 8);
		local Int is out: fallback;
		if { box:addr() != 0 } then {
			local Int is got: DynLib:callU8(fnCfNumGetValue, ref as RawPtr, CF_NUMBER_SINT64, box:addr() as RawPtr);
			if { got != 0 } then {
				out: box:getI64(offset: 0);
			}
		}
		box:free();
		return out;
	}

	## Extracts a UTF-8 string from a CFString or CFData [ref], returning `''` if absent/invalid.
	Function of String is asString(Int is ref){
		if { ref == 0 || !ensureLoaded() || fnCfGetTypeId == 0 } then { return ''; }
		local Int is tid: DynLib:callI64(fnCfGetTypeId, ref as RawPtr);
		if { fnCfStrTypeId != 0 && tid == DynLib:callI64(fnCfStrTypeId) } then {
			local Int is cap: 256;
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf == 0 } then { return ''; }
			local Int is got: DynLib:callU8(fnCfStrGetCStr, ref as RawPtr, buf as RawPtr, cap, CF_ENCODING_UTF8);
			local String is out: '';
			if { got != 0 } then {
				local Int is len: Mem:cstrLen(cstrAddr: buf);
				if { len > 0 } then {
					out: Mem:strFromBytes(srcAddr: buf, len: len);
				}
			}
			Mem:free(ptr: buf);
			return out;
		}
		if { fnCfDataTypeId != 0 && fnCfDataBytePtr != 0 && fnCfDataLength != 0 && tid == DynLib:callI64(fnCfDataTypeId) } then {
			local Int is p: DynLib:callPtr(fnCfDataBytePtr, ref as RawPtr) as Int;
			local Int is n: DynLib:callI64(fnCfDataLength, ref as RawPtr);
			if { p != 0 && n > 0 } then {
				while { n > 0 && Mem:loadByte(ptr: p, byteOffset: n - 1) == 0 } {
					n--;
				}
				if { n > 0 } then {
					return Mem:strFromBytes(srcAddr: p, len: n);
				}
			}
		}
		return '';
	}
}
