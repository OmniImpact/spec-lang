#! Package base:sysabi:macos
#! Native macOS top-level `NSMenu` bar builder and action queue helper for [MacOsWindowAbi].

Class is MacOsWindowMenu{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'macos', [MacOsObjc, MacOsWindowCallbacks]]
	];

	Int is menuTarget: 0;
	Int is mainMenu: 0;
	Array of Int is menuHandles: Array();
	Array of Int is menuItems: Array();

	local Function of Int is cstrOf(String is s){
		local Int is a: Mem:objToAddr(obj: s);
		return if({ a != 0 }, { Mem:loadI64(ptr: a, byteOffset: 0) }, { 0 });
	}

	local Function is ensureMenuTarget(MacOsObjc is objc){
		if { menuTarget != 0 } then { return; }
		if { !objc:ensureInit() } then { return; }
		local Int is existing: objc:cls(name: 'SpecMacMenuTarget');
		if { existing == 0 && objc:fnAllocClassPair != 0 && objc:fnAddMethod != 0 && objc:fnRegClassPair != 0 } then {
			local Int is clsObj: objc:cls(name: 'NSObject');
			if { clsObj != 0 } then {
				local Int is cls: DynLib:callPtr(
					objc:fnAllocClassPair, clsObj as RawPtr, cstrOf(s: 'SpecMacMenuTarget') as RawPtr, 0
				) as Int;
				if { cls != 0 } then {
					local RawPtr is imp: MacOsWindowCallbacks:menuActionCb;
					DynLib:callI8(
						objc:fnAddMethod, cls as RawPtr, objc:sel(name: 'onMenuItem:') as RawPtr,
						imp, cstrOf(s: 'v@:@') as RawPtr
					);
					DynLib:callVoid(objc:fnRegClassPair, cls as RawPtr);
					existing: cls;
				}
			}
		}
		if { existing != 0 } then {
			menuTarget: objc:m0(obj: objc:m0(obj: existing, name: 'alloc'), name: 'init');
		}
	}

	local Function of Int is allocMenuItem(MacOsObjc is objc, Int is nsTitle, Int is actionSel, Int is nsKeyEquiv){
		local Int is clsMi: objc:cls(name: 'NSMenuItem');
		if { clsMi == 0 } then { return 0; }
		local Int is mi: objc:m0(obj: clsMi, name: 'alloc');
		return DynLib:callPtr(
			objc:fnMsgSend, mi as RawPtr, objc:sel(name: 'initWithTitle:action:keyEquivalent:') as RawPtr,
			nsTitle as RawPtr, actionSel as RawPtr, nsKeyEquiv as RawPtr
		) as Int;
	}

	local Function is ensureMenuItemSlot(Int is uid){
		while { menuItems:length() <= uid } {
			menuItems:add(item: 0);
		}
	}

	Function of Int is begin(MacOsObjc is objc, Int is appTitleCstr){
		ensureMenuTarget(objc: objc);
		if { objc:nsApp == 0 } then { return 0; }
		if { mainMenu != 0 } then {
			objc:m0(obj: mainMenu, name: 'release');
			mainMenu: 0;
		}
		menuHandles: Array();
		menuItems: Array();

		local Int is clsMenu: objc:cls(name: 'NSMenu');
		if { clsMenu == 0 } then { return 0; }
		local Int is empty: objc:nsStr(s: '');
		mainMenu: objc:m1Ptr(obj: objc:m0(obj: clsMenu, name: 'alloc'), name: 'initWithTitle:', arg: empty);
		objc:m1Bool(obj: mainMenu, name: 'setAutoenablesItems:', arg: 0);

		local String is appT: if({ appTitleCstr != 0 && Mem:loadByte(ptr: appTitleCstr, byteOffset: 0) != 0 }, {
			Mem:strFromBytes(srcAddr: appTitleCstr, len: Mem:cstrLen(cstrAddr: appTitleCstr))
		}, {
			'App'
		});
		local Int is nsAppT: objc:nsStr(s: appT);
		local Int is appMi: allocMenuItem(objc: objc, nsTitle: empty, actionSel: 0, nsKeyEquiv: empty);
		local Int is appSub: objc:m1Ptr(obj: objc:m0(obj: clsMenu, name: 'alloc'), name: 'initWithTitle:', arg: nsAppT);
		objc:m1Bool(obj: appSub, name: 'setAutoenablesItems:', arg: 0);

		local Int is nsQuit: objc:nsStr(s: "Quit {{appT}}");
		local Int is nsQ: objc:nsStr(s: 'q');
		local Int is quitMi: allocMenuItem(
			objc: objc, nsTitle: nsQuit, actionSel: objc:sel(name: 'onMenuItem:'), nsKeyEquiv: nsQ
		);
		if { menuTarget != 0 } then { objc:m1Ptr(obj: quitMi, name: 'setTarget:', arg: menuTarget); }
		objc:m1I64(obj: quitMi, name: 'setTag:', arg: -1);
		objc:m1Ptr(obj: appSub, name: 'addItem:', arg: quitMi);
		objc:m0(obj: quitMi, name: 'release');

		objc:m1Ptr(obj: appMi, name: 'setSubmenu:', arg: appSub);
		objc:m0(obj: appSub, name: 'release');
		objc:m1Ptr(obj: mainMenu, name: 'addItem:', arg: appMi);
		objc:m0(obj: appMi, name: 'release');
		return 1;
	}

	Function of Int is addMenu(MacOsObjc is objc, Int is titleCstr){
		if { mainMenu == 0 || menuHandles:length() >= 128 } then { return 0; }
		local Int is clsMenu: objc:cls(name: 'NSMenu');
		local Int is nsT: if({ titleCstr != 0 }, { objc:nsStrFromCstr(cstr: titleCstr) }, { objc:nsStr(s: '') });
		local Int is empty: objc:nsStr(s: '');
		local Int is topMi: allocMenuItem(objc: objc, nsTitle: nsT, actionSel: 0, nsKeyEquiv: empty);
		local Int is sub: objc:m1Ptr(obj: objc:m0(obj: clsMenu, name: 'alloc'), name: 'initWithTitle:', arg: nsT);
		objc:m1Bool(obj: sub, name: 'setAutoenablesItems:', arg: 0);
		objc:m1Ptr(obj: topMi, name: 'setSubmenu:', arg: sub);
		objc:m1Ptr(obj: mainMenu, name: 'addItem:', arg: topMi);
		objc:m0(obj: topMi, name: 'release');
		menuHandles:add(item: sub);
		objc:m0(obj: sub, name: 'release');
		return menuHandles:length();
	}

	Function of Int is addItem(
		MacOsObjc is objc,
		Int is parentMenuHandle,
		Int is itemUid,
		Int is labelCstr,
		Int is kind,
		Int is checked,
		Int is enabled,
		Int is iconPixelsAddr,
		Int is iconW,
		Int is iconH,
		Int is hasSubmenu
	){
		if { mainMenu == 0 || parentMenuHandle <= 0 || parentMenuHandle > menuHandles:length() } then { return 0; }
		local Int is parent: menuHandles:get(index: parentMenuHandle - 1, default: 0);
		if { parent == 0 } then { return 0; }
		if { kind == 3 } then {
			local Int is sep: objc:m0(obj: objc:cls(name: 'NSMenuItem'), name: 'separatorItem');
			if { sep != 0 } then { objc:m1Ptr(obj: parent, name: 'addItem:', arg: sep); }
			return 0;
		}
		local Int is nsLbl: if({ labelCstr != 0 }, { objc:nsStrFromCstr(cstr: labelCstr) }, { objc:nsStr(s: '') });
		local Int is empty: objc:nsStr(s: '');
		local Int is actSel: if({ hasSubmenu != 0 }, { 0 }, { objc:sel(name: 'onMenuItem:') });
		local Int is mi: allocMenuItem(objc: objc, nsTitle: nsLbl, actionSel: actSel, nsKeyEquiv: empty);
		if { hasSubmenu == 0 && menuTarget != 0 } then {
			objc:m1Ptr(obj: mi, name: 'setTarget:', arg: menuTarget);
		}
		objc:m1I64(obj: mi, name: 'setTag:', arg: itemUid);
		objc:m1Bool(obj: mi, name: 'setEnabled:', arg: if({ enabled != 0 }, { 1 }, { 0 }));
		objc:m1I64(obj: mi, name: 'setState:', arg: if({ checked != 0 }, { 1 }, { 0 }));
		if { iconPixelsAddr != 0 && iconW > 0 && iconH > 0 } then {
			local Int is nsimg: objc:createNsImageFromArgb(
				pixelsAddr: iconPixelsAddr, width: iconW, height: iconH, ptW: 16.0, ptH: 16.0
			);
			if { nsimg != 0 } then {
				objc:m1Ptr(obj: mi, name: 'setImage:', arg: nsimg);
				objc:m0(obj: nsimg, name: 'release');
			}
		}
		local Int is subHandle: 0;
		if { hasSubmenu != 0 && menuHandles:length() < 128 } then {
			local Int is sub: objc:m1Ptr(obj: objc:m0(obj: objc:cls(name: 'NSMenu'), name: 'alloc'), name: 'initWithTitle:', arg: nsLbl);
			objc:m1Bool(obj: sub, name: 'setAutoenablesItems:', arg: 0);
			objc:m1Ptr(obj: mi, name: 'setSubmenu:', arg: sub);
			menuHandles:add(item: sub);
			objc:m0(obj: sub, name: 'release');
			subHandle: menuHandles:length();
		}
		objc:m1Ptr(obj: parent, name: 'addItem:', arg: mi);
		if { itemUid > 0 && itemUid < 512 } then {
			ensureMenuItemSlot(uid: itemUid);
			menuItems:set(index: itemUid, item: mi);
		}
		objc:m0(obj: mi, name: 'release');
		return subHandle;
	}

	Function of Int is updateItem(MacOsObjc is objc, Int is itemUid, Int is labelCstr, Int is checked, Int is enabled){
		if { itemUid <= 0 || itemUid >= menuItems:length() } then { return 0; }
		local Int is mi: menuItems:get(index: itemUid, default: 0);
		if { mi == 0 } then { return 0; }
		if { labelCstr != 0 } then {
			local Int is nsLbl: objc:nsStrFromCstr(cstr: labelCstr);
			objc:m1Ptr(obj: mi, name: 'setTitle:', arg: nsLbl);
		}
		objc:m1Bool(obj: mi, name: 'setEnabled:', arg: if({ enabled != 0 }, { 1 }, { 0 }));
		objc:m1I64(obj: mi, name: 'setState:', arg: if({ checked != 0 }, { 1 }, { 0 }));
		return 1;
	}

	Function of Int is commit(MacOsObjc is objc){
		if { objc:nsApp == 0 || mainMenu == 0 } then { return 0; }
		objc:m1Ptr(obj: objc:nsApp, name: 'setMainMenu:', arg: mainMenu);
		objc:m0(obj: mainMenu, name: 'update');
		return 1;
	}

	Function of Int is pollAction(){
		local Int is st: MacOsWindowCallbacks:stateBuf;
		if { st == 0 } then { return 0; }
		local Int is head: Mem:loadI64(ptr: st, byteOffset: 80);
		local Int is tail: Mem:loadI64(ptr: st, byteOffset: 88);
		if { head == tail } then { return 0; }
		local Int is mq: Mem:loadI64(ptr: st, byteOffset: 72);
		if { mq == 0 } then { return 0; }
		local Int is tag: Mem:loadI64(ptr: mq, byteOffset: head * 8);
		Mem:storeI64(ptr: st, byteOffset: 80, val: (head + 1) & 63);
		return tag;
	}
}
