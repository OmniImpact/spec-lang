#! Package base:compiler:ir
#! One function in an IR module.

Class is IrFunction{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrParam, IrBlock, IrDebugVar]]
	];

	String is name: '';
	IrType is retType: IrType:Void;
	[IrParam] is params: [];
	[IrBlock] is blocks: [];
	[IrDebugVar] is debugVars: [];
	Boolean is isExternal: false;
	Boolean is isVariadic: false;
	Boolean is isCAbi: false;
	Boolean is isSpecializedGeneric: false;
	String is sysAbiOs: '';
	Boolean is alwaysInline: false;
	Boolean is isLeaf: false;
	Boolean is isNoReturn: false;
	Boolean is isPreOptimized: false;
	String is sourceFile: '';
	Int is line: 0;

	replace Function is init(){
	}

	replace Function is init(String is name, IrType is retType){
		:name: name;
		:retType: retType;
	}

	Function is addParam(String is name, IrType is ty){
		params:push(item: IrParam(name: name, ty: ty));
	}

	Function is addDebugVar(String is name, String is slot, IrType is irType, String is specType, Int is argIndex: 0, Int is line: 0, Boolean is isBoxed: false){
		debugVars:push(item: IrDebugVar(
			name: name,
			slot: slot,
			irType: irType,
			specType: specType,
			argIndex: argIndex,
			line: line,
			isBoxed: isBoxed
		));
	}

	Function of IrBlock is addBlock(String is label){
		local IrBlock is blk: (label: label);
		blocks:push(item: blk);
		return blk;
	}
}
