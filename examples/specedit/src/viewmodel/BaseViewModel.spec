#! Package specedit:viewmodel
#! Shared base class for SpecEdit ViewModels providing common reactive/util imports via `merge`.

Class is BaseViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['specedit', 'util', [SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(){}
}
