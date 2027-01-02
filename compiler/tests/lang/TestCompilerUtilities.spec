#! specunit: suite
#! Unit tests for extracted compiler utilities (Parser, Loader, Checker, and LLVM backend helpers).

Class of SpecUnitTest is TestCompilerUtilities{
	replace [String] is namespace: ['tests', 'lang'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', [Error, ErrorCode]],
		['base', 'compiler', 'lexer', [Lexer, Token]],
		['base', 'compiler', 'parser', [Parser, ExprParser, TemplateStringExpander]],
		['base', 'plugin', 'specobj', EnumDesugar],
		['base', 'compiler', 'ast', [Expression, ClassInfo, Member, MemberKind, Type, CallData, NamedArg, SemType]],
		['base', 'compiler', 'loader', [Loader, InstanceImportSynthesizer]],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState, TypeAssignability, ThreadingChecker, AccessAndVisibilityChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [ClassAbiHash, IrBlock, IrFunction, IrInst, IrModule, IrType]],
		['base', 'compiler', 'lower', [IrBuilder, IrFnState, ControlFlowCallLowerer, InlineScopeSnapshot, GenericSpecializer]],
		['base', 'plugin', 'specllvm', [LlvmInstEmitter, LlvmStructLayout, LlvmRuntimePrelude]],
		['base', 'compiler', 'opt', [IrInlinePass, OptimizerPipeline]],
		['base', 'sys', [DateTime, SourceLocation]],
		['base', 'sys', [as DateTime(), as File()]]
	];

	replace [Str] is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:DEEP;

	# Regression guard: field defaults must run AFTER synthetic _import_* fields
	# (here _import_DateTime, which itself depends on _import_Time).
	Int is fieldInitYear: DateTime:now():getYear();

	## Verifies TemplateStringExpander hex parsing, Unicode escapes, template holes, and error reporting.
	Function is testTemplateStringExpander(){
		local TemplateStringExpander is exp: ();
		Assert:areEqualInt(0, exp:hexDigitVal(ch: '0'));
		Assert:areEqualInt(10, exp:hexDigitVal(ch: 'a'));
		Assert:areEqualInt(15, exp:hexDigitVal(ch: 'F'));
		Assert:areEqualInt(-1, exp:hexDigitVal(ch: 'g'));

		local Lexer is lex: (source: '');
		local Parser is p: (tokens: lex:tokenize());
		local Token is tok: p:peek();
		local String is escaped: exp:expandEscapesOnly(raw: 'A\u0042\u{43}\n', originTok: tok, parser: p);
		Assert:isFalse(p:hasErrors());
		Assert:areEqualString("ABC\n", escaped);

		local Expression is tpl: exp:expandFancyString(raw: 'hi {{1 + 2}}!', originTok: tok, depth: 0, parser: p);
		Assert:isFalse(p:hasErrors());
		local Boolean is isBin: match(on: tpl, when: [
			Expression:Binary: local Function of Boolean(String is op, Expression is _l, Expression is _r){ return op == '.'; }
		], default: { false });
		Assert:isTrue(isBin);

		# Unterminated hole must report a parser error
		local Parser is pErr: (tokens: Lexer(source: ''):tokenize());
		exp:expandFancyString(raw: 'broken {{1 + 2', originTok: pErr:peek(), depth: 0, parser: pErr);
		Assert:isTrue(pErr:hasErrors());
	}

	## Verifies ExprParser handles operator precedence (1 + 2 * 3 -> Binary('+', 1, Binary('*', 2, 3))).
	Function is testExprParserPrecedence(){
		local [Token] is toks: Lexer(source: '1 + 2 * 3'):tokenize();
		local Parser is p: (tokens: toks);
		local Expression is e: ExprParser(parser: p):parseExpression();
		Assert:isFalse(p:hasErrors());
		local Boolean is ok: match(on: e, when: [
			Expression:Binary: local Function of Boolean(String is op, Expression is _l, Expression is right){
				if { op != '+' } then { return false; }
				return match(on: right, when: [
					Expression:Binary: local Function of Boolean(String is rop, Expression is _rl, Expression is _rr){ return rop == '*'; }
				], default: { false });
			}
		], default: { false });
		Assert:isTrue(ok);
	}

	## Verifies InstanceImportSynthesizer:isFieldFul distinguishes field-ful vs field-less classes.
	Function is testInstanceImportSynthesizerIsFieldFul(){
		local InstanceImportSynthesizer is synth: (loader: Loader());
		local ClassInfo is emptyCls: (name: 'Empty', baseClass: '', members: []);
		Assert:isFalse(synth:isFieldFul(c: emptyCls));

		local Member is heldM: (kind: MemberKind:FIELD, name: 'CONST', modifiers: ['held']);
		local ClassInfo is heldOnlyCls: (name: 'HeldOnly', baseClass: '', members: [heldM]);
		Assert:isFalse(synth:isFieldFul(c: heldOnlyCls));

		local Member is fieldM: (kind: MemberKind:FIELD, name: 'count');
		local ClassInfo is statefulCls: (name: 'Counter', baseClass: '', members: [fieldM]);
		Assert:isTrue(synth:isFieldFul(c: statefulCls));
	}

	## Verifies TypeAssignability implicit root checks and SemType assignability.
	Function is testTypeAssignabilityPrimitivesAndContainers(){
		local TypeChecker is tc: ();
		local TypeAssignability is ta: (tc: tc);
		Assert:isTrue(ta:isImplicitRootClass(name: 'Any'));
		Assert:isTrue(ta:isImplicitRootClass(name: 'Enum'));
		Assert:isFalse(ta:isImplicitRootClass(name: 'MyCustomClass'));
		Assert:isTrue(ta:isAssignableSem(targetSem: SemTypes:INT, sourceSem: SemTypes:INT));
		Assert:isTrue(ta:isAssignableSem(targetSem: SemTypes:ANY, sourceSem: SemTypes:STRING));
		Assert:isFalse(ta:isAssignableSem(targetSem: SemTypes:INT, sourceSem: SemTypes:STRING));
	}

	## Verifies ThreadingChecker identifies immutable/thread-safe capture types.
	Function is testThreadingCheckerSafeCaptureTypes(){
		local TypeChecker is tc: ();
		local ThreadingChecker is th: (tc: tc);
		Assert:isTrue(th:isThreadSafeCaptureSem(st: SemTypes:INT));
		Assert:isTrue(th:isThreadSafeCaptureSem(st: SemTypes:STRING));
		Assert:isTrue(th:isThreadSafeCaptureSem(st: SemTypes:atomicOf(scalar: SemTypes:INT)));
		Assert:isTrue(th:isThreadSafeCaptureSem(st: SemTypes:readOnlyOf(inner: SemTypes:STRING)));
		Assert:isTrue(th:isThreadSafeCaptureSem(st: SemTypes:queueOf(elem: SemTypes:INT)));
	}

	## Verifies AccessAndVisibilityChecker namespace prefix matching and builtin type access.
	Function is testAccessAndVisibilityNamespacePrefix(){
		local TypeChecker is tc: ();
		local AccessAndVisibilityChecker is av: (tc: tc);
		Assert:isTrue(av:namespaceHasPrefix(fullSegs: Array(['base', 'sys', 'thread']), prefixSegs: Array(['base', 'sys'])));
		Assert:isFalse(av:namespaceHasPrefix(fullSegs: Array(['base', 'net']), prefixSegs: Array(['base', 'sys'])));
		Assert:isTrue(av:classHasAccess(className: 'AnyClass', targetName: 'String'));
		Assert:isTrue(av:classHasAccess(className: 'AnyClass', targetName: 'Array'));
	}

	## Verifies LlvmInstEmitter type formatting and C-string global emission.
	Function is testLlvmInstEmitterTypesAndGlobals(){
		local LlvmInstEmitter is em: ();
		Assert:areEqualString('i64', em:llvmType(ty: IrType:I64));
		Assert:areEqualString('double', em:llvmType(ty: IrType:F64));
		Assert:areEqualString('ptr', em:llvmType(ty: IrType:Ptr));
		Assert:areEqualString('void', em:llvmType(ty: IrType:Void));
		local String is g: em:emitCStrGlobal(sym: '@.str.test', val: 'hi');
		Assert:isTrue(g:contains(needle: '@.str.test = private unnamed_addr constant [3 x i8] c"hi\\00"'));
	}

	## Verifies LlvmStructLayout field indexing, LLVM struct type, and constant aggregate formatting.
	Function is testLlvmStructLayoutFormatting(){
		local LlvmStructLayout is lay: LlvmStructLayout:objHeader();
		Assert:areEqualInt(2, lay:fieldCount());
		Assert:areEqualInt(0, lay:fieldIndex(name: 'type_name'));
		Assert:areEqualInt(1, lay:fieldIndex(name: 'vtable'));
		Assert:areEqualInt(-1, lay:fieldIndex(name: 'missing'));
		Assert:areEqualString('{ ptr, ptr }', lay:llvmType());
		Assert:areEqualString('{ ptr, ptr } { ptr @t, ptr @v }', lay:formatConst(values: ['@t', '@v']));
	}

	## Verifies GenericSpecializer type cloning and cached SemType resolution.
	Function is testGenericSpecializerTypeHelpers(){
		local GenericSpecializer is gs: ();
		local Type is inner: gs:makeType(name: 'Int', params: []);
		local Type is boxT: gs:makeType(name: 'Box', params: [inner]);
		local Type is cloned: gs:cloneType(t: boxT);
		Assert:areEqualString('Box', cloned:name);
		Assert:areEqualInt(1, cloned:params:length());
		Assert:areEqualString('Int', cloned:params:get(index: 0):name);
		Assert:areEqualString('String', gs:cachedNamedSemType(name: 'String'):baseName());
	}

	## Verifies synthetic _import_* fields are initialized before user field defaults.
	Function is testInstanceImportInitializedBeforeFieldDefaults(){
		Assert:isTrue(fieldInitYear >= 2020);
		Assert:isTrue(DateTime:now():getYear() >= 2020);
	}

	## Verifies Lexer records an error on unterminated quoted strings at EOF.
	Function is testLexerUnterminatedStringError(){
		local Lexer is lex: (source: "'unterminated");
		lex:tokenize();
		Assert:isTrue(lex:hasErrors());
	}

	## Verifies EnumDesugar safely handles an empty Enum with zero variants.
	Function is testEnumDesugarEmptyEnumSafe(){
		local ClassInfo is emptyEnum: (name: 'EmptyKind', baseClass: 'Enum', members: []);
		local EnumDesugar is desugar: ();
		local ClassInfo is res: desugar:desugarValue(c: emptyEnum, backingType: 'Int');
		Assert:areEqualString('EmptyKind', res:name);
		Assert:areEqualString('Int', res:enumBackingType);
		Assert:areEqualInt(0, res:enumVariantNames:length());
	}

	## Verifies InlineScopeSnapshot preserves IrBuilder:localSemTypes across clear/restore.
	Function is testInlineScopeSnapshotPreservesLocalSemTypes(){
		local IrBuilder is b: ();
		b:localSemTypes:set(key: 'u', value: SemTypes:named(name: 'Int'));
		local InlineScopeSnapshot is snap: InlineScopeSnapshot:captureActive(b: b);
		InlineScopeSnapshot:clearActiveScope(b: b);
		Assert:isFalse(b:localSemTypes:has(key: 'u'));
		snap:restoreActive(b: b);
		Assert:isTrue(b:localSemTypes:has(key: 'u'));
	}

	## Verifies Type:toString() preserves 3+ generic type parameters instead of truncating.
	Function is testTypeToStringThreeGenericParams(){
		local Type is t: (name: 'Triple');
		t:params: [Type(name: 'Int'), Type(name: 'String'), Type(name: 'Boolean')];
		Assert:areEqualString('Triple[Int, String, Boolean]', t:toString());
	}

	## Verifies OptimizerPipeline registers all 19 default passes explicitly and reports live order.
	Function is testOptimizerPipelineExplicitRegistration(){
		local OptimizerPipeline is pipe: (assumeSimd: false);
		Assert:areEqualInt(19, pipe:passes:length());
		local String is names: pipe:passNames();
		Assert:isTrue(names:contains(needle: 'constant-fold'));
		Assert:isTrue(names:contains(needle: 'stack-alloc'));
		Assert:isTrue(names:contains(needle: 'pool-elision'));
		Assert:isTrue(names:contains(needle: 'pool-elision-cleanup'));
		Assert:isTrue(names:contains(needle: 'devirt'));
		Assert:isTrue(names:contains(needle: 'ir-licm'));
		Assert:isTrue(names:contains(needle: 'ir-prune'));
		Assert:isTrue(LlvmRuntimePrelude:definedSymbols():length() >= 45);
	}

	## Verifies IrInlinePass performs 2-level tiny-leaf inlining (outer -> mid -> leaf).
	Function is testIrInlinePassTwoLevelTinyLeaf(){
		local IrModule is mod: ();
		local IrFunction is leaf: (name: 'leafAdd1', retType: IrType:I64);
		leaf:addParam(name: '%x', ty: IrType:I64);
		local IrBlock is lb: leaf:addBlock(label: 'entry');
		lb:append(inst: IrInst:ConstInt(dst: '%one', value: 1));
		lb:append(inst: IrInst:BinOp(dst: '%r', op: '+', lhs: '%x', rhs: '%one', ty: IrType:I64));
		lb:append(inst: IrInst:Ret(hasVal: true, val: '%r', ty: IrType:I64));

		local IrFunction is mid: (name: 'midDouble', retType: IrType:I64);
		mid:addParam(name: '%y', ty: IrType:I64);
		local IrBlock is mb: mid:addBlock(label: 'entry');
		mb:append(inst: IrInst:IrCall(dst: '%a', hasDst: true, retType: IrType:I64, callee: 'leafAdd1', argTypes: [IrType:I64], args: ['%y']));
		mb:append(inst: IrInst:BinOp(dst: '%b', op: '+', lhs: '%a', rhs: '%a', ty: IrType:I64));
		mb:append(inst: IrInst:Ret(hasVal: true, val: '%b', ty: IrType:I64));

		local IrFunction is outer: (name: 'outerFn', retType: IrType:I64);
		outer:addParam(name: '%z', ty: IrType:I64);
		local IrBlock is ob: outer:addBlock(label: 'entry');
		ob:append(inst: IrInst:IrCall(dst: '%res', hasDst: true, retType: IrType:I64, callee: 'midDouble', argTypes: [IrType:I64], args: ['%z']));
		ob:append(inst: IrInst:Ret(hasVal: true, val: '%res', ty: IrType:I64));

		mod:addFunction(fn: leaf);
		mod:addFunction(fn: mid);
		mod:addFunction(fn: outer);

		local IrInlinePass is pass: ();
		pass:runOnModule(mod: mod);

		local Boolean is hasCallLeft: false;
		times outer:blocks:length() { (Int is bi)
			local IrBlock is blk: outer:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args){
						if { callee == 'midDouble' || callee == 'leafAdd1' } then {
							hasCallLeft: true;
						}
					},
					else: {}
				]
			}
		}
		Assert:isFalse(hasCallLeft);
	}

	## Verifies semTypeFromAst distinguishes top-level unions from container union arguments.
	Function is testSemTypeFromAstUnionVsContainer(){
		local TypeChecker is tc: ();
		local Type is unionT: Type:withParams(name: '|', params: [Type(name: 'Int'), Type(name: 'String')]);
		local Type is arrUnionT: Type:withParams(name: 'Array', params: [unionT]);
		Assert:isTrue(tc:semTypeFromAst(t: unionT):isUnion());
		Assert:isFalse(tc:semTypeFromAst(t: arrUnionT):isUnion());
		Assert:isTrue(tc:semTypeFromAst(t: arrUnionT):elemType():isUnion());
	}

	## Verifies InlineScopeSnapshot caller capture/restore uses IrBuilder's single snapshot field.
	Function is testInlineCallerSnapshotRoundTrip(){
		local IrBuilder is b: ();
		b:currentClass: 'OuterCls';
		local InlineScopeSnapshot is snap: InlineScopeSnapshot:captureActive(b: b);
		snap:restoreCaller(b: b);
		local InlineScopeSnapshot is got: InlineScopeSnapshot:captureCaller(b: b);
		Assert:areEqualString('OuterCls', got:cls);
	}

	## Verifies IrFnState save/reset/restore preserves per-function codegen state.
	Function is testIrFnStateRoundTrip(){
		local IrBuilder is b: ();
		b:tmpCounter: 42;
		b:lblCounter: 7;
		local IrFnState is st: b:saveFnState();
		b:resetFnState();
		Assert:areEqualInt(0, b:tmpCounter);
		Assert:areEqualInt(0, b:lblCounter);
		b:restoreFnState(st: st);
		Assert:areEqualInt(42, b:tmpCounter);
		Assert:areEqualInt(7, b:lblCounter);
	}

	## Verifies ControlFlowCallLowerer warns on non-inlined control-flow calls and stays silent on inlined/user calls.
	Function is testControlFlowNonInlineWarning(){
		local IrBuilder is b: ();
		b:currentClass: 'UserCls';
		b:currentSourceFile: 'sample.spec';
		b:currentLine: 12;
		local ControlFlowCallLowerer is cf: ();

		# Non-literal Function arg to repeat -> cannot inline -> warning
		local CallData is nonInl: (
			target: Expression:Unknown,
			name: 'repeat',
			args: [
				NamedArg(name: 'count', value: Expression:NumberLit(1, '1')),
				NamedArg(name: 'action', value: Expression:Ident('body'))
			]
		);
		nonInl:isBareCall: true;
		nonInl:bareProvider: 'base:sysinternal:Loops';
		Assert:isFalse(cf:matches(b: b, expr: Expression:Call(nonInl), call: nonInl));
		Assert:areEqualInt(1, b:warnings:length());
		Assert:isTrue(b:warnings:get(index: 0):contains(needle: "Control-flow call 'repeat' could not be inlined"));

		# User method named 'each' (not Loops provider) -> no warning
		local CallData is userEach: (
			target: Expression:Ident('m'),
			name: 'each',
			args: [NamedArg(name: 'action', value: Expression:Ident('cb'))]
		);
		Assert:isFalse(cf:matches(b: b, expr: Expression:Call(userEach), call: userEach));
		Assert:areEqualInt(1, b:warnings:length());
	}

	## Verifies SemType structural equality across nested paths, generics, unions, wrappers, and functions.
	Function is testSemTypeStructuralEquals(){
		local SemType is outerInner: SemType:Named(path: ['Outer', 'Inner'], params: []);
		local SemType is outerOfInner: SemType:Named(path: ['Outer'], params: [SemTypes:named(name: 'Inner')]);
		Assert:isFalse(outerInner:equals(other: outerOfInner));
		Assert:isTrue(outerInner:equals(other: SemType:Named(path: ['Outer', 'Inner'], params: [])));

		local SemType is p1: SemType:Named(path: ['Pair'], params: [SemTypes:arrayOf(elem: SemTypes:INT), SemTypes:STRING]);
		local SemType is p2: SemType:Named(path: ['Pair'], params: [SemTypes:named(name: 'Array'), SemType:Named(path: ['Int', 'String'], params: [])]);
		Assert:isFalse(p1:equals(other: p2));
		Assert:isTrue(p1:equals(other: SemType:Named(path: ['Pair'], params: [SemTypes:arrayOf(elem: SemTypes:INT), SemTypes:STRING])));

		local SemType is u1: SemTypes:unionOf(members: [SemTypes:STRING, SemTypes:INT]);
		local SemType is u2: SemTypes:unionOf(members: [SemTypes:INT, SemTypes:STRING]);
		Assert:isTrue(u1:equals(other: u2));

		local SemType is roInt: SemTypes:readOnlyOf(inner: SemTypes:INT);
		local SemType is qInt: SemTypes:queueOf(elem: SemTypes:INT);
		local SemType is atInt: SemTypes:atomicOf(scalar: SemTypes:INT);
		Assert:isFalse(roInt:equals(other: qInt));
		Assert:isFalse(roInt:equals(other: atInt));
		Assert:isTrue(roInt:equals(other: SemTypes:readOnlyOf(inner: SemTypes:INT)));

		local SemType is fn1: SemType:FnOf(ret: SemTypes:INT, fnParams: [SemTypes:STRING], hasFnParams: true);
		local SemType is fn2: SemType:FnOf(ret: SemTypes:INT, fnParams: [SemTypes:STRING], hasFnParams: true);
		local SemType is fn3: SemType:FnOf(ret: SemTypes:INT, fnParams: [SemTypes:INT], hasFnParams: true);
		Assert:isTrue(fn1:equals(other: fn2));
		Assert:isFalse(fn1:equals(other: fn3));
	}

	## Verifies structural ThreadScope detection across containers, wrappers, functions, and non-matching names.
	Function is testContainsThreadScopeSem(){
		local TypeChecker is tc: ();
		local SemType is ts: SemTypes:named(name: 'ThreadScope');
		Assert:isTrue(tc:containsThreadScopeSem(st: ts));
		Assert:isTrue(tc:containsThreadScopeSem(st: SemTypes:arrayOf(elem: ts)));
		Assert:isTrue(tc:containsThreadScopeSem(st: SemTypes:mapOf(key: SemTypes:STRING, val: ts)));
		Assert:isTrue(tc:containsThreadScopeSem(st: SemType:Named(path: ['Box'], params: [ts])));
		Assert:isTrue(tc:containsThreadScopeSem(st: SemTypes:readOnlyOf(inner: ts)));
		Assert:isTrue(tc:containsThreadScopeSem(st: SemTypes:fnOf(ret: ts)));
		Assert:isFalse(tc:containsThreadScopeSem(st: SemTypes:named(name: 'ThreadScopeHelper')));
		Assert:isFalse(tc:containsThreadScopeSem(st: SemTypes:INT));
	}

	## Verifies CheckerScopeState snapshot/restore round-trip for flags, return type, and local maps.
	Function is testCheckerScopeStateRoundTrip(){
		local TypeChecker is tc: ();
		tc:currentMethodReturnSem: SemTypes:INT;
		tc:inBranchClosure: true;
		tc:inValueBranch: true;
		tc:currentYieldExpectedSem: SemTypes:STRING;
		tc:inLazyBlock: true;
		tc:localVars:set(key: 'x', value: SemTypes:INT);
		tc:lazyLocalVars:set(key: 'x', value: true);

		local CheckerScopeState is snap: tc:saveScopeState(cloneLocals: true, cloneLazy: true);
		tc:currentMethodReturnSem: SemTypes:BOOLEAN;
		tc:inBranchClosure: false;
		tc:inValueBranch: false;
		tc:currentYieldExpectedSem: SemTypes:EMPTY;
		tc:inLazyBlock: false;
		tc:localVars:set(key: 'inner', value: SemTypes:STRING);
		tc:lazyLocalVars:set(key: 'inner', value: true);

		tc:restoreScopeState(state: snap);
		Assert:isTrue(tc:currentMethodReturnSem:equals(other: SemTypes:INT));
		Assert:isTrue(tc:inBranchClosure);
		Assert:isTrue(tc:inValueBranch);
		Assert:isTrue(tc:currentYieldExpectedSem:equals(other: SemTypes:STRING));
		Assert:isTrue(tc:inLazyBlock);
		Assert:isTrue(tc:localVars:has(key: 'x'));
		Assert:isFalse(tc:localVars:has(key: 'inner'));
		Assert:isTrue(tc:lazyLocalVars:has(key: 'x'));
		Assert:isFalse(tc:lazyLocalVars:has(key: 'inner'));
	}

	## Verifies ErrorCode enum labels/codes and DiagnosticRenderer layout (From, caret, Trace, Note).
	Function is testErrorCodeAndDiagnosticRenderer(){
		Assert:areEqualString('E0100', ErrorCode:LEX_ERROR:value());
		Assert:areEqualString('LexError', ErrorCode:LEX_ERROR:kindLabel());
		Assert:areEqualString('E0200', ErrorCode:SYNTAX_ERROR:value());
		Assert:areEqualString('SyntaxError', ErrorCode:SYNTAX_ERROR:kindLabel());
		Assert:areEqualString('E0300', ErrorCode:LOAD_ERROR:value());
		Assert:areEqualString('LoadError', ErrorCode:LOAD_ERROR:kindLabel());
		Assert:areEqualString('E0400', ErrorCode:TYPE_ERROR:value());
		Assert:areEqualString('TypeError', ErrorCode:TYPE_ERROR:kindLabel());
		Assert:areEqualString('E0500', ErrorCode:CODEGEN_ERROR:value());
		Assert:areEqualString('CodegenError', ErrorCode:CODEGEN_ERROR:kindLabel());

		local String is tmpPath: '/tmp/diag_renderer_test.spec';
		File:fileWrite(path: tmpPath, content: "Class is Demo {\n\tFunction is run() {\n\t\tlocal Int is n: 'bad';\n\t}\n}\n");
		local SourceLocation is loc: (file: tmpPath, line: 3, col: 18, length: 5);
		local Error is err: (
			code: ErrorCode:TYPE_ERROR,
			message: "Type mismatch: cannot assign 'String' to 'Int'.",
			location: loc,
			note: "Convert with `parseInt()` or change `n` to `String`.",
			className: 'Demo',
			methodName: 'run'
		);
		err:addTraceAtFile(className: 'Demo', methodName: 'run', file: tmpPath, line: 3, col: 18);
		err:addTraceAtFile(className: 'Main', methodName: 'init', file: 'Main.spec', line: 10, col: 3);
		local String is rendered: err:format(color: false);
		File:fileRemove(path: tmpPath);

		Assert:isTrue(rendered:contains(needle: "[TypeError E0400] Type mismatch: cannot assign 'String' to 'Int'."));
		Assert:isTrue(rendered:contains(needle: "From: /tmp/diag_renderer_test.spec [3:18] in `Demo:run()`"));
		Assert:isTrue(rendered:contains(needle: "> 3 |     local Int is n: 'bad';"));
		Assert:isTrue(rendered:contains(needle: "^^^^^"));
		Assert:isTrue(rendered:contains(needle: "  Trace:"));
		Assert:isTrue(rendered:contains(needle: "╠ [3:18] `Demo:run()` in `/tmp/diag_renderer_test.spec`"));
		Assert:isTrue(rendered:contains(needle: "╚ [10:3] `Main:init()` in `Main.spec`"));
		Assert:isTrue(rendered:contains(needle: "Note: Convert with `parseInt()` or change `n` to `String`."));
	}

	## Verifies ClassAbiHash invalidates callers when a dependency's ABI changes
	## while staying stable across method-body edits and unrelated extra classes.
	Function is testClassAbiHashDependencyInvalidation(){
		local Member is nsA: (kind: MemberKind:FIELD, name: 'namespace');
		nsA:hasInit: true;
		nsA:initExpr: Expression:ArrayLit(items: [Expression:StringLit(value: 'demo')]);
		local Member is fArgb: (kind: MemberKind:FIELD, name: 'argb', memberType: Type(name: 'Int'));
		local Member is mAlpha: (kind: MemberKind:METHOD, name: 'alpha', memberType: Type(name: 'Int'));
		local ClassInfo is depV1: (name: 'Color', baseClass: '', members: [nsA, fArgb, mAlpha]);

		local Member is usingDep: (kind: MemberKind:FIELD, name: 'using');
		usingDep:hasInit: true;
		usingDep:initExpr: Expression:ArrayLit(items: [
			Expression:ArrayLit(items: [Expression:StringLit(value: 'demo'), Expression:Ident(name: 'Color')])
		]);
		local Member is fCol: (kind: MemberKind:FIELD, name: 'c', memberType: Type(name: 'Color'));
		local ClassInfo is caller: (name: 'Fill', baseClass: '', members: [nsA, usingDep, fCol]);

		local ClassAbiHash is h1: ();
		h1:prepare(classes: [depV1, caller]);
		local String is sigBase: h1:hashClassGroup(clsName: 'cls_demo_Fill', clsGroup: [caller]);

		# Adding an unrelated class in another namespace must not change Fill's ABI hash.
		local Member is nsOther: (kind: MemberKind:FIELD, name: 'namespace');
		nsOther:hasInit: true;
		nsOther:initExpr: Expression:ArrayLit(items: [Expression:StringLit(value: 'other')]);
		local ClassInfo is unrelated: (name: 'Unrelated', baseClass: '', members: [nsOther]);
		local ClassAbiHash is h2: ();
		h2:prepare(classes: [depV1, caller, unrelated]);
		Assert:areEqualString(sigBase, h2:hashClassGroup(clsName: 'cls_demo_Fill', clsGroup: [caller]));

		# Adding a colliding short-name class (other:Color) mangles demo:Color -> demo_Color,
		# so Fill's ABI hash MUST change.
		local ClassInfo is colliding: (name: 'Color', baseClass: '', members: [nsOther]);
		local ClassAbiHash is hCol: ();
		hCol:prepare(classes: [depV1, caller, colliding]);
		Assert:isFalse(sigBase == hCol:hashClassGroup(clsName: 'cls_demo_Fill', clsGroup: [caller]));

		# Adding a field to demo:Color MUST change Fill's ABI hash.
		local Member is fExtra: (kind: MemberKind:FIELD, name: 'label', memberType: Type(name: 'String'));
		local ClassInfo is depV2: (name: 'Color', baseClass: '', members: [nsA, fArgb, fExtra, mAlpha]);
		local ClassAbiHash is h3: ();
		h3:prepare(classes: [depV2, caller]);
		Assert:isFalse(sigBase == h3:hashClassGroup(clsName: 'cls_demo_Fill', clsGroup: [caller]));
	}
}
