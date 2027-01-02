#! Package base:compiler:ir
#! Metadata and emitted function slice for one cached library tier (stdlib or --lib-dir).

Class is LibCacheSlice{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrFunction, IrStruct]],
		['base', 'struct', Map]
	];

	String is name: '';
	String is cacheKey: '';
	Map of Boolean is fnNames: Map();
	[IrFunction] is fnsList: [];
	[String] is unitVariants: [];
	Int is startStr: 0;
	Int is endStr: 0;
	Int is startGlob: 0;
	Int is endGlob: 0;
	Int is startVis: 0;
	Int is endVis: 0;
	Int is startSt: 0;
	Int is endSt: 0;
	Int is savedAnon: 0;
	[String] is saveLls: [];
	[String] is saveObjs: [];
	String is saveMetaPath: '';
	String is saveMetaData: '';
	String is saveIrSlicePath: '';
	String is saveIrSliceData: '';
	String is saveInlineIrPath: '';
	String is saveInlineIrData: '';
	[String] is unwindCallees: [];
	[String] is unwindSummaries: [];
	[String] is nonEscParams: [];
	[String] is sourcePaths: [];
	[IrStruct] is extraStructs: [];
	[Int] is extraGlobalIndices: [];
	[String] is specDeps: [];
	[String] is extCallees: [];
	[String] is linkLibs: [];
	[String] is linkFrameworks: [];
}
