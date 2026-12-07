#! Package base:compiler:llvm
#! Plugin manifest and loader for CallLowerer subclasses.

Class is CallLowererRegistry{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [
			CallLowerer,
			ControlFlowCallLowerer,
			SysinternalCallLowerer,
			MemCallLowerer,
			IntrospectionCallLowerer,
			MathCallLowerer,
			SimdCallLowerer,
			MatchCallLowerer,
			ArrayCallLowerer,
			ByteCallLowerer,
			MapCallLowerer
		]],
		['base', 'struct', Array],
		['base', 'struct', as Sort()]
	];

	Function of [CallLowerer] is loadAll(){
		local Array of Any is found: Array([
			ControlFlowCallLowerer(),
			SysinternalCallLowerer(),
			MemCallLowerer(),
			IntrospectionCallLowerer(),
			MathCallLowerer(),
			SimdCallLowerer(),
			MatchCallLowerer(),
			ArrayCallLowerer(),
			ByteCallLowerer(),
			MapCallLowerer()
		]);
		Sort:sortBy(values: found, compare: local Function of Int(Any is a, Any is b){
			local CallLowerer is ca: a as CallLowerer;
			local CallLowerer is cb: b as CallLowerer;
			if { ca:order() != cb:order() } then { return ca:order() - cb:order(); }
			if { ca:name() < cb:name() } then { return -1; }
			if { ca:name() > cb:name() } then { return 1; }
			return 0;
		});
		local [CallLowerer] is out: [];
		local Int is i: 0;
		while { i < found:length() } {
			out:push(item: found:get(index: i) as CallLowerer);
			i++;
		}
		return out;
	}
}
