#! priorityPosition: -100
#! Unit tests for the experimental Spec IR, SpecOptimizer
#! pipeline, and LLVM (.ll) backend.

Class of SpecUnitTest is TestLlvmIrAndOpt{
	replace [String] is namespace: ['testllvm'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'checker', TypeChecker],
		['base', 'compiler', 'checker', TypeError],
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'opt', OptimizerPipeline],
		['base', 'compiler', 'lower', [IrBuilder, CallLowerer, CallLowererRegistry]],
		['base', 'plugin', 'specllvm', [LlvmEmitter, LlvmStructLayout]],
		['base', 'sys', as Dir()],
		['base', 'sys', as Introspection()]
	];

	replace [Str] is testGroup: ['compiler', 'codegen'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testOptimizerPipelineDiscoversAndFoldsConstants(){
		local String is src: "Class is FoldSample{\n\tFunction of Int is compute(){\n\t\treturn 2 + 3 * 4;\n\t}\n}\n";
		local Lexer is lex: (source: src);
		local Parser is parser: (tokens: lex:tokenize());
		local ProgramNode is prog: parser:parseProgram();
		Assert:areEqualInt(0, parser:errors:length());

		local TypeChecker is tc: ();
		local [TypeError] is errs: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errs:length());

		local IrBuilder is builder: ();
		local IrModule is mod: builder:buildProgram(program: prog, entryClass: '');

		local OptimizerPipeline is pipe: ();
		Assert:isTrue(pipe:passes:length() >= 1);
		local SpecOptimizer is p0: pipe:passes:get(index: 0);
		Assert:areEqualString('constant-fold', p0:name());
		pipe:run(mod: mod);

		local LlvmEmitter is emitter: ();
		local String is ll: emitter:emitModule(mod: mod);
		# 3 * 4 = 12, 2 + 12 = 14 must appear as a folded ConstInt in the emitted IR
		Assert:isTrue(ll:contains(needle: 'add i64 0, 14'));
	}

	Function is testCallLowererPluginsRegistered(){
		local [CallLowerer] is loaded: CallLowererRegistry():loadAll();
		local Array of String is loadedTypes: Array();
		local Int is li: 0;
		while { li < loaded:length() } {
			loadedTypes:add(item: Introspection:typeIdentity(obj: loaded:get(index: li)));
			li++;
		}

		local Array of String is entries: Dir:dirList(path: 'compiler/src/base/compiler/lower');
		local Int is ei: 0;
		local Int is checked: 0;
		while { ei < entries:length() } {
			local String is f: entries:get(index: ei, default: '');
			if { f:endsWith(suffix: 'CallLowerer.spec') && f != 'CallLowerer.spec' && f != 'IrClosureAndCallLowerer.spec' && f != 'MatchCallLowerer.spec' } then {
				local String is clsName: f:substring(start: 0, end: f:length() - 5);
				local String is qname: 'base:compiler:llvm:' . clsName;
				local Boolean is found: false;
				local Int is ti: 0;
				while { ti < loadedTypes:length() } {
					local String is tid: loadedTypes:get(index: ti, default: '');
					if { tid == clsName || tid == qname } then {
						found: true;
					}
					ti++;
				}
				Assert:isTrue(found);
				checked++;
			}
			ei++;
		}
		Assert:isTrue(checked >= 8);
	}

	Function is testLlvmStructLayouts(){
		local LlvmStructLayout is hdr: LlvmStructLayout:objHeader();
		Assert:areEqualInt(0, hdr:fieldIndex(name: 'type_name'));
		Assert:areEqualInt(1, hdr:fieldIndex(name: 'vtable'));
		Assert:areEqualString('{ ptr, ptr }', hdr:llvmType());

		local LlvmStructLayout is mm: LlvmStructLayout:methodMeta();
		Assert:areEqualInt(4, mm:fieldCount());
		Assert:areEqualString('{ ptr, ptr, i32, i32 }', mm:llvmType());
		Assert:areEqualString('{ ptr, ptr, i32, i32 } { ptr @n, ptr @f, i32 1, i32 42 }', mm:formatConst(values: ['@n', '@f', '1', '42']));

		local LlvmStructLayout is cm: LlvmStructLayout:classMeta();
		Assert:areEqualInt(10, cm:fieldCount());
		Assert:areEqualInt(4, cm:fieldIndex(name: 'construct'));
		Assert:areEqualInt(9, cm:fieldIndex(name: 'full_name'));
		Assert:areEqualString('{ ptr, ptr, ptr, i32, ptr, ptr, i32, ptr, i32, ptr }', cm:llvmType());

		local LlvmStructLayout is he: LlvmStructLayout:heldEntry();
		Assert:areEqualInt(4, he:fieldCount());
		Assert:areEqualString('{ ptr, ptr, i32, ptr }', he:llvmType());
	}

	Function is testConstFieldPassPreservesInheritedFieldMutation(){
		local String is src: "Class is PolyBase{\n"
			. "\tBoolean is flag: false;\n"
			. "\tFunction of Boolean is readFlag(){\n"
			. "\t\treturn flag;\n"
			. "\t}\n"
			. "}\n"
			. "Class of PolyBase is PolySub{\n"
			. "\treplace Function of Boolean is readFlag(){\n"
			. "\t\treturn flag;\n"
			. "\t}\n"
			. "}\n"
			. "Class is PolyDriver{\n"
			. "\tFunction of Boolean is run(Boolean is next){\n"
			. "\t\tlocal PolyBase is b: PolySub();\n"
			. "\t\tb:flag: next;\n"
			. "\t\treturn b:readFlag();\n"
			. "\t}\n"
			. "}\n";
		local Lexer is lex: (source: src);
		local Parser is parser: (tokens: lex:tokenize());
		local ProgramNode is prog: parser:parseProgram();
		Assert:areEqualInt(0, parser:errors:length());

		local TypeChecker is tc: ();
		local [TypeError] is errs: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errs:length());

		local IrBuilder is builder: ();
		local IrModule is mod: builder:buildProgram(program: prog, entryClass: '');

		local OptimizerPipeline is pipe: ();
		pipe:run(mod: mod);

		local LlvmEmitter is emitter: ();
		local String is ll: emitter:emitModule(mod: mod);
		# PolySub:readFlag must still load 'flag' from memory, never fold it to constant false (0)
		local Int is fnStart: ll:indexOf(search: 'define i1 @PolySub_readFlag(');
		Assert:isTrue(fnStart >= 0);
		local String is tail: ll:substring(start: fnStart, end: ll:length());
		local Int is fnEnd: tail:indexOf(search: "\n}\n");
		local String is fnBody: tail:substring(start: 0, end: fnEnd);
		Assert:isTrue(fnBody:contains(needle: 'load i1, ptr'));
	}

	Function is testRttiSubclassUsesTableLookup(){
		local String is src: "Class is RttiBase{\n}\nClass of RttiBase is RttiChild{\n}\n";
		local Lexer is lex: (source: src);
		local Parser is parser: (tokens: lex:tokenize());
		local ProgramNode is prog: parser:parseProgram();
		Assert:areEqualInt(0, parser:errors:length());

		local TypeChecker is tc: ();
		local [TypeError] is errs: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errs:length());

		local IrBuilder is builder: ();
		local IrModule is mod: builder:buildProgram(program: prog, entryClass: '');
		local LlvmEmitter is emitter: ();
		local String is ll: emitter:emitModule(mod: mod);

		Assert:isTrue(ll:contains(needle: '@__spec_rtti_pairs = constant ['));
		local Int is fnStart: ll:indexOf(search: 'define i1 @spec_is_subclass_of(');
		Assert:isTrue(fnStart >= 0);
		local String is tail: ll:substring(start: fnStart, end: ll:length());
		local Int is fnEnd: tail:indexOf(search: "\n}\n");
		local String is fnBody: tail:substring(start: 0, end: fnEnd);
		Assert:isTrue(fnBody:contains(needle: '@spec_rt_is_subclass_of('));
		Assert:isFalse(fnBody:contains(needle: '@strcmp('));
	}

	Function is testAllocaPromoPassReleaseAndDebug(){
		local String is src: "Class is PromoSample{\n\tFunction of Int is addOne(Int is x){\n\t\tlocal Int is y: x + 1;\n\t\treturn y;\n\t}\n}\n";
		local Lexer is lex: (source: src);
		local Parser is parser: (tokens: lex:tokenize());
		local ProgramNode is prog: parser:parseProgram();
		Assert:areEqualInt(0, parser:errors:length());

		local TypeChecker is tc: ();
		local [TypeError] is errs: tc:checkProgram(program: prog);
		Assert:areEqualInt(0, errs:length());

		# Release mode (debugMode: false): single-store param/local allocas are promoted away
		local IrModule is relMod: IrBuilder():buildProgram(program: prog, entryClass: '');
		OptimizerPipeline(debugMode: false):run(mod: relMod);
		local String is relLl: LlvmEmitter():emitModule(mod: relMod);
		local Int is relStart: relLl:indexOf(search: 'define i64 @PromoSample_addOne(');
		Assert:isTrue(relStart >= 0);
		local String is relTail: relLl:substring(start: relStart, end: relLl:length());
		local String is relBody: relTail:substring(start: 0, end: relTail:indexOf(search: "\n}\n"));
		Assert:isFalse(relBody:contains(needle: 'alloca i64'));

		# Debug mode (debugMode: true): user debugVar allocas are preserved for @llvm.dbg.declare
		local IrModule is dbgMod: IrBuilder():buildProgram(program: prog, entryClass: '');
		OptimizerPipeline(debugMode: true):run(mod: dbgMod);
		local String is dbgLl: LlvmEmitter():emitModule(mod: dbgMod);
		local Int is dbgStart: dbgLl:indexOf(search: 'define i64 @PromoSample_addOne(');
		Assert:isTrue(dbgStart >= 0);
		local String is dbgTail: dbgLl:substring(start: dbgStart, end: dbgLl:length());
		local String is dbgBody: dbgTail:substring(start: 0, end: dbgTail:indexOf(search: "\n}\n"));
		Assert:isTrue(dbgBody:contains(needle: 'alloca i64'));
	}
}
