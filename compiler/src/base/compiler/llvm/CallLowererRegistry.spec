#! Package base:compiler:llvm
#! Plugin manifest and type-safe loader for CallLowerer subclasses.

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
		]]
	];

	local Function of Boolean is precedes(CallLowerer is a, CallLowerer is b){
		if { a:order() != b:order() } then { return a:order() < b:order(); }
		return a:name() < b:name();
	}

	Function of [CallLowerer] is loadAll(){
		local [CallLowerer] is all: [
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
		];
		local [CallLowerer] is out: [];
		times all:length() { (Int is i)
			local CallLowerer is item: all:get(index: i);
			out:push(item: item);
			local Int is j: out:length() - 1;
			while { j > 0 && precedes(a: item, b: out:get(index: j - 1)) } {
				out:set(index: j, item: out:get(index: j - 1));
				j--;
			}
			out:set(index: j, item: item);
		}
		return out;
	}
}
