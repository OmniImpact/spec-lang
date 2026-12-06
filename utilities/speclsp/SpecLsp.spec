#! Package speclsp
#! Thin CLI stdio wrapper over [base:tooling:lsp:SpecLspServer].

Class is SpecLsp{
	replace [String] is namespace: ['speclsp'];

	replace [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', Map],
		['base', 'tooling', 'lsp', SpecLspServer]
	];

	replace Function is init(Map of String to String is args){
		Cli():parseOrExit();
		SpecLspServer():runStdio();
	}
}
