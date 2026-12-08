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
	local Map of [InfixSignature] is providerSignatures: Map();

	## Importing class key (`ns:ClassName`) -> resolved provider class keys in scope
	## (including direct `as Provider()` imports, inherited imports, and self).
	local Map of [String] is classProviders: Map();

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
		if { providerSignatures:has(key: providerKey) } then {
			local [InfixSignature] is list: providerSignatures:get(key: providerKey, default: empty);
			list:push(item: sig);
		} else {
			providerSignatures:set(key: providerKey, value: [sig]);
		}
	}

	## Records the resolved list of provider class keys available in [classKey].
	Function is setClassProviders(String is classKey, [String] is providers){
		classProviders:set(key: classKey, value: providers);
	}

	## Freezes internal maps for lock-free concurrent reads during parallel Pass 2.
	Function is freeze(){
		if { !frozen } then {
			Process:mapFreeze(m: providerSignatures);
			Process:mapFreeze(m: classProviders);
			frozen: true;
		}
	}

	## True when no `as Function` signatures are registered anywhere in the program.
	Function of Boolean is isEmpty(){
		return providerSignatures:length() == 0;
	}

	## Returns all `as Function` overloads named [name] visible in [classKey].
	Function of [InfixSignature] is lookupInfix(String is classKey, String is name){
		local [InfixSignature] is out: [];
		if { providerSignatures:length() == 0 || classKey == '' } then {
			return out;
		}
		local [String] is emptyProv: [];
		if { !classProviders:has(key: classKey) } then {
			return out;
		}
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while { pi < providers:length() } {
			local String is pKey: providers:get(index: pi);
			if { providerSignatures:has(key: pKey) } then {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while { si < sigs:length() } {
					local InfixSignature is sig: sigs:get(index: si);
					if { sig:name == name } then {
						out:push(item: sig);
					}
					si++;
				}
			}
			pi++;
		}
		return out;
	}

	## True when [name] resolves to at least one `as Function` overload in [classKey].
	Function of Boolean is hasInfix(String is classKey, String is name){
		if { providerSignatures:length() == 0 || classKey == '' } then {
			return false;
		}
		if { !classProviders:has(key: classKey) } then {
			return false;
		}
		local [String] is emptyProv: [];
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while { pi < providers:length() } {
			local String is pKey: providers:get(index: pi);
			if { providerSignatures:has(key: pKey) } then {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while { si < sigs:length() } {
					if { sigs:get(index: si):name == name } then {
						return true;
					}
					si++;
				}
			}
			pi++;
		}
		return false;
	}

	## Fallback built-in `as Function` signatures inherited from `Class`
	## (`Conditional` and `Loops`), used by standalone single-file `Parser`
	## callers (`speclint`, `speclsp`, parser tests) when no `Loader` table is attached.
	Function of [InfixSignature] is lookupBuiltinInfix(String is name){
		if { name == 'if' } then {
			return [
				InfixSignature(name: 'if', minArity: 2, maxArity: 2, paramNames: ['check', 'then'], paramIsFunction: [true, true]),
				InfixSignature(name: 'if', minArity: 3, maxArity: 3, paramNames: ['check', 'then', 'else'], paramIsFunction: [true, true, true]),
				InfixSignature(name: 'if', minArity: 4, maxArity: 4, paramNames: ['check', 'then', 'else', 'finally'], paramIsFunction: [true, true, true, true])
			];
		}
		if { name == 'unless' } then {
			return [
				InfixSignature(name: 'unless', minArity: 2, maxArity: 2, paramNames: ['check', 'then'], paramIsFunction: [true, true]),
				InfixSignature(name: 'unless', minArity: 3, maxArity: 3, paramNames: ['check', 'then', 'else'], paramIsFunction: [true, true, true])
			];
		}
		if { name == 'try' } then {
			return [
				InfixSignature(name: 'try', minArity: 2, maxArity: 2, paramNames: ['body', 'guard'], paramIsFunction: [true, true])
			];
		}
		if { name == 'match' } then {
			return [
				InfixSignature(name: 'match', minArity: 1, maxArity: 1, paramNames: ['when'], paramIsFunction: [false]),
				InfixSignature(name: 'match', minArity: 2, maxArity: 2, paramNames: ['on', 'when'], paramIsFunction: [false, false]),
				InfixSignature(name: 'match', minArity: 3, maxArity: 3, paramNames: ['on', 'when', 'default'], paramIsFunction: [false, false, true])
			];
		}
		if { name == 'while' } then {
			return [
				InfixSignature(name: 'while', minArity: 2, maxArity: 2, paramNames: ['evaluate', 'iteration'], paramIsFunction: [true, true])
			];
		}
		if { name == 'until' } then {
			return [
				InfixSignature(name: 'until', minArity: 2, maxArity: 2, paramNames: ['evaluate', 'iteration'], paramIsFunction: [true, true])
			];
		}
		if { name == 'repeat' } then {
			return [
				InfixSignature(name: 'repeat', minArity: 2, maxArity: 2, paramNames: ['count', 'worker'], paramIsFunction: [false, true])
			];
		}
		if { name == 'times' } then {
			return [
				InfixSignature(name: 'times', minArity: 2, maxArity: 2, paramNames: ['count', 'worker'], paramIsFunction: [false, true])
			];
		}
		if { name == 'range' } then {
			return [
				InfixSignature(name: 'range', minArity: 3, maxArity: 3, paramNames: ['start', 'end', 'worker'], paramIsFunction: [false, false, true])
			];
		}
		if { name == 'downto' } then {
			return [
				InfixSignature(name: 'downto', minArity: 3, maxArity: 3, paramNames: ['start', 'end', 'worker'], paramIsFunction: [false, false, true])
			];
		}
		if { name == 'rangeStep' } then {
			return [
				InfixSignature(name: 'rangeStep', minArity: 4, maxArity: 4, paramNames: ['start', 'end', 'step', 'worker'], paramIsFunction: [false, false, false, true])
			];
		}
		if { name == 'each' } then {
			return [
				InfixSignature(name: 'each', minArity: 2, maxArity: 2, paramNames: ['list', 'action'], paramIsFunction: [false, true])
			];
		}
		if { name == 'forever' } then {
			return [
				InfixSignature(name: 'forever', minArity: 1, maxArity: 1, paramNames: ['worker'], paramIsFunction: [true])
			];
		}
		return [];
	}
}
