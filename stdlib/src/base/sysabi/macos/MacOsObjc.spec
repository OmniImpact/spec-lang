#! Package base:sysabi:macos
#! Objective-C runtime (`libobjc.A.dylib`), AppKit, QuartzCore, and CoreGraphics FFI helpers for [MacOsWindowAbi].

Class is MacOsObjc{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'macos', [MacOsLibSystem, MacOsWindowCallbacks, MacOsWindowLayout]]
	];

	Int is libObjc: 0;
	Int is libAppKit: 0;
	Int is libQuartz: 0;
	Int is libCg: 0;
	Int is libCf: 0;
	Boolean is fiberReady: false;

	Int is fnGetClass: 0;
	Int is fnSelReg: 0;
	Int is fnMsgSend: 0;
	Int is fnAllocClassPair: 0;
	Int is fnAddMethod: 0;
	Int is fnRegClassPair: 0;
	Int is fnPoolPush: 0;
	Int is fnPoolPop: 0;

	Int is fnCgCsRgb: 0;
	Int is fnCgCsRel: 0;
	Int is fnCgDpCreate: 0;
	Int is fnCgDpRel: 0;
	Int is fnCgImgCreate: 0;
	Int is fnCgImgRel: 0;

	Int is nsApp: 0;
	Int is defaultMode: 0;
	Int is pbStringType: 0;
	Int is gravityTopLeft: 0;
	Int is filenamesPboardType: 0;
	Boolean is ready: false;

	local Function of Int is cstrOf(String is s){
		local Int is a: Mem:objToAddr(obj: s);
		return if({ a != 0 }, { Mem:loadI64(ptr: a, byteOffset: 0) }, { 0 });
	}

	## Lazily loads macOS frameworks, initializes `NSApplication`, and populates [MacOsWindowCallbacks].
	Function of Boolean is ensureInit(){
		if { ready } then { return true; }
		libObjc: DynLib:open(path: '/usr/lib/libobjc.A.dylib');
		libAppKit: DynLib:open(path: '/System/Library/Frameworks/AppKit.framework/AppKit');
		libQuartz: DynLib:open(path: '/System/Library/Frameworks/QuartzCore.framework/QuartzCore');
		libCg: DynLib:open(path: '/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics');
		if { libObjc == 0 || libAppKit == 0 || libQuartz == 0 || libCg == 0 } then { return false; }

		fnGetClass: DynLib:sym(handle: libObjc, name: 'objc_getClass');
		fnSelReg: DynLib:sym(handle: libObjc, name: 'sel_registerName');
		fnMsgSend: DynLib:sym(handle: libObjc, name: 'objc_msgSend');
		fnAllocClassPair: DynLib:sym(handle: libObjc, name: 'objc_allocateClassPair');
		fnAddMethod: DynLib:sym(handle: libObjc, name: 'class_addMethod');
		fnRegClassPair: DynLib:sym(handle: libObjc, name: 'objc_registerClassPair');
		fnPoolPush: DynLib:sym(handle: libObjc, name: 'objc_autoreleasePoolPush');
		fnPoolPop: DynLib:sym(handle: libObjc, name: 'objc_autoreleasePoolPop');
		if { fnGetClass == 0 || fnSelReg == 0 || fnMsgSend == 0 } then { return false; }

		fnCgCsRgb: DynLib:sym(handle: libCg, name: 'CGColorSpaceCreateDeviceRGB');
		fnCgCsRel: DynLib:sym(handle: libCg, name: 'CGColorSpaceRelease');
		fnCgDpCreate: DynLib:sym(handle: libCg, name: 'CGDataProviderCreateWithData');
		fnCgDpRel: DynLib:sym(handle: libCg, name: 'CGDataProviderRelease');
		fnCgImgCreate: DynLib:sym(handle: libCg, name: 'CGImageCreate');
		fnCgImgRel: DynLib:sym(handle: libCg, name: 'CGImageRelease');

		local Int is clsApp: cls(name: 'NSApplication');
		if { clsApp == 0 } then { return false; }
		nsApp: m0(obj: clsApp, name: 'sharedApplication');
		m1I64(obj: nsApp, name: 'setActivationPolicy:', arg: 0);
		m0(obj: nsApp, name: 'finishLaunching');
		m1Bool(obj: nsApp, name: 'activateIgnoringOtherApps:', arg: 1);

		defaultMode: nsStr(s: 'kCFRunLoopDefaultMode');
		m0(obj: defaultMode, name: 'retain');
		pbStringType: nsStr(s: 'public.utf8-plain-text');
		m0(obj: pbStringType, name: 'retain');
		gravityTopLeft: nsStr(s: 'topLeft');
		m0(obj: gravityTopLeft, name: 'retain');
		filenamesPboardType: nsStr(s: 'NSFilenamesPboardType');
		m0(obj: filenamesPboardType, name: 'retain');

		local Int is cbSt: MacOsWindowCallbacks:stateBuf;
		if { cbSt != 0 } then {
			Mem:storeI64(ptr: cbSt, byteOffset: 0, val: fnMsgSend);
			Mem:storeI64(ptr: cbSt, byteOffset: 8, val: sel(name: 'tag'));
			Mem:storeI64(ptr: cbSt, byteOffset: 16, val: sel(name: 'window'));
			Mem:storeI64(ptr: cbSt, byteOffset: 24, val: sel(name: 'draggingPasteboard'));
			Mem:storeI64(ptr: cbSt, byteOffset: 32, val: sel(name: 'propertyListForType:'));
			Mem:storeI64(ptr: cbSt, byteOffset: 40, val: sel(name: 'count'));
			Mem:storeI64(ptr: cbSt, byteOffset: 48, val: sel(name: 'objectAtIndex:'));
			Mem:storeI64(ptr: cbSt, byteOffset: 56, val: sel(name: 'UTF8String'));
			Mem:storeI64(ptr: cbSt, byteOffset: 64, val: filenamesPboardType);
			Mem:storeI64(ptr: cbSt, byteOffset: 120, val: sel(name: 'sendEvent:'));
			Mem:storeI64(ptr: cbSt, byteOffset: 128, val: sel(name: 'inLiveResize'));
			Mem:storeI64(ptr: cbSt, byteOffset: 136, val: nsApp);
			initLiveResizeFiber(cbSt: cbSt);
		}
		ready: true;
		return true;
	}

	local Function is initLiveResizeFiber(Int is cbSt){
		libCf: DynLib:open(path: '/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation');
		if { libCf == 0 } then { return; }
		local Int is fnRlMain: DynLib:sym(handle: libCf, name: 'CFRunLoopGetMain');
		local Int is fnObsCreate: DynLib:sym(handle: libCf, name: 'CFRunLoopObserverCreate');
		local Int is fnRlAddObs: DynLib:sym(handle: libCf, name: 'CFRunLoopAddObserver');
		local Int is pCommon: DynLib:sym(handle: libCf, name: 'kCFRunLoopCommonModes');
		local Int is fnGetCtx: MacOsLibSystem:shared:sym(name: MacOsWindowLayout:SYM_GETCONTEXT);
		local Int is fnMakeCtx: MacOsLibSystem:shared:sym(name: MacOsWindowLayout:SYM_MAKECONTEXT);
		local Int is fnSwapCtx: MacOsLibSystem:shared:sym(name: MacOsWindowLayout:SYM_SWAPCONTEXT);
		if { fnRlMain == 0 || fnObsCreate == 0 || fnRlAddObs == 0 || pCommon == 0 } then { return; }
		if { fnGetCtx == 0 || fnMakeCtx == 0 || fnSwapCtx == 0 } then { return; }
		local Int is commonModes: Mem:loadI64(ptr: pCommon, byteOffset: 0);
		if { commonModes == 0 } then { return; }
		local Int is mainCtx: Mem:alloc(bytes: MacOsWindowLayout:SIZE_UCONTEXT_T);
		local Int is evCtx: Mem:alloc(bytes: MacOsWindowLayout:SIZE_UCONTEXT_T);
		local Int is stackSz: 2097152;
		local Int is evStack: Mem:alloc(bytes: stackSz);
		if { mainCtx == 0 || evCtx == 0 || evStack == 0 } then {
			if { mainCtx != 0 } then { Mem:free(ptr: mainCtx); }
			if { evCtx != 0 } then { Mem:free(ptr: evCtx); }
			if { evStack != 0 } then { Mem:free(ptr: evStack); }
			return;
		}
		Mem:set(dst: mainCtx, byteVal: 0, bytes: MacOsWindowLayout:SIZE_UCONTEXT_T);
		Mem:set(dst: evCtx, byteVal: 0, bytes: MacOsWindowLayout:SIZE_UCONTEXT_T);
		DynLib:callI32(fnGetCtx, evCtx as RawPtr);
		Mem:storeI64(ptr: evCtx, byteOffset: MacOsWindowLayout:OFF_UCONTEXT_T_UC_STACK_SS_SP, val: evStack);
		Mem:storeI64(ptr: evCtx, byteOffset: MacOsWindowLayout:OFF_UCONTEXT_T_UC_STACK_SS_SIZE, val: stackSz);
		Mem:storeI64(ptr: evCtx, byteOffset: MacOsWindowLayout:OFF_UCONTEXT_T_UC_LINK, val: mainCtx);
		local RawPtr is fiberCb: MacOsWindowCallbacks:sendEventFiberProc;
		DynLib:callVoid(fnMakeCtx, evCtx as RawPtr, fiberCb, 0);
		Mem:storeI64(ptr: cbSt, byteOffset: 144, val: fnSwapCtx);
		Mem:storeI64(ptr: cbSt, byteOffset: 152, val: mainCtx);
		Mem:storeI64(ptr: cbSt, byteOffset: 160, val: evCtx);
		local Int is rl: DynLib:callPtr(fnRlMain) as Int;
		local RawPtr is obsCb: MacOsWindowCallbacks:runloopObserverCb;
		local Int is obs: DynLib:callPtr(fnObsCreate, 0 as RawPtr, 32, 1, 0, obsCb, 0 as RawPtr) as Int;
		if { rl != 0 && obs != 0 } then {
			DynLib:callVoid(fnRlAddObs, rl as RawPtr, obs as RawPtr, commonModes as RawPtr);
			fiberReady: true;
		}
	}

	Function of Int is cls(String is name){
		if { fnGetClass == 0 } then { return 0; }
		return DynLib:callPtr(fnGetClass, cstrOf(s: name) as RawPtr) as Int;
	}

	Function of Int is sel(String is name){
		if { fnSelReg == 0 } then { return 0; }
		return DynLib:callPtr(fnSelReg, cstrOf(s: name) as RawPtr) as Int;
	}

	Function of Int is nsStr(String is s){
		return nsStrFromCstr(cstr: cstrOf(s: s));
	}

	Function of Int is nsStrFromCstr(Int is cstr){
		local Int is c: cls(name: 'NSString');
		if { c == 0 || cstr == 0 } then { return 0; }
		return DynLib:callPtr(fnMsgSend, c as RawPtr, sel(name: 'stringWithUTF8String:') as RawPtr, cstr as RawPtr) as Int;
	}

	Function of Int is m0(Int is obj, String is name){
		if { obj == 0 } then { return 0; }
		return DynLib:callPtr(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr) as Int;
	}

	Function of Int is m0I64(Int is obj, String is name){
		if { obj == 0 } then { return 0; }
		return DynLib:callI64(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr);
	}

	Function of Float is m0F64(Int is obj, String is name){
		if { obj == 0 } then { return 0.0; }
		return DynLib:callF64(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr);
	}

	Function of Boolean is m0Bool(Int is obj, String is name){
		if { obj == 0 } then { return false; }
		return DynLib:callI8(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr) != 0;
	}

	Function of Int is m1Ptr(Int is obj, String is name, Int is arg){
		if { obj == 0 } then { return 0; }
		return DynLib:callPtr(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, arg as RawPtr) as Int;
	}

	Function of Int is m1I64(Int is obj, String is name, Int is arg){
		if { obj == 0 } then { return 0; }
		return DynLib:callPtr(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, arg) as Int;
	}

	Function is m1Bool(Int is obj, String is name, Int is arg){
		if { obj == 0 } then { return; }
		DynLib:callVoid(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, arg);
	}

	Function of Int is m1F64Ptr(Int is obj, String is name, Float is arg){
		if { obj == 0 } then { return 0; }
		return DynLib:callPtr(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, arg) as Int;
	}

	Function is m1F64Void(Int is obj, String is name, Float is arg){
		if { obj == 0 } then { return; }
		DynLib:callVoid(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, arg);
	}

	## Calls a 0-arg selector returning `CGPoint` or `CGSize` (`f64,f64`) into [out16].
	Function is m0PairF64(Int is obj, String is name, Int is out16){
		if { obj == 0 || out16 == 0 } then { return; }
		DynLib:callStruct(fnMsgSend, out16, 'f64,f64', obj as RawPtr, sel(name: name) as RawPtr);
	}

	## Calls a 0-arg selector returning `CGRect` (`f64,f64,f64,f64`) into [out32].
	Function is m0RectF64(Int is obj, String is name, Int is out32){
		if { obj == 0 || out32 == 0 } then { return; }
		DynLib:callStruct(fnMsgSend, out32, 'f64,f64,f64,f64', obj as RawPtr, sel(name: name) as RawPtr);
	}

	## Calls a 1-arg selector taking `CGSize` (`f64,f64`) by value.
	Function is m1SizeVoid(Int is obj, String is name, Float is w, Float is h){
		if { obj == 0 } then { return; }
		local Int is szBuf: Mem:alloc(bytes: 16);
		if { szBuf == 0 } then { return; }
		Mem:storeF64(ptr: szBuf, byteOffset: 0, val: w);
		Mem:storeF64(ptr: szBuf, byteOffset: 8, val: h);
		DynLib:callVoid(fnMsgSend, obj as RawPtr, sel(name: name) as RawPtr, DynLib:structVal(ptr: szBuf, layout: 'f64,f64'));
		Mem:free(ptr: szBuf);
	}

	## Creates a `CGImageRef` from ARGB8888 pixels at [pixelsAddr] (`bitmapInfo`: 8194=AlphaFirst, 8198=NoneSkipFirst, 8194=PremulFirst).
	Function of Int is createCgImageFromArgb(Int is pixelsAddr, Int is width, Int is height, Int is bitmapInfo, Boolean is interp){
		if { pixelsAddr == 0 || width <= 0 || height <= 0 } then { return 0; }
		if { fnCgCsRgb == 0 || fnCgDpCreate == 0 || fnCgImgCreate == 0 } then { return 0; }
		local Int is byteLen: width * height * 4;
		local Int is copy: Mem:alloc(bytes: byteLen);
		if { copy == 0 } then { return 0; }
		Mem:copy(dst: copy, src: pixelsAddr, bytes: byteLen);
		local Int is cs: DynLib:callPtr(fnCgCsRgb) as Int;
		local RawPtr is freeCb: MacOsWindowCallbacks:freePixelsCb;
		local Int is dp: DynLib:callPtr(fnCgDpCreate, 0 as RawPtr, copy as RawPtr, byteLen, freeCb) as Int;
		if { dp == 0 } then {
			Mem:free(ptr: copy);
			if { cs != 0 && fnCgCsRel != 0 } then { DynLib:callVoid(fnCgCsRel, cs as RawPtr); }
			return 0;
		}
		local Int is img: DynLib:callPtr(
			fnCgImgCreate, width, height, 8, 32, width * 4,
			cs as RawPtr, bitmapInfo, dp as RawPtr, 0 as RawPtr, if({ interp }, { 1 }, { 0 }), 0
		) as Int;
		if { fnCgDpRel != 0 } then { DynLib:callVoid(fnCgDpRel, dp as RawPtr); }
		if { cs != 0 && fnCgCsRel != 0 } then { DynLib:callVoid(fnCgCsRel, cs as RawPtr); }
		return img;
	}

	## Releases a `CGImageRef`.
	Function is releaseCgImage(Int is img){
		if { img != 0 && fnCgImgRel != 0 } then {
			DynLib:callVoid(fnCgImgRel, img as RawPtr);
		}
	}

	## Pushes a new Objective-C autorelease pool and returns its opaque token.
	Function of Int is pushAutoreleasePool(){
		if { fnPoolPush == 0 } then { return 0; }
		return DynLib:callPtr(fnPoolPush) as Int;
	}

	## Drains and pops an Objective-C autorelease pool previously pushed by [pushAutoreleasePool].
	Function is popAutoreleasePool(Int is pool){
		if { pool != 0 && fnPoolPop != 0 } then {
			DynLib:callVoid(fnPoolPop, pool as RawPtr);
		}
	}

	## Creates an `NSImage` (caller owns +1 retain) from ARGB8888 pixels at [pixelsAddr].
	Function of Int is createNsImageFromArgb(Int is pixelsAddr, Int is width, Int is height, Float is ptW, Float is ptH){
		# kCGBitmapByteOrder32Little (8192) | kCGImageAlphaPremultipliedFirst (2) = 8194
		local Int is img: createCgImageFromArgb(pixelsAddr: pixelsAddr, width: width, height: height, bitmapInfo: 8194, interp: true);
		if { img == 0 } then { return 0; }
		local Int is clsImg: cls(name: 'NSImage');
		local Int is nsimg: 0;
		if { clsImg != 0 } then {
			local Int is allocImg: m0(obj: clsImg, name: 'alloc');
			local Int is szBuf: Mem:alloc(bytes: 16);
			if { allocImg != 0 && szBuf != 0 } then {
				Mem:storeF64(ptr: szBuf, byteOffset: 0, val: ptW);
				Mem:storeF64(ptr: szBuf, byteOffset: 8, val: ptH);
				nsimg: DynLib:callPtr(
					fnMsgSend, allocImg as RawPtr, sel(name: 'initWithCGImage:size:') as RawPtr,
					img as RawPtr, DynLib:structVal(ptr: szBuf, layout: 'f64,f64')
				) as Int;
			}
			if { szBuf != 0 } then { Mem:free(ptr: szBuf); }
		}
		releaseCgImage(img: img);
		return nsimg;
	}
}
