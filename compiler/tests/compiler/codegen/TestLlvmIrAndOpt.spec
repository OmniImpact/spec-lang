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
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrStruct, IrBlock, IrInst, IrType]],
		['base', 'compiler', 'opt', [SpecOptimizer, OptimizerPipeline, PanicAnalysis, AllocaPromoPass, IrLicmPass]],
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

	Function is testAllocaPromoDominatingSingleStoreAndForwarding(){
		# 1. Single-store alloca written in a non-entry block that dominates its load
		#    must be promoted away by AllocaPromoPass.
		local IrModule is m: ();
		local IrFunction is fn: (name: 'DomPromo', retType: IrType:I64);
		fn:addParam(name: '%x', ty: IrType:I64);

		local IrBlock is entry: fn:addBlock(label: 'entry');
		entry:appendAt(inst: IrInst:Alloca(slot: '%v', ty: IrType:I64), line: 0, col: 0);
		entry:appendAt(inst: IrInst:Alloca(slot: '%acc', ty: IrType:I64), line: 0, col: 0);
		entry:appendAt(inst: IrInst:ConstInt(dst: '%z', value: 0), line: 0, col: 0);
		entry:appendAt(inst: IrInst:Store(slot: '%acc', val: '%z', ty: IrType:I64), line: 0, col: 0);
		entry:appendAt(inst: IrInst:Cmp(dst: '%c', op: '>', lhs: '%x', rhs: '%z', ty: IrType:I64), line: 0, col: 0);
		entry:appendAt(inst: IrInst:CondBr(cond: '%c', thenLabel: 'then', elseLabel: 'else'), line: 0, col: 0);

		local IrBlock is thenBlk: fn:addBlock(label: 'then');
		thenBlk:appendAt(inst: IrInst:ConstInt(dst: '%two', value: 2), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:BinOp(dst: '%s', op: '+', lhs: '%x', rhs: '%two', ty: IrType:I64), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:Store(slot: '%v', val: '%s', ty: IrType:I64), line: 0, col: 0);
		# Intra-block store-to-load forwarding on multi-store '%acc'
		thenBlk:appendAt(inst: IrInst:Store(slot: '%acc', val: '%s', ty: IrType:I64), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:Load(dst: '%acc_ld', slot: '%acc', ty: IrType:I64), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:BinOp(dst: '%acc2', op: '+', lhs: '%acc_ld', rhs: '%two', ty: IrType:I64), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:Store(slot: '%acc', val: '%acc2', ty: IrType:I64), line: 0, col: 0);
		thenBlk:appendAt(inst: IrInst:Br(target: 'use_v'), line: 0, col: 0);

		local IrBlock is useV: fn:addBlock(label: 'use_v');
		useV:appendAt(inst: IrInst:Load(dst: '%v_ld', slot: '%v', ty: IrType:I64), line: 0, col: 0);
		useV:appendAt(inst: IrInst:Ret(hasVal: true, val: '%v_ld', ty: IrType:I64), line: 0, col: 0);

		local IrBlock is elseBlk: fn:addBlock(label: 'else');
		elseBlk:appendAt(inst: IrInst:Load(dst: '%acc_end', slot: '%acc', ty: IrType:I64), line: 0, col: 0);
		elseBlk:appendAt(inst: IrInst:Ret(hasVal: true, val: '%acc_end', ty: IrType:I64), line: 0, col: 0);

		m:addFunction(fn: fn);
		AllocaPromoPass():runOnModule(mod: m);

		local String is ll: LlvmEmitter():emitModule(mod: m);
		local Int is fnPos: ll:indexOf(search: 'define i64 @DomPromo(');
		Assert:isTrue(fnPos >= 0);
		local String is fnIr: ll:substring(start: fnPos, end: ll:length());
		# '%v' must be promoted away completely (no alloca, no load)
		Assert:isFalse(fnIr:contains(needle: '%v = alloca'));
		Assert:isFalse(fnIr:contains(needle: 'load i64, ptr %v'));
		# In 'then', '%acc_ld = load i64, ptr %acc' must be forwarded away to '%s'
		Assert:isFalse(fnIr:contains(needle: '%acc_ld = load'));
	}

	Function is testLicmStructHierarchyAliasing(){
		# Struct-hierarchy field aliasing + non-null Ptr param:
		# BoxA#2 and BoxB#2 are unrelated (hoist BoxA#2 load), while SubA inherits BoxA#2 (must NOT hoist).
		local IrModule is m1: ();
		local IrStruct is sBoxA: (name: 'BoxA');
		sBoxA:addField(name: 'type_name', ty: IrType:Ptr);
		sBoxA:addField(name: 'vtable', ty: IrType:Ptr);
		sBoxA:addField(name: 'val', ty: IrType:I64);
		m1:addStruct(s: sBoxA);

		local IrStruct is sBoxB: (name: 'BoxB');
		sBoxB:addField(name: 'type_name', ty: IrType:Ptr);
		sBoxB:addField(name: 'vtable', ty: IrType:Ptr);
		sBoxB:addField(name: 'val', ty: IrType:I64);
		m1:addStruct(s: sBoxB);

		local IrStruct is sSubA: (name: 'SubA');
		sSubA:baseNames:push(item: 'BoxA');
		sSubA:addField(name: 'type_name', ty: IrType:Ptr);
		sSubA:addField(name: 'vtable', ty: IrType:Ptr);
		sSubA:addField(name: 'val', ty: IrType:I64);
		m1:addStruct(s: sSubA);

		local IrFunction is sumFn: (name: 'AliasSum', retType: IrType:I64);
		sumFn:addParam(name: '%p_a', ty: IrType:Ptr);
		sumFn:addParam(name: '%p_b', ty: IrType:Ptr);
		sumFn:addParam(name: '%p_n', ty: IrType:I64);

		local IrBlock is sPre: sumFn:addBlock(label: 'entry');
		sPre:appendAt(inst: IrInst:ConstInt(dst: '%z', value: 0), line: 0, col: 0);
		sPre:appendAt(inst: IrInst:Br(target: 'hdr'), line: 0, col: 0);

		local IrBlock is sHdr: sumFn:addBlock(label: 'hdr');
		sHdr:appendAt(inst: IrInst:Cmp(dst: '%cond', op: '<', lhs: '%z', rhs: '%p_n', ty: IrType:I64), line: 0, col: 0);
		sHdr:appendAt(inst: IrInst:CondBr(cond: '%cond', thenLabel: 'body', elseLabel: 'exit'), line: 0, col: 0);

		local IrBlock is sBody: sumFn:addBlock(label: 'body');
		sBody:appendAt(inst: IrInst:FieldPtr(dst: '%bp', objPtr: '%p_b', structName: 'BoxB', fieldIndex: 2), line: 0, col: 0);
		sBody:appendAt(inst: IrInst:Store(slot: '%bp', val: '%p_n', ty: IrType:I64), line: 0, col: 0);
		sBody:appendAt(inst: IrInst:FieldPtr(dst: '%ap', objPtr: '%p_a', structName: 'BoxA', fieldIndex: 2), line: 0, col: 0);
		sBody:appendAt(inst: IrInst:Load(dst: '%av', slot: '%ap', ty: IrType:I64), line: 0, col: 0);
		sBody:appendAt(inst: IrInst:Br(target: 'hdr'), line: 0, col: 0);

		local IrBlock is sExit: sumFn:addBlock(label: 'exit');
		sExit:appendAt(inst: IrInst:Ret(hasVal: true, val: '%p_n', ty: IrType:I64), line: 0, col: 0);

		m1:addFunction(fn: sumFn);

		# Inherited-field aliasing: mutating BoxA#2 must block hoisting SubA#2 load
		local IrFunction is subFn: (name: 'SubAlias', retType: IrType:I64);
		subFn:addParam(name: '%p_base', ty: IrType:Ptr);
		subFn:addParam(name: '%p_sub', ty: IrType:Ptr);
		subFn:addParam(name: '%p_n', ty: IrType:I64);

		local IrBlock is iPre: subFn:addBlock(label: 'entry');
		iPre:appendAt(inst: IrInst:ConstInt(dst: '%z', value: 0), line: 0, col: 0);
		iPre:appendAt(inst: IrInst:Br(target: 'hdr'), line: 0, col: 0);

		local IrBlock is iHdr: subFn:addBlock(label: 'hdr');
		iHdr:appendAt(inst: IrInst:Cmp(dst: '%cond', op: '<', lhs: '%z', rhs: '%p_n', ty: IrType:I64), line: 0, col: 0);
		iHdr:appendAt(inst: IrInst:CondBr(cond: '%cond', thenLabel: 'body', elseLabel: 'exit'), line: 0, col: 0);

		local IrBlock is iBody: subFn:addBlock(label: 'body');
		iBody:appendAt(inst: IrInst:FieldPtr(dst: '%bp', objPtr: '%p_base', structName: 'BoxA', fieldIndex: 2), line: 0, col: 0);
		iBody:appendAt(inst: IrInst:Store(slot: '%bp', val: '%p_n', ty: IrType:I64), line: 0, col: 0);
		iBody:appendAt(inst: IrInst:FieldPtr(dst: '%sp', objPtr: '%p_sub', structName: 'SubA', fieldIndex: 2), line: 0, col: 0);
		iBody:appendAt(inst: IrInst:Load(dst: '%sv', slot: '%sp', ty: IrType:I64), line: 0, col: 0);
		iBody:appendAt(inst: IrInst:Br(target: 'hdr'), line: 0, col: 0);

		local IrBlock is iExit: subFn:addBlock(label: 'exit');
		iExit:appendAt(inst: IrInst:Ret(hasVal: true, val: '%p_n', ty: IrType:I64), line: 0, col: 0);

		m1:addFunction(fn: subFn);
		IrLicmPass():runOnModule(mod: m1);

		local String is ll: LlvmEmitter():emitModule(mod: m1);
		local Int is sumStart: ll:indexOf(search: 'define i64 @AliasSum(');
		Assert:isTrue(sumStart >= 0);
		local String is sumTail: ll:substring(start: sumStart, end: ll:length());
		local String is sumBody: sumTail:substring(start: 0, end: sumTail:indexOf(search: "\n}\n"));
		local Int is hdrPos: sumBody:indexOf(search: "\nhdr:\n");
		Assert:isTrue(hdrPos >= 0);
		local String is entryPart: sumBody:substring(start: 0, end: hdrPos);
		# Both the GEP and the load of BoxA#2 must be hoisted into entry before 'hdr:'
		Assert:isTrue(entryPart:contains(needle: 'getelementptr inbounds %struct.BoxA'));
		Assert:isTrue(entryPart:contains(needle: '%av = load i64, ptr %ap'));

		local Int is subStart: ll:indexOf(search: 'define i64 @SubAlias(');
		Assert:isTrue(subStart >= 0);
		local String is subTail: ll:substring(start: subStart, end: ll:length());
		local String is subBody: subTail:substring(start: 0, end: subTail:indexOf(search: "\n}\n"));
		local Int is subHdrPos: subBody:indexOf(search: "\nhdr:\n");
		Assert:isTrue(subHdrPos >= 0);
		local String is subEntry: subBody:substring(start: 0, end: subHdrPos);
		# SubA#2 load must NOT be hoisted because BoxA#2 is written in the loop
		Assert:isFalse(subEntry:contains(needle: '%sv = load i64, ptr %sp'));
	}

	Function is testLicmColdBlockSkip(){
		# PanicAnalysis structural isNoReturn + IrLicmPass cold-block skip:
		# An invariant instruction inside a loop block that calls a no-return helper
		# must NOT be hoisted into the loop preheader.
		local IrModule is m2: ();
		local IrFunction is trapFn: (name: 'MyTrap', retType: IrType:Void);
		local IrBlock is trapBb: trapFn:addBlock(label: 'entry');
		trapBb:appendAt(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_panic', argTypes: [], args: []
		), line: 0, col: 0);
		trapBb:appendAt(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void), line: 0, col: 0);
		m2:addFunction(fn: trapFn);

		local IrFunction is loopFn: (name: 'LoopWithTrap', retType: IrType:I64);
		loopFn:addParam(name: '%n', ty: IrType:I64);
		local IrBlock is pre: loopFn:addBlock(label: 'entry');
		pre:appendAt(inst: IrInst:Br(target: 'hdr'), line: 0, col: 0);

		local IrBlock is hdr: loopFn:addBlock(label: 'hdr');
		hdr:appendAt(inst: IrInst:ConstInt(dst: '%z', value: 0), line: 0, col: 0);
		hdr:appendAt(inst: IrInst:Cmp(dst: '%cond', op: '<', lhs: '%n', rhs: '%z', ty: IrType:I64), line: 0, col: 0);
		hdr:appendAt(inst: IrInst:CondBr(cond: '%cond', thenLabel: 'cold', elseLabel: 'back'), line: 0, col: 0);

		local IrBlock is cold: loopFn:addBlock(label: 'cold');
		cold:appendAt(inst: IrInst:ConstInt(dst: '%c42', value: 42), line: 0, col: 0);
		cold:appendAt(inst: IrInst:BinOp(dst: '%inv_cold', op: '+', lhs: '%n', rhs: '%c42', ty: IrType:I64), line: 0, col: 0);
		cold:appendAt(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'MyTrap', argTypes: [], args: []
		), line: 0, col: 0);
		cold:appendAt(inst: IrInst:Ret(hasVal: true, val: '%inv_cold', ty: IrType:I64), line: 0, col: 0);

		local IrBlock is back: loopFn:addBlock(label: 'back');
		back:appendAt(inst: IrInst:Cmp(dst: '%done', op: '==', lhs: '%n', rhs: '%z', ty: IrType:I64), line: 0, col: 0);
		back:appendAt(inst: IrInst:CondBr(cond: '%done', thenLabel: 'exit', elseLabel: 'hdr'), line: 0, col: 0);

		local IrBlock is exitBlk: loopFn:addBlock(label: 'exit');
		exitBlk:appendAt(inst: IrInst:Ret(hasVal: true, val: '%n', ty: IrType:I64), line: 0, col: 0);

		m2:addFunction(fn: loopFn);

		PanicAnalysis:markNoReturn(mod: m2);
		Assert:isTrue(trapFn:isNoReturn);
		Assert:isFalse(loopFn:isNoReturn);

		IrLicmPass():runOnModule(mod: m2);
		# Preheader must NOT contain '%c42' or '%inv_cold'; both must remain inside 'cold'
		Assert:areEqualInt(4, cold:insts:length());
	}
}
