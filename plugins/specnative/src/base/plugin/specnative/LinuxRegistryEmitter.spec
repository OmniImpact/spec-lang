#! Package base:plugin:specnative
#! Emits and patches the static ELF64 runtime metadata registries
#! (`spec_class_registry`, `spec_held_registry`, `spec_visit_registry`)
#! matching `LlvmStructLayout` byte-for-byte.

Class is LinuxRegistryEmitter{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrStruct]],
		['base', 'plugin', 'specnative', Elf64Writer],
		['base', 'struct', [Array, Map]]
	];

	Int is classRegOff: 0;
	Int is classRegCountOff: 0;
	Int is heldRegOff: 0;
	Int is visitRegOff: 0;
	Int is visitRegCountOff: 0;

	local Array of Int is classStructIndices: Array();
	local Array of Int is classMetaOffs: Array();
	local Array of Int is classSrcOffs: Array();
	local Array of Int is classBasesOffs: Array();
	local Array of Int is classMethodsOffs: Array();
	local Array of Int is classFieldsOffs: Array();
	local Map of Int is strOffs: Map();

	local Array of Int is heldStructIndices: Array();
	local Array of Int is heldNamesArrOffs: Array();
	local Array of Int is heldGettersArrOffs: Array();

	local Function of Int is addUniqueCstr(Elf64Writer is elf, String is text){
		if { strOffs:has(key: text) } then {
			return strOffs:get(key: text, default: 0);
		}
		local Int is off: elf:addRodataCstr(text: text);
		strOffs:set(key: text, value: off);
		return off;
	}

	## Reserves `.rodata` strings and `.data` tables for class, held, and visit registries.
	Function is prepare(IrModule is mod, Elf64Writer is elf){
		classStructIndices: Array();
		classMetaOffs: Array();
		classSrcOffs: Array();
		classBasesOffs: Array();
		classMethodsOffs: Array();
		classFieldsOffs: Array();
		strOffs: Map();
		heldStructIndices: Array();
		heldNamesArrOffs: Array();
		heldGettersArrOffs: Array();

		classRegCountOff: elf:reserveDataWord();
		visitRegCountOff: elf:reserveDataWord();

		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { !st:isAnonymous } then {
				classStructIndices:add(item: si);
				classSrcOffs:add(item: addUniqueCstr(elf: elf, text: st:sourceFileBase));
				local Int is nb: st:baseNames:length();
				local Int is bOff: if({ nb > 0 }, { elf:reserveDataBytes(bytes: nb * 8) }, { 0 });
				times nb { (Int is bi)
					addUniqueCstr(elf: elf, text: st:baseNames:get(index: bi));
				}
				classBasesOffs:add(item: bOff);

				local Int is nm: if({ mod:emitMethodMeta }, { st:metaMethodNames:length() }, { 0 });
				local Int is mOff: if({ nm > 0 }, { elf:reserveDataBytes(bytes: nm * 24) }, { 0 });
				times nm { (Int is mi)
					addUniqueCstr(elf: elf, text: st:metaMethodNames:get(index: mi));
				}
				classMethodsOffs:add(item: mOff);

				local Int is nf: st:metaFieldNames:length();
				local Int is fOff: if({ nf > 0 }, { elf:reserveDataBytes(bytes: nf * 24) }, { 0 });
				times nf { (Int is fi)
					addUniqueCstr(elf: elf, text: st:metaFieldNames:get(index: fi));
					addUniqueCstr(elf: elf, text: st:metaFieldTypes:get(index: fi));
				}
				classFieldsOffs:add(item: fOff);
				classMetaOffs:add(item: elf:reserveDataBytes(bytes: 80));

				local Int is nh: st:heldNames:length();
				if { nh > 0 } then {
					heldStructIndices:add(item: si);
					times nh { (Int is hi)
						addUniqueCstr(elf: elf, text: st:heldNames:get(index: hi));
					}
					heldNamesArrOffs:add(item: elf:reserveDataBytes(bytes: nh * 8));
					heldGettersArrOffs:add(item: elf:reserveDataBytes(bytes: nh * 8));
				}
			}
		}

		local Int is cmCount: classStructIndices:length();
		classRegOff: elf:reserveDataBytes(bytes: if({ cmCount > 0 }, { cmCount * 8 }, { 8 }));
		heldRegOff: elf:reserveDataBytes(bytes: (heldStructIndices:length() + 1) * 32);

		local Int is visitCount: 2 + mod:visitDestroyFns:length();
		visitRegOff: elf:reserveDataBytes(bytes: visitCount * 16);
	}

	## Patches all class, held, and visit registry entries once final section vaddrs and code offsets are known.
	Function is patchAll(
		IrModule is mod,
		Elf64Writer is elf,
		Int is rodataVaddr,
		Int is dataVaddr,
		Function of Int(String) is resolveSym
	){
		local Int is cmCount: classStructIndices:length();
		elf:data:patchU64(offset: classRegCountOff, v: cmCount);

		times cmCount { (Int is ci)
			local IrStruct is st: mod:structs:get(index: classStructIndices:get(index: ci, default: 0));
			local Int is metaOff: classMetaOffs:get(index: ci, default: 0);
			elf:data:patchU64(offset: classRegOff + ci * 8, v: dataVaddr + metaOff);

			local Int is nb: st:baseNames:length();
			local Int is bOff: classBasesOffs:get(index: ci, default: 0);
			times nb { (Int is bi)
				local Int is bo: strOffs:get(key: st:baseNames:get(index: bi), default: 0);
				elf:data:patchU64(offset: bOff + bi * 8, v: rodataVaddr + bo);
			}

			local Int is nm: if({ mod:emitMethodMeta }, { st:metaMethodNames:length() }, { 0 });
			local Int is mOff: classMethodsOffs:get(index: ci, default: 0);
			times nm { (Int is mi)
				local Int is eOff: mOff + mi * 24;
				local Int is mnOff: strOffs:get(key: st:metaMethodNames:get(index: mi), default: 0);
				elf:data:patchU64(offset: eOff, v: rodataVaddr + mnOff);
				elf:data:patchU64(offset: eOff + 8, v: resolveSym(st:metaMethodFns:get(index: mi)));
				elf:data:patchI32(offset: eOff + 16, v: st:metaMethodFlags:get(index: mi));
				elf:data:patchI32(offset: eOff + 20, v: st:metaMethodLines:get(index: mi));
			}

			local Int is nf: st:metaFieldNames:length();
			local Int is fOff: classFieldsOffs:get(index: ci, default: 0);
			times nf { (Int is fi)
				local Int is eOff: fOff + fi * 24;
				local Int is fnOff: strOffs:get(key: st:metaFieldNames:get(index: fi), default: 0);
				local Int is ftOff: strOffs:get(key: st:metaFieldTypes:get(index: fi), default: 0);
				elf:data:patchU64(offset: eOff, v: rodataVaddr + fnOff);
				elf:data:patchU64(offset: eOff + 8, v: rodataVaddr + ftOff);
				elf:data:patchI32(offset: eOff + 16, v: st:metaFieldIndices:get(index: fi) * 8);
				elf:data:patchI32(offset: eOff + 20, v: st:metaFieldFlags:get(index: fi));
			}

			# SpecClassMeta (80 bytes): [0]=typename, [8]=src, [16]=bases, [24]=baseCnt(i32),
			# [32]=construct, [40]=methods, [48]=methodCnt(i32), [56]=fields, [64]=fieldCnt(i32), [72]=fullname
			elf:data:patchU64(offset: metaOff, v: resolveSym("@.typename.{{st:name}}"));
			elf:data:patchU64(offset: metaOff + 8, v: rodataVaddr + classSrcOffs:get(index: ci, default: 0));
			elf:data:patchU64(offset: metaOff + 16, v: if({ nb > 0 }, { dataVaddr + bOff }, { 0 }));
			elf:data:patchI32(offset: metaOff + 24, v: nb);
			elf:data:patchU64(offset: metaOff + 32, v: resolveSym(st:constructFn));
			elf:data:patchU64(offset: metaOff + 40, v: if({ nm > 0 }, { dataVaddr + mOff }, { 0 }));
			elf:data:patchI32(offset: metaOff + 48, v: nm);
			elf:data:patchU64(offset: metaOff + 56, v: if({ nf > 0 }, { dataVaddr + fOff }, { 0 }));
			elf:data:patchI32(offset: metaOff + 64, v: nf);
			elf:data:patchU64(offset: metaOff + 72, v: resolveSym("@.fullname.{{st:name}}"));
		}

		times heldStructIndices:length() { (Int is hi)
			local IrStruct is st: mod:structs:get(index: heldStructIndices:get(index: hi, default: 0));
			local Int is nh: st:heldNames:length();
			local Int is hnOff: heldNamesArrOffs:get(index: hi, default: 0);
			local Int is hgOff: heldGettersArrOffs:get(index: hi, default: 0);
			times nh { (Int is j)
				local Int is sOff: strOffs:get(key: st:heldNames:get(index: j), default: 0);
				elf:data:patchU64(offset: hnOff + j * 8, v: rodataVaddr + sOff);
				elf:data:patchU64(offset: hgOff + j * 8, v: resolveSym(st:heldGetters:get(index: j)));
			}
			local Int is heOff: heldRegOff + hi * 32;
			elf:data:patchU64(offset: heOff, v: resolveSym("@.typename.{{st:name}}"));
			elf:data:patchU64(offset: heOff + 8, v: dataVaddr + hnOff);
			elf:data:patchI32(offset: heOff + 16, v: nh);
			elf:data:patchU64(offset: heOff + 24, v: dataVaddr + hgOff);
		}

		# Visit registry: [0..1] built-in box/closure visitors, [2..N] module visit pairs
		local Int is vCount: 2 + mod:visitDestroyFns:length();
		elf:data:patchU64(offset: visitRegCountOff, v: vCount);
		elf:data:patchU64(offset: visitRegOff, v: resolveSym('__spec_box_destroy'));
		elf:data:patchU64(offset: visitRegOff + 8, v: resolveSym('__spec_box_visit'));
		elf:data:patchU64(offset: visitRegOff + 16, v: resolveSym('__spec_closure_destroy'));
		elf:data:patchU64(offset: visitRegOff + 24, v: resolveSym('__spec_closure_visit'));
		times mod:visitDestroyFns:length() { (Int is vi)
			local Int is eOff: visitRegOff + (vi + 2) * 16;
			elf:data:patchU64(offset: eOff, v: resolveSym(mod:visitDestroyFns:get(index: vi)));
			elf:data:patchU64(offset: eOff + 8, v: resolveSym(mod:visitFns:get(index: vi)));
		}
	}
}
