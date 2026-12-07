#! Package base:compiler:parser
#! Read-only-after-freeze registry of `as Function` infix signatures and
#! per-class `as Class()` provider chains, built at the end of Pass 1 and
#! shared across parallel Pass 2 body-parsing workers.

Class is InfixRegistry{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	merge [[String]] is using: [
		['base', 'compiler', 'parser', InfixSignature],
		['base', 'struct', Map],
		['base', 'sys', as Process()]
	];

	## Provider class key (`ns:ClassName`) -> all `as Function` overloads declared on that provider.
	local Map of String to [InfixSignature] is providerSignatures: Map();

	## Importing class key (`ns:ClassName`) -> resolved provider class keys in scope
	## (including direct `as Provider()` imports, inherited imports, and self).
	local Map of String to [String] is classProviders: Map();

	## Frozen flag (maps are frozen via Process:mapFreeze before parallel Pass 2).
	local Boolean is frozen: false;

	replace Function is init(){
		providerSignatures: Map();
		classProviders: Map();
		frozen: false;
	}

	## Records an `as Function` signature declared on [providerKey].
	Function is addProviderSignature(String is providerKey, InfixSignature is sig){
		local [InfixSignature] is empty: [];
		if({ providerSignatures:has(key: providerKey) }, {
			local [InfixSignature] is list: providerSignatures:get(key: providerKey, default: empty);
			list:push(item: sig);
		}, {
			providerSignatures:set(key: providerKey, value: [sig]);
		});
	}

	## Records the resolved list of provider class keys available in [classKey].
	Function is setClassProviders(String is classKey, [String] is providers){
		classProviders:set(key: classKey, value: providers);
	}

	## Freezes internal maps for lock-free concurrent reads during parallel Pass 2.
	Function is freeze(){
		if({ !frozen }, {
			Process:mapFreeze(m: providerSignatures);
			Process:mapFreeze(m: classProviders);
			frozen: true;
		});
	}

	## True when no `as Function` signatures are registered anywhere in the program.
	Function of Boolean is isEmpty(){
		return providerSignatures:length() == 0;
	}

	## Returns all `as Function` overloads named [name] visible in [classKey].
	Function of [InfixSignature] is lookupInfix(String is classKey, String is name){
		local [InfixSignature] is out: [];
		if({ providerSignatures:length() == 0 || classKey == '' }, {
			return out;
		});
		local [String] is emptyProv: [];
		if({ !classProviders:has(key: classKey) }, {
			return out;
		});
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while({ pi < providers:length() }, {
			local String is pKey: providers:get(index: pi);
			if({ providerSignatures:has(key: pKey) }, {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while({ si < sigs:length() }, {
					local InfixSignature is sig: sigs:get(index: si);
					if({ sig:name == name }, {
						out:push(item: sig);
					});
					si++;
				});
			});
			pi++;
		});
		return out;
	}

	## True when [name] resolves to at least one `as Function` overload in [classKey].
	Function of Boolean is hasInfix(String is classKey, String is name){
		if({ providerSignatures:length() == 0 || classKey == '' }, {
			return false;
		});
		if({ !classProviders:has(key: classKey) }, {
			return false;
		});
		local [String] is emptyProv: [];
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while({ pi < providers:length() }, {
			local String is pKey: providers:get(index: pi);
			if({ providerSignatures:has(key: pKey) }, {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while({ si < sigs:length() }, {
					if({ sigs:get(index: si):name == name }, {
						return true;
					});
					si++;
				});
			});
			pi++;
		});
		return false;
	}
}
