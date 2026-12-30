#! Package base:compiler:lower
#! Plugin manifest and type-safe loader for CallLowerer subclasses.

Class is CallLowererRegistry{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', PluginOrder],
		['base', 'compiler', 'lower', [
			CallLowerer,
			ControlFlowCallLowerer,
			SysinternalCallLowerer,
			MemCallLowerer,
			DynLibCallLowerer,
			IntrospectionCallLowerer,
			MathCallLowerer,
			SimdCallLowerer,
			MatchCallLowerer,
			ArrayCallLowerer,
			ByteCallLowerer,
			MapCallLowerer
		]]
	];

	Function of [CallLowerer] is loadAll(){
		local [CallLowerer] is all: [
			ControlFlowCallLowerer(),
			SysinternalCallLowerer(),
			MemCallLowerer(),
			DynLibCallLowerer(),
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
			while { j > 0 && PluginOrder:precedes(
				aOrder: item:order(), aName: item:name(),
				bOrder: out:get(index: j - 1):order(), bName: out:get(index: j - 1):name()
			) } {
				out:set(index: j, item: out:get(index: j - 1));
				j--;
			}
			out:set(index: j, item: item);
		}
		return out;
	}
}
