#! Package base:compiler:ir
#! One function in an IR module.

Class is IrFunction{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrParam, IrBlock]]
	];

	String is name: '';
	IrType is retType: IrType:Void;
	[IrParam] is params: [];
	[IrBlock] is blocks: [];
	Boolean is isExternal: false;
	Boolean is alwaysInline: false;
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

	Function of IrBlock is addBlock(String is label){
		local IrBlock is blk: IrBlock(label: label);
		blocks:push(item: blk);
		return blk;
	}
}
