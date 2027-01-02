#! Package base:compiler:ir
#! One basic block in an IR function.

Class is IrBlock{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrInst]
	];

	String is label: 'entry';
	[IrInst] is insts: [];
	[Int] is instLines: [];
	[Int] is instCols: [];
	Int is loopDepth: 0;
	Boolean is isCold: false;

	replace Function is init(){
	}

	replace Function is init(String is label){
		:label: label;
	}

	Function is append(IrInst is inst){
		appendAt(inst: inst, line: 0, col: 1);
	}

	Function is appendAt(IrInst is inst, Int is line, Int is col: 1){
		insts:push(item: inst);
		instLines:push(item: line);
		instCols:push(item: col);
	}

	Function is prependAt(IrInst is inst, Int is line, Int is col: 1){
		local Int is n: insts:length();
		insts:push(item: inst);
		instLines:push(item: line);
		instCols:push(item: col);
		local Int is i: n;
		while { i > 0 } {
			insts:set(index: i, item: insts:get(index: i - 1));
			instLines:set(index: i, item: instLines:get(index: i - 1));
			instCols:set(index: i, item: instCols:get(index: i - 1));
			i--;
		}
		insts:set(index: 0, item: inst);
		instLines:set(index: 0, item: line);
		instCols:set(index: 0, item: col);
	}
}
