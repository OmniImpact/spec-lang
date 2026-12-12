#! Package base:compiler:ir
#! Debug-info descriptor for a Spec parameter or local variable stored in an IR alloca slot.

Class is IrDebugVar{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	replace [[String]] is using: [
		['base', 'compiler', 'ir', IrType]
	];

	String is name: '';
	String is slot: '';
	IrType is irType: IrType:I64;
	String is specType: '';
	Int is argIndex: 0;
	Int is line: 0;
	Boolean is isBoxed: false;
}
