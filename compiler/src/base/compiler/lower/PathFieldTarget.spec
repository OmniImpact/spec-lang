#! Package base:compiler:lower
#! Value record returned by `IrExprLowerer:resolvePathField` describing the
#! resolved receiver object SSA value, its IR struct name, and the final field index.

Class is PathFieldTarget{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	String is objPtr: '';
	String is structName: '';
	Int is fieldIndex: -1;
}
