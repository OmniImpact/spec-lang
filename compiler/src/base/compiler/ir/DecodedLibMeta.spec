#! Package base:compiler:ir
#! Pure deserialized representation of a cached library `.meta` manifest,
#! produced off-thread by [IrBinaryCodec:parseStdlibMeta] and merged into
#! an [IrModule] by [IrBinaryCodec:applyDecodedMeta].

Class is DecodedLibMeta{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrFunction, IrStruct, IrType]]
	];

	String is sliceName: '';
	String is rawMeta: '';
	String is irSlicePath: '';
	[IrFunction] is irSliceFns: [];
	[String] is irSliceStrings: [];
	Boolean is valid: false;
	Int is savedAnon: 0;
	[String] is specDeps: [];
	[String] is unwindCallees: [];
	[String] is unitVariants: [];
	[String] is concatFns: [];
	[String] is intToStrFns: [];
	[IrStruct] is structs: [];
	[String] is strings: [];
	[String] is globalNames: [];
	[IrType] is globalTypes: [];
	[String] is globalInits: [];
	[Boolean] is globalTls: [];
	[Int] is globalArrLens: [];
	[String] is visitDests: [];
	[String] is visitFns: [];
	[IrFunction] is fns: [];
	[String] is fnNames: [];
	[String] is nonEscs: [];
	[String] is linkLibs: [];
	[String] is linkFrameworks: [];
}
