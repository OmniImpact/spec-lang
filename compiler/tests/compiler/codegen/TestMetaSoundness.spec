#! Package tests:compiler:codegen
#! Unit tests for .meta unwind/non-escaping soundness and field-initializer unwind propagation.

Class of SpecUnitTest is TestMetaSoundness{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrType, as IrBinaryCodec()]],
		['base', 'struct', Map]
	];

	replace String is testScope: 'STRUCTURE';

	Function is testDecodeMetaFiltersOverriddenNonEscParams(){
		local IrModule is srcMod: ();
		local IrFunction is fFoo: (name: 'BaseLib_foo', retType: IrType:Void);
		fFoo:addParam(name: '%self', ty: IrType:Ptr);
		fFoo:addParam(name: '%cb', ty: IrType:Ptr);
		srcMod:addFunction(fn: fFoo);
		local IrFunction is fBar: (name: 'BaseLib_bar', retType: IrType:Void);
		fBar:addParam(name: '%self', ty: IrType:Ptr);
		fBar:addParam(name: '%cb', ty: IrType:Ptr);
		srcMod:addFunction(fn: fBar);

		local String is blob: IrBinaryCodec:encodeStdlibMeta(
			mod: srcMod, startString: 0, endString: 0, startGlobal: 0, endGlobal: 0,
			startVisit: 0, endVisit: 0, startStruct: 0, endStruct: 0,
			unitVariants: [], anonCounter: 0, fns: [fFoo, fBar], shardCount: 1,
			unwindCallees: ['BaseLib_foo'],
			nonEscParams: ['BaseLib_foo#cb', 'BaseLib_foo@0', 'BaseLib_foo_2#cb', 'BaseLib_bar#cb', 'BaseLib_bar@0'],
			extCallees: ['Other_helper']
		);

		local [String] is peekDeps: [];
		local [String] is peekExt: [];
		local [String] is peekUw: [];
		local Int is sc: IrBinaryCodec:peekStdlibMetaHeader(
			data: blob, specDepsOut: peekDeps, extCalleesOut: peekExt, unwindOut: peekUw
		);
		Assert:areEqualInt(1, sc);
		Assert:areEqualInt(1, peekExt:length());
		Assert:areEqualString('Other_helper', peekExt:get(index: 0));
		Assert:areEqualInt(1, peekUw:length());
		Assert:areEqualString('BaseLib_foo', peekUw:get(index: 0));

		local IrModule is dstMod: ();
		local Map of Boolean is seenFns: Map();
		local [String] is uvs: [];
		local Map of Boolean is uwOut: Map();
		local Map of Boolean is neOut: Map();
		local Map of Boolean is overridden: Map();
		overridden:set(key: 'BaseLib_foo', value: true);
		local Int is res: IrBinaryCodec:decodeStdlibMeta(
			data: blob, targetMod: dstMod, seenFns: seenFns, unitVariantsOut: uvs,
			unwindOut: uwOut, nonEscOut: neOut, overriddenMethods: overridden
		);
		Assert:areEqualInt(0, res);
		Assert:isTrue(uwOut:has(key: 'BaseLib_foo'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo#cb'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo@0'));
		Assert:isFalse(neOut:has(key: 'BaseLib_foo_2#cb'));
		Assert:isTrue(neOut:has(key: 'BaseLib_bar#cb'));
		Assert:isTrue(neOut:has(key: 'BaseLib_bar@0'));
	}
}
