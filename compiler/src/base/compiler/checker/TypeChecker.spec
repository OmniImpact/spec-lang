#! Package base:compiler:checker
#! Semantic analysis: the bidirectional type checker.
##
## Core design: `inferExpressionType(expr, expected)` — the expected type
## flows DOWN from the four contextual sites (variable declarations,
## assignments, returns, field initializers) so array/map literals type
## directly from their declared container and no hint state exists. Where
## no expectation exists, the expression infers bottom-up as before.
##
## Type-name conventions (documented in WellKnown):
## containers are written 'Array:X' / 'Map:K:V' / 'List:X' internally, with
## 'Array of X' accepted on input; both void spellings compare via isVoid.

Class is TypeChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];


	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, ClassBindings, NamedArg, ProgramNode, ContractMethod, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', [WellKnown, ErrorText, ErrorCode]],
		['base', 'compiler', 'checker', [TypeError, CheckerScopeState, TypeAssignability, MatchChecker, OverloadResolver, AccessAndVisibilityChecker, ExprTypeInferrer, CallTypeInferrer, ThreadingChecker, StmtAndFlowChecker, InheritanceChecker, AliasingChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'plugin', [PluginRegistry, PluginScopeMap, PluginCheckContext]],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', [SourceLocation, StackFrame]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', as Process()]
	];
	## Registered classes: name -> "true".
	Map of String is registeredClasses: Map();
	ErrorText is errText: ();
	Map of SemType is semTypeCache: Map();
	PluginRegistry is plugins: ();
	PluginScopeMap is pluginScopes: ();

	## Sets the [PluginRegistry] consulted during class and instantiation checks.
	Function is setPlugins(PluginRegistry is plugins){
		:plugins: plugins;
		pluginScopes:setDefault(reg: plugins);
	}

	## Sets the per-source-root [PluginScopeMap] consulted during class and instantiation checks.
	Function is setPluginScopes(PluginScopeMap is scopes){
		pluginScopes: scopes;
		plugins: scopes:defaultPlugins;
	}

	## Builds a narrow [PluginCheckContext] bound to this checker instance.
	Function of PluginCheckContext is pluginContext(){
		return PluginCheckContext(
			addErrorFn: local Function(Int is ln, String is msg){ :addError(line: ln, msg: msg); },
			findClassFn: local Function of ClassInfo(String is name){ return :findClass(name: name); },
			isImplicitRootFn: local Function of Boolean(String is name){ return :isImplicitRootClass(name: name); },
			isImmutableClassFn: local Function of Boolean(String is name){ return :isImmutableClass(name: name); }
		);
	}

	## the per-scope nested-type map — bare
	## nested-class name -> ';'-joined qualified identities visible in
	## [nestedScopeFor]. Built once per scope (own nested classes, the
	## as-imported classes' nested classes, the base lattice), cleared and
	## rebuilt when the scope changes; the per-reference cost is one
	## lookup.
	Map of Array of String is nestedScopeMap: Map();

	## The scope [nestedScopeMap] was built for ('' initially).
	String is nestedScopeFor: '';

	## All enum type names in the program.
	Map of String is allEnumNames: Map();

	## Enum variant name -> parent enum name.
	Map of String is allEnumVariants: Map();

	## String-backed enum names.
	Map of String is allStringBackedEnums: Map();

	## Local variables in the current scope: name -> semantic type.
	Map of SemType is localVars: Map();
	Map of SemType is narrowedVars: Map();
	Map of Int is movedVars: Map();
	Map of String is movedTargets: Map();
	Map of Boolean is aliasedVars: Map();
	Map of Boolean is closureMutatedLocals: Map();
	Map of Int is localVarLoopDepth: Map();
	Map of Int is lockBorrowedVars: Map();
	Map of Boolean is lockOuterVars: Map();
	Int is lockWithDepth: 0;

	## Field types of the current class: name -> semantic type.
	Map of SemType is fieldTypes: Map();

	## Fields of the current class not yet definitely assigned in init.
	Map of String is unassignedFields: Map();

	## Source line, column, and span length of the expression currently being checked.
	Int is currentLine: 0;
	Int is currentCol: 0;
	Int is currentLength: 0;

	## Whether the method being checked carries `merge`.
	Boolean is currentMethodIsMerge: false;

	## Whether a held field's initializer is being checked: no instance
	## context exists (no self, no instance fields, no implicit-self
	## calls), and same-class held references would deadlock the
	## once-guards.
	Boolean is inHeldInit: false;

	## Whether a held function's body is being checked: the same
	## no-instance rule as held initializers, but same-class held
	## references are fine (the call triggers the other member's lazy
	## construction on demand — no deadlock).
	Boolean is inHeldFunction: false;
	Int is loopDepth: 0;
	Boolean is inLoopArgClosure: false;
	Boolean is inSyncScopeClosure: false;
	## When true (during lazy generic rehydration in Stage 3), skip re-annotating
	## default parameter expressions on already-checked / already-specialized classes.
	Boolean is skipAnnotateSkippedDefaults: false;

	## True while a held body infers the TARGET of a function-variable
	## invocation (self:missing()): the closure call never touches the
	## instance, so the no-instance error does not apply
	## The resolution hook's missing branch.
	Boolean is inHeldFnVarTarget: false;

	## Name of the method being checked (forward resolution).
	String is currentMethodName: '';

	## Whether a forward statement was seen in the current method.
	Boolean is forwardSeen: false;

	## Anonymous-function nesting depth (forwards are top-level only).
	Int is anonDepth: 0;
	# inside a Conditional branch-closure argument —
	# its body inlines into the enclosing method, so returns flow to the
	# method's return type, not the closure's.
	Boolean is inBranchClosure: false;

	## Exhaustiveness verdict of the most recent rooted match-arms check;
	## reset by [CallTypeInferrer:inferMatchCall] before each match check so
	## it never carries a stale verdict across calls.
	Boolean is lastMatchExhaustive: false;

	## Class currently being analyzed.
	String is currentClassName: '';
	String is currentImportMapFor: '';
	Map of String is currentImportMap: Map();
	Map of ClassInfo is classByQual: Map();
	Map of Array of String is nsToClasses: Map();
	Map of ClassInfo is classByBare: Map();
	Map of ClassInfo is classByFloor: Map();
	Map of ClassInfo is classByNested: Map();
	Map of Array of ClassInfo is classesByFile: Map();
	Map of Boolean is accessGrantCache: Map();
	Map of String is returnCallerCache: Map();
	ClassInfo is currentClassDef: (name: '', baseClass: '', members: []);

	## Source file of the class currently being analyzed.
	String is currentSourceFile: '';

	## Return type of the method currently being checked.
	SemType is currentMethodReturnSem: SemTypes:EMPTY;

	## the anon-fn node whose body is being checked
	## (the Kotlin write-back target for void-declared closures).
	Expression is currentAnonNode: Expression:Unknown;

	## inside a value-yielding branch's then/otherwise
	## closure (the call site expects a value).
	Boolean is inValueBranch: false;

	## checking the last statement of a value-yielding
	## branch closure — its return establishes the branch's yield type.
	Boolean is checkingValueYield: false;

	## the expected type of the value-yielding branch
	## being checked — flows into its yields so nested branch calls type in
	## context.
	SemType is currentYieldExpectedSem: SemTypes:EMPTY;

	## True while checking the body of a `lazy({ ... })` initializer:
	## external locals and instance fields are read-only inside it.
	Boolean is inLazyBlock: false;

	## Local variables declared inside the current `lazy({ ... })` block,
	## which may be freely mutated within that block.
	Map of Boolean is lazyLocalVars: Map();

	## Method-level generic templates discovered during type checking (`Owner:method -> tpName`),
	## their grounding status (`Owner:method -> true`), and their declaring source locations.
	Map of String is genericMethodTemplates: Map();
	Map of Boolean is groundedGenericMethods: Map();
	Map of Int is genericMethodLines: Map();
	Map of String is genericMethodFiles: Map();
	Map of Boolean is currentMethodTypeParams: Map();

	## Accumulated type errors.
	[TypeError] is errors: [];

	## Per-class error slices populated by parallel workers for deterministic merge.
	Map[Int, [TypeError]] is workerClassErrors: Map();

	## All class definitions in the program (nested included).
	local [ClassInfo] is programClasses: [];

	## Well-known names (builtin types, sentinels).
	WellKnown is names: ();

	## The shared floor-class classification (emission + call contracts).
	ClassBindings is bindings: ();
	local TypeAssignability is hAssign;
	local AccessAndVisibilityChecker is hAccess;
	local InheritanceChecker is hInherit;
	local OverloadResolver is hOverload;
	local ExprTypeInferrer is hExpr;
	local ThreadingChecker is hThread;
	local StmtAndFlowChecker is hStmt;
	local MatchChecker is hMatch;
	AliasingChecker is hAlias;
	local Map of Boolean is methodPurityCache: Map();
	local Map of Boolean is immutableClassCache: Map();


	replace Function is init(){
		programClasses: [];
		registeredClasses: Map();
		allEnumNames: Map();
		allEnumVariants: Map();
		allStringBackedEnums: Map();
		genericMethodTemplates: Map();
		groundedGenericMethods: Map();
		genericMethodLines: Map();
		genericMethodFiles: Map();
		currentMethodTypeParams: Map();
		localVars: Map();
		movedVars: Map();
		movedTargets: Map();
		aliasedVars: Map();
		closureMutatedLocals: Map();
		localVarLoopDepth: Map();
		fieldTypes: Map();
		unassignedFields: Map();
		nestedScopeMap: Map();
		nestedScopeFor: '';
		currentLine: 0;
		currentSourceFile: '';
		hAssign: TypeAssignability(tc: :);
		hAccess: AccessAndVisibilityChecker(tc: :);
		hInherit: InheritanceChecker(tc: :);
		hOverload: OverloadResolver(tc: :);
		hExpr: ExprTypeInferrer(tc: :);
		hThread: ThreadingChecker(tc: :);
		hStmt: StmtAndFlowChecker(tc: :);
		hMatch: MatchChecker(tc: :);
		hAlias: AliasingChecker(tc: :);
		methodPurityCache: Map();
		immutableClassCache: Map();
	}

	## Records a type error with provenance.
	##
	## @param line: Source line number.
	## @param msg: Diagnostic message.
	## Captures a scoped snapshot of per-closure / per-branch / per-class checker state.
	##
	## @param cloneLocals: When true, snapshots and restores [localVars].
	## @param cloneLazy: When true, deep-clones and restores [lazyLocalVars].
	## @param saveLazyRef: When true, saves the [lazyLocalVars] map reference for swap-and-restore.
	## @param saveFieldsRef: When true, saves the [fieldTypes] map reference for swap-and-restore.
	## @param saveClassContext: When true, snapshots [currentClassName], [currentClassDef], [fieldTypes], and [unassignedFields].
	## @return: Snapshot passed to [restoreScopeState].
	Function of CheckerScopeState is saveScopeState(
		Boolean is cloneLocals: false,
		Boolean is cloneLazy: false,
		Boolean is saveLazyRef: false,
		Boolean is saveFieldsRef: false,
		Boolean is saveClassContext: false
	){
		local CheckerScopeState is st: ();
		st:currentMethodReturnSem: currentMethodReturnSem;
		st:currentAnonNode: currentAnonNode;
		st:checkingValueYield: checkingValueYield;
		st:inBranchClosure: inBranchClosure;
		st:inValueBranch: inValueBranch;
		st:currentYieldExpectedSem: currentYieldExpectedSem;
		st:inLazyBlock: inLazyBlock;
		st:inHeldInit: inHeldInit;
		st:inHeldFunction: inHeldFunction;
		st:loopDepth: loopDepth;
		st:inLoopArgClosure: inLoopArgClosure;
		st:inSyncScopeClosure: inSyncScopeClosure;
		local Map of SemType is nvCopy: Map();
		narrowedVars:keys():each(action: local Function(String is k){
			nvCopy:set(key: k, value: narrowedVars:get(key: k, default: SemTypes:EMPTY));
		});
		st:narrowedVars: nvCopy;
		if { cloneLocals } then {
			local Map of SemType is lvCopy: Map();
			localVars:keys():each(action: local Function(String is k){
				lvCopy:set(key: k, value: localVars:get(key: k, default: SemTypes:EMPTY));
			});
			st:localVars: lvCopy;
			local Map of Int is ldCopy: Map();
			localVarLoopDepth:keys():each(action: local Function(String is k){
				ldCopy:set(key: k, value: localVarLoopDepth:get(key: k, default: 0));
			});
			st:localVarLoopDepth: ldCopy;
			st:restoreLocals: true;
		}
		if { cloneLazy } then {
			local Map of Boolean is lzCopy: Map();
			lazyLocalVars:keys():each(action: local Function(String is k){
				lzCopy:set(key: k, value: true);
			});
			st:lazyLocalVars: lzCopy;
			st:restoreLazy: true;
		} else {
			if { saveLazyRef } then {
				st:lazyLocalVars: lazyLocalVars;
				st:restoreLazy: true;
			}
		}
		if { saveClassContext } then {
			st:currentClassName: currentClassName;
			st:currentClassDef: currentClassDef;
			local Map of SemType is ftCopy: Map();
			fieldTypes:keys():each(action: local Function(String is k){
				ftCopy:set(key: k, value: fieldTypes:get(key: k, default: SemTypes:EMPTY));
			});
			st:fieldTypes: ftCopy;
			local Map of String is ufCopy: Map();
			unassignedFields:keys():each(action: local Function(String is k){
				ufCopy:set(key: k, value: unassignedFields:getString(key: k));
			});
			st:unassignedFields: ufCopy;
			st:restoreClassContext: true;
			st:restoreFields: true;
		} else {
			if { saveFieldsRef } then {
				st:fieldTypes: fieldTypes;
				st:restoreFields: true;
			}
		}
		return st;
	}

	## Restores checker state captured by [saveScopeState].
	##
	## @param state: Snapshot returned by [saveScopeState].
	Function is restoreScopeState(CheckerScopeState is state){
		currentMethodReturnSem: state:currentMethodReturnSem;
		currentAnonNode: state:currentAnonNode;
		checkingValueYield: state:checkingValueYield;
		inBranchClosure: state:inBranchClosure;
		inValueBranch: state:inValueBranch;
		currentYieldExpectedSem: state:currentYieldExpectedSem;
		inLazyBlock: state:inLazyBlock;
		inHeldInit: state:inHeldInit;
		inHeldFunction: state:inHeldFunction;
		loopDepth: state:loopDepth;
		inLoopArgClosure: state:inLoopArgClosure;
		inSyncScopeClosure: state:inSyncScopeClosure;
		narrowedVars: state:narrowedVars;
		if { state:restoreLocals } then {
			localVars: state:localVars;
			localVarLoopDepth: state:localVarLoopDepth;
		}
		if { state:restoreLazy } then {
			lazyLocalVars: state:lazyLocalVars;
		}
		if { state:restoreFields } then {
			fieldTypes: state:fieldTypes;
		}
		if { state:restoreClassContext } then {
			currentClassName: state:currentClassName;
			currentClassDef: state:currentClassDef;
			unassignedFields: state:unassignedFields;
		}
	}

	## Updates the active source span from [expr] when it carries line coordinates.
	Function is setExprSpan(Expression is expr){
		if { expr:line > 0 } then {
			currentLine: expr:line;
			currentCol: expr:col;
			currentLength: expr:length;
		}
	}

	Function is addError(Int is line, String is msg, Int is col: 0, Int is length: 0, ErrorCode is code: ErrorCode:TYPE_ERROR, String is note: ''){
		local Int is effCol: if({ col > 0 }, { col }, { currentCol });
		local Int is effLen: if({ length > 0 }, { length }, { currentLength });
		local TypeError is te: (
			code: code,
			line: line,
			message: msg,
			col: effCol,
			length: effLen,
			file: currentSourceFile,
			className: currentClassName,
			methodName: currentMethodName,
			note: note
		);
		if { currentClassName != '' || currentMethodName != '' } then {
			te:trace:add(item: StackFrame(
				location: SourceLocation(file: currentSourceFile, line: line, col: effCol),
				className: currentClassName,
				methodName: currentMethodName
			));
		}
		errors:push(item: te);
	}

	## True when the name is one of the two void spellings.
	##
	## True when the name is a primitive type name (not a class).
	##
	## @param t: Type name.
	## @return: true per the [Primitive] vocabulary.
	Function of Boolean is isPrimitive(String is t){
		return Primitive:of(t) != Primitive:NONE;
	}

	## True when [t] is an unboxed machine scalar primitive.
	Function of Boolean is isScalarPrimitive(String is t){
		return isPrimitive(t: t);
	}

	## True when [cls] (and every loaded subclass) has zero non-init instance field mutations
	## and every instance field is structurally value-safe.
	Function of Boolean is isImmutableClass(String is name, Map of Boolean is visited: Map()){
		if { name == '' } then { return false; }
		if { name == 'String' || name == 'Str' || name == 'StrView' } then { return true; }
		if { isSimpleEnumName(name: name) } then { return true; }
		local Boolean is topCall: visited:keys():length() == 0;
		if { immutableClassCache:has(key: name) } then {
			return immutableClassCache:get(key: name, default: false);
		}
		if { visited:has(key: name) } then { return false; }
		local ClassInfo is cls: findClass(name: name);
		if { cls:name == '' || cls:declKind == 'Interface' || cls:declKind == 'Partial' } then {
			if { topCall } then { immutableClassCache:set(key: name, value: false); }
			return false;
		}
		if { cls:isValueType } then {
			if { topCall } then { immutableClassCache:set(key: name, value: true); }
			return true;
		}
		visited:set(key: name, value: true);
		if { !isClassBodyImmutable(cls: cls, visited: visited) } then {
			if { topCall } then { immutableClassCache:set(key: name, value: false); }
			return false;
		}
		local Boolean is basesOk: true;
		each cls:baseClasses { (String is bn)
			if { basesOk && bn != '' && bn != 'Object' && bn != 'Class' && bn != 'Any' && bn != 'Form' } then {
				local ClassInfo is bCls: findClass(name: bn);
				if { bCls:name != '' && bCls:declKind != 'Interface' && bCls:declKind != 'Partial' && !isClassBodyImmutable(cls: bCls, visited: visited) } then {
					basesOk: false;
				}
			}
		}
		if { !basesOk } then {
			if { topCall } then { immutableClassCache:set(key: name, value: false); }
			return false;
		}
		local Boolean is subsOk: true;
		each programClasses { (ClassInfo is sub)
			if { subsOk && sub:name != '' && sub:name != cls:name && isSubclassOf(subName: sub:name, baseName: cls:name) } then {
				if { !isClassBodyImmutable(cls: sub, visited: visited) } then {
					subsOk: false;
				}
			}
		}
		if { topCall } then { immutableClassCache:set(key: name, value: subsOk); }
		return subsOk;
	}

	local Function of Boolean is isClassBodyImmutable(ClassInfo is cls, Map of Boolean is visited){
		local Map of Boolean is instFields: Map();
		local Boolean is ok: true;
		each cls:members { (Member is m)
			if { ok && m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
				local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
				if { !isMeta } then {
					if { !m:hasModifier(kw: Keyword:LOCAL) } then {
						ok: false;
					} else {
						instFields:set(key: m:name, value: true);
						local Type is ft: m:memberType;
						local Boolean is fieldSafe: ft:isScalarPrimitive() || ft:isReadOnly()
							|| isImmutableClass(name: ft:name, visited: visited);
						if { !fieldSafe } then { ok: false; }
					}
				}
			}
		}
		if { !ok } then { return false; }
		each cls:members { (Member is m)
			if { ok && m:kind == MemberKind:METHOD && m:name != 'init' && !m:hasModifier(kw: Keyword:HELD) } then {
				if { m:body:length() > 0 } then {
					if { stmtsMutateInstanceField(stmts: m:body, instFields: instFields) } then {
						ok: false;
					}
				} else if { cls:bodiesOmitted && !m:isAbstract && (m:cachedPurity == 2 || m:cachedPurity == 0) } then {
					ok: false;
				}
			}
		}
		return ok;
	}

	local Function of Boolean is stmtsMutateInstanceField([Statement] is stmts, Map of Boolean is instFields){
		local Boolean is mutated: false;
		each stmts { (Statement is st)
			if { !mutated } then {
				match st when [
					Statement:Assign: local Function(Expression is tgt, Expression is _v){
						match tgt when [
							Expression:Ident: local Function(String is nm){
								if { instFields:has(key: nm) } then { mutated: true; }
							},
							Expression:Path: local Function([String] is segs){
								if { segs:length() >= 2 && segs:get(index: 0) == names:selfIdent() } then { mutated: true; }
							},
							Expression:FieldAccess: local Function(Expression is faTgt, String is _f){
								match faTgt when [
									Expression:Ident: local Function(String is nm){
										if { nm == names:selfIdent() } then { mutated: true; }
									}
								] default {}
							}
						] default {}
					},
					Statement:Expr: local Function(Expression is e){
						if { exprMutatesInstanceField(expr: e, instFields: instFields) } then { mutated: true; }
					}
				] default {}
			}
		}
		return mutated;
	}

	local Function of Boolean is exprMutatesInstanceField(Expression is expr, Map of Boolean is instFields){
		local Boolean is mutated: false;
		match expr when [
			Expression:Unary: local Function(String is op, Expression is operand){
				if { op == '++' || op == '--' || op == 'post++' || op == 'post--' } then {
					match operand when [
						Expression:Ident: local Function(String is nm){
							if { instFields:has(key: nm) } then { mutated: true; }
						},
						Expression:Path: local Function([String] is segs){
							if { segs:length() >= 2 && segs:get(index: 0) == names:selfIdent() } then { mutated: true; }
						},
						Expression:FieldAccess: local Function(Expression is faTgt, String is _f){
							match faTgt when [
								Expression:Ident: local Function(String is nm){
									if { nm == names:selfIdent() } then { mutated: true; }
								}
							] default {}
						}
					] default {}
				}
			},
			Expression:Call: local Function(CallData is call){
				each call:args { (NamedArg is na)
					if { !mutated && exprMutatesInstanceField(expr: na:value, instFields: instFields) } then { mutated: true; }
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				if { stmtsMutateInstanceField(stmts: body, instFields: instFields) } then { mutated: true; }
			}
		] default {}
		return mutated;
	}

	## True when [st] is a class/interface implementing the structural core contract [ifaceName]
	## (e.g. `Equatable`, `Comparable`, `Stringable`).
	Function of Boolean is implementsCoreInterface(SemType is st, String is ifaceName){
		local SemType is u: st:unwrapReadOnly();
		if { u:isEmpty() || u:isAny() || u:isPrimitive() } then { return false; }
		local String is bn: u:baseName();
		if { bn == '' } then { return false; }
		if { bn == ifaceName || isSubclassOf(subName: bn, baseName: ifaceName) } then { return true; }
		local ClassInfo is cls: findClass(name: bn);
		if { cls:name == '' } then { return false; }
		local Boolean is found: false;
		local [String] is queue: [cls:name];
		local Map of Boolean is seen: Map();
		seen:set(key: cls:name, value: true);
		local Int is qi: 0;
		while { qi < queue:length() && !found } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is curCls: findClass(name: cur);
			each curCls:baseClasses { (String is bc)
				local String is bcRoot: if({ bc:contains(needle: '__') }, {
					bc:substring(start: 0, end: bc:indexOf(search: '__', default: bc:length()))
				}, { bc });
				if { bc == ifaceName || bcRoot == ifaceName } then {
					found: true;
				} else if { !seen:has(key: bc) } then {
					seen:set(key: bc, value: true);
					queue:push(item: bc);
				}
			}
		}
		return found;
	}

	## True when [t] is a builtin primitive, Any, Function, or core string class name.
	Function of Boolean is isBuiltinTypeName(String is t){
		return isPrimitive(t: t) || t == names:anyName() || t == names:fnName()
			|| t == names:stringName() || t == names:strName();
	}

	Function of Boolean is isSignedInt(String is t){
		local Primitive is p: Primitive:of(t);
		return p == Primitive:INT || p == Primitive:INT8 || p == Primitive:INT16 || p == Primitive:INT32 || p == Primitive:INT128 || p == Primitive:ISIZE;
	}

	Function of Boolean is isUnsignedInt(String is t){
		local Primitive is p: Primitive:of(t);
		return p == Primitive:BYTE || p == Primitive:UINT8 || p == Primitive:UINT16
			|| p == Primitive:UINT32 || p == Primitive:UINT64 || p == Primitive:UINT128
			|| p == Primitive:USIZE || p == Primitive:RUNE;
	}

	Function of Boolean is isFloatType(String is t){
		local Primitive is p: Primitive:of(t);
		return p == Primitive:FLOAT || p == Primitive:FLOAT32;
	}

	Function of Boolean is isIntLike(String is t){
		return :isSignedInt(t: t) || :isUnsignedInt(t: t);
	}

	Function of Boolean is isNumericType(String is t){
		return :isIntLike(t: t) || :isFloatType(t: t);
	}

	## Formats a [Type] descriptor for a variable or field (preserving
	## "Function:RetType").
	##
	## @param t: Type descriptor.
	## @return: Type name string.
	Function of String is formatVarTypeString(Type is t){
		if { t:isReadOnly() || t:isQueue() || t:isAtomic() || t:isLocked() } then {
			return :semTypeFromAst(t: t):toKey();
		}
		if { t:name == names:fnName() } then {
			if { t:hasFnParams } then {
				return :semTypeFromAst(t: t):toKey();
			}
			if { t:params:length() > 0 } then {
				local Type is ret: if({ t:params:length() >= 2 }, { t:params:get(index: 1) }, { t:params:get(index: 0) });
				local String is retStr: :formatTypeString(t: ret);
				return if({ retStr != '' && retStr != names:voidName() }, { ('Function:' . retStr):intern() }, { 'Function' });
			}
			return 'Function';
		}
		return :formatTypeString(t: t);
	}

	## Expands omitted defaulted generic type arguments on [t] using the target
	## class's declared [typeParamDefaults] (e.g. `Map of Int` -> `Map[String, Int]`,
	## `Result of String` -> `Result[String, Any]`).
	local Function of [Type] is expandAstTypeParams(Type is t){
		if { t:params:length() == 0 } then {
			return t:params;
		}
		local ClassInfo is cls: :findClass(name: t:name);
		if { cls:name != '' && cls:typeParamDefaults:length() > 0 && t:params:length() < cls:typeParams:length() } then {
			return cls:expandTypeArgs(supplied: t:params);
		}
		return t:params;
	}

	## Formats a [Type] descriptor into the internal colon form
	## (Array:X, Map:K:V); Function formats to its return type.
	##
	## @param t: Type descriptor.
	## @return: Type name string.
	Function of String is formatTypeString(Type is t){
		local String is baseName: t:name;
		if { baseName == '|' } then {
			return :semTypeFromAst(t: t):toKey();
		}
		if { baseName == names:fnName() } then {
			if { t:params:length() > 0 } then {
				local Type is ret: if({ t:params:length() >= 2 }, { t:params:get(index: 1) }, { t:params:get(index: 0) });
				if { ret:name == names:fnName() } then {
					return :formatVarTypeString(t: ret);
				}
				return :formatTypeString(t: ret);
			}
			return names:voidName();
		}
		local [Type] is expParams: :expandAstTypeParams(t: t);
		if { expParams:length() == 1 } then {
			local Type is p0: expParams:get(index: 0);
			# the stamp vocabulary repeats — the
			# interning collapses the retained copies to one object.
			return (baseName . ':' . :formatVarTypeString(t: p0)):intern();
		}
		if { expParams:length() >= 2 } then {
			local Array of String is parts: Array();
			parts:add(item: baseName);
			local Int is pi: 0;
			while { pi < expParams:length() } {
				parts:add(item: :formatVarTypeString(t: expParams:get(index: pi)));
				pi++;
			}
			return parts:join(separator: ':'):intern();
		}
		return baseName;
	}

	Function of Int is strListIndexOf([String] is xs, String is target){
		local Int is i: 0;
		while { i < xs:length() } {
			if { xs:get(index: i) == target } then { return i; }
			i++;
		}
		return -1;
	}

	Function of Boolean is strListHas([String] is xs, String is target){
		return :strListIndexOf(xs: xs, target: target) >= 0;
	}

	## Converts an AST [Type] into a cached [SemType], reusing [semTypeCache]
	## for 0-param types so repeated class names share one arena node.
	Function of SemType is semTypeFromAst(Type is t){
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return SemTypes:readOnlyOf(inner: :semTypeFromAst(t: t:params:get(index: 0)));
		}
		if { t:isQueue() && t:params:length() >= 1 } then {
			return SemTypes:queueOf(elem: :semTypeFromAst(t: t:params:get(index: 0)));
		}
		if { t:isAtomic() && t:params:length() >= 1 } then {
			return SemTypes:atomicOf(scalar: :semTypeFromAst(t: t:params:get(index: 0)));
		}
		if { t:isLocked() && t:params:length() >= 1 } then {
			return SemTypes:lockedOf(inner: :semTypeFromAst(t: t:params:get(index: 0)));
		}
		if { t:name == '' } then { return SemTypes:EMPTY; }
		if { t:name == '|' } then {
			local [SemType] is umems: [];
			times t:params:length() { (Int is i)
				umems:push(item: :semTypeFromAst(t: t:params:get(index: i)));
			}
			return SemTypes:unionOf(members: umems);
		}
		if { t:isFunction() && t:hasFnParams } then {
			local SemType is retSem: SemTypes:EMPTY;
			if { t:params:length() > 0 } then {
				local Type is rAst: if({ t:params:length() >= 2 }, { t:params:get(index: 1) }, { t:params:get(index: 0) });
				retSem: :semTypeFromAst(t: rAst);
			}
			local [SemType] is fpSems: [];
			times t:fnParams:length() { (Int is fi)
				fpSems:push(item: :semTypeFromAst(t: t:fnParams:get(index: fi)));
			}
			return SemTypes:fnSig(ret: retSem, fnParams: fpSems);
		}
		if { t:params:length() == 0 } then {
			local SemType is cached: semTypeCache:get(key: t:name, default: SemTypes:EMPTY);
			if { !cached:isEmpty() } then {
				return cached;
			}
			local SemType is namedS: SemTypes:named(name: t:name);
			semTypeCache:set(key: t:name, value: namedS);
			return namedS;
		}
		local [Type] is expParams: :expandAstTypeParams(t: t);
		local [SemType] is ps: [];
		times expParams:length() { (Int is i)
			ps:push(item: :semTypeFromAst(t: expParams:get(index: i)));
		}
		return SemTypes:namedWithParams(name: t:name, params: ps);
	}

	## Copies structured [SemType] back onto an AST [Type] node in place.
	Function is writeBackAstType(Type is dst, SemType is src){
		local Type is ast: src:toAstType();
		dst:name: ast:name;
		dst:params: ast:params;
		dst:fnParams: ast:fnParams;
		dst:hasFnParams: ast:hasFnParams;
		dst:kind: ast:kind;
	}

	## Converts an AST [Type] into a cached [SemType], unwrapping `Function of R`
	## to its return type `R` (or `Void`) to match member/expression return semantics.
	Function of SemType is semReturnTypeFromAst(Type is t){
		if { t:name == names:fnName() } then {
			if { t:params:length() > 0 } then {
				local Type is ret: if({ t:params:length() >= 2 }, { t:params:get(index: 1) }, { t:params:get(index: 0) });
				return :semTypeFromAst(t: ret);
			}
			return SemTypes:named(name: names:voidName());
		}
		return :semTypeFromAst(t: t);
	}

	## Substitutes [cls]'s generic type parameters in [rawSem] using [typeArgs].
	Function of SemType is substituteSemType(SemType is rawSem, ClassInfo is cls, [SemType] is typeArgs){
		local [String] is tps: cls:typeParams;
		if { tps:length() == 0 || typeArgs:length() == 0 } then {
			return rawSem;
		}
		local Map of SemType is subst: Map();
		local Int is i: 0;
		while { i < tps:length() && i < typeArgs:length() } {
			subst:set(key: tps:get(index: i), value: typeArgs:get(index: i));
			i++;
		}
		return rawSem:substitute(subst: subst);
	}

	local Function of SemType is matchInitArgForTypeParam(Parameter is p, Int is pIdx, Boolean is directMatch, CallData is call){
		local Int is posIdx: 0;
		while { posIdx < call:args:length() } {
			local NamedArg is a: call:args:get(index: posIdx);
			if { (p:name != '' && a:name == p:name) || (a:name == '' && posIdx == pIdx) } then {
				local SemType is aSem: a:value:getSemType();
				if { directMatch && !aSem:isEmpty() && !aSem:isAny() } then { return aSem; }
				if { !directMatch && aSem:baseName() == p:paramType:name && aSem:isGeneric() } then {
					local SemType is elemS: aSem:elemType();
					if { !elemS:isEmpty() && !elemS:isAny() } then { return elemS; }
				}
			}
			posIdx++;
		}
		return SemTypes:EMPTY;
	}

	local Function of SemType is inferTypeParamFromInitArgs(String is tpName, Member is initMem, CallData is call){
		local Int is pIdx: 0;
		while { pIdx < initMem:params:length() } {
			local Parameter is p: initMem:params:get(index: pIdx);
			local Boolean is directMatch: p:paramType:name == tpName;
			local Boolean is wrappedMatch: !directMatch && p:paramType:isGeneric() && p:paramType:elemType():name == tpName;
			if { directMatch || wrappedMatch } then {
				local SemType is found: matchInitArgForTypeParam(p: p, pIdx: pIdx, directMatch: directMatch, call: call);
				if { !found:isEmpty() } then { return found; }
			}
			pIdx++;
		}
		return SemTypes:EMPTY;
	}

	## Infers the grounded generic [SemType] for a constructor call `C:init(...)`
	## from contextual expectation and/or argument types.
	Function of SemType is inferGenericInitSem(String is baseClassName, SemType is targetSem, Member is initMem, CallData is call, SemType is expSem){
		local ClassInfo is cls: :findClass(name: baseClassName);
		if { cls:name == '' || cls:typeParams:length() == 0 } then {
			return targetSem;
		}
		local [SemType] is emptyExp: [];
		local [SemType] is expParams: if({ expSem:baseName() == cls:name }, { expSem:allArgs() }, { emptyExp });
		local [SemType] is resolvedArgs: [];
		local Boolean is allResolved: true;
		times cls:typeParams:length() { (Int is tpIdx)
			local String is tpName: cls:typeParams:get(index: tpIdx);
			local SemType is argSem: if({ expParams:length() > tpIdx }, { expParams:get(index: tpIdx) }, { SemTypes:EMPTY });
			if { argSem:isEmpty() || argSem:isAny() } then {
				argSem: inferTypeParamFromInitArgs(tpName: tpName, initMem: initMem, call: call);
			}
			if { argSem:isEmpty() || argSem:isAny() } then {
				allResolved: false;
			} else {
				resolvedArgs:push(item: argSem);
			}
		}
		if { allResolved && resolvedArgs:length() == cls:typeParams:length() } then {
			return SemTypes:namedWithParams(name: cls:name, params: resolvedArgs);
		}
		if { expSem:baseName() == cls:name && expParams:length() > 0 } then {
			return expSem;
		}
		return targetSem;
	}


	local Function is collectUsingEntry(
		[Expression] is segs,
		ClassInfo is cls,
		Int is mLine,
		Map of String is out,
		Boolean is checkDup
	){
		local String is nsJoined: '';
		local Array of String is bareNames: Array();
		local Array of String is aliasKeys: Array();
		local Array of String is aliasOrigs: Array();
		times segs:length() { (Int is si)
			local Expression is seg: segs:get(index: si);
			match seg when [
				Expression:StringLit: local Function(String is s){
					if { s != '*' } then {
						nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
					}
				},
				Expression:Ident: local Function(String is s){
					bareNames:add(item: s);
				},
				Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
					match ctarget when [
						Expression:Ident: local Function(String is orig){
							if { orig != '' && calias != '' } then {
								aliasKeys:add(item: calias);
								aliasOrigs:add(item: orig);
							}
						}
					] default {}
				},
				Expression:UsingAs: local Function(String is className, [NamedArg] is args){
					if { seg:usingAsAlias == '' } then {
						bareNames:add(item: className);
					}
				},
				Expression:ArrayLit: local Function([Expression] is grpItems){
					times grpItems:length() { (Int is gi)
						local Expression is gseg: grpItems:get(index: gi);
						match gseg when [
							Expression:Ident: local Function(String is gs){
								bareNames:add(item: gs);
							},
							Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
								match ctarget when [
									Expression:Ident: local Function(String is orig){
										if { orig != '' && calias != '' } then {
											aliasKeys:add(item: calias);
											aliasOrigs:add(item: orig);
										}
									}
								] default {}
							},
							Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
								if { gseg:usingAsAlias == '' } then {
									bareNames:add(item: gclassName);
								}
							}
						] default {}
					}
				}
			] default {}
		}
		if { bareNames:length() == 0 && aliasKeys:length() == 0 && nsJoined != '' && nsToClasses:has(key: nsJoined) } then {
			local Array of String is pkgClasses: nsToClasses:get(key: nsJoined, default: Array());
			local String is selfNs: cls:namespaceJoined();
			pkgClasses:each(action: local Function(String is pkgClsName){
				if { !(nsJoined == selfNs && pkgClsName == cls:name) } then {
					local String is qKey: "{{nsJoined}}:{{pkgClsName}}";
					if { out:has(key: pkgClsName) } then {
						local String is prevQ: out:getString(key: pkgClsName);
						if { checkDup && prevQ != qKey } then {
							:addError(line: mLine, msg: "Ambiguous import of '{{pkgClsName}}' in '{{cls:name}}': both '{{prevQ}}' and '{{qKey}}' are imported without aliases.");
						}
					} else {
						out:set(key: pkgClsName, value: qKey);
					}
				}
			});
		}
		local Int is ai: 0;
		while { ai < aliasKeys:length() } {
			local String is ak: aliasKeys:get(index: ai);
			local String is ao: aliasOrigs:get(index: ai);
			local String is aqKey: if({ nsJoined != '' }, { nsJoined . ':' . ao }, { ao });
			if { !out:has(key: ak) } then {
				out:set(key: ak, value: aqKey);
			}
			ai++;
		}
		local Int is bi: 0;
		while { bi < bareNames:length() } {
			local String is bname: bareNames:get(index: bi);
			local String is qKey: if({ nsJoined != '' }, { nsJoined . ':' . bname }, { bname });
			if { out:has(key: bname) } then {
				local String is prevQ: out:getString(key: bname);
				if { checkDup && prevQ != qKey } then {
					:addError(line: mLine, msg: "Ambiguous import of '{{bname}}' in '{{cls:name}}': both '{{prevQ}}' and '{{qKey}}' are imported without aliases.");
				}
			} else {
				out:set(key: bname, value: qKey);
			}
			bi++;
		}
	}

	## Collects bare-name -> qualified-name ('ns:Class') mappings from [cls]'s `using` declaration.
	## When [checkDup] is true, emits an error if two different namespaces bind the same bare name without aliases.
	Function is collectUsingBindings(ClassInfo is cls, Map of String is out, Boolean is checkDup, Map of Boolean is visited: Map()){
		local String is clsKey: :classLookupKey(cls: cls);
		if { visited:has(key: clsKey) } then { return; }
		visited:set(key: clsKey, value: true);
		local Boolean is hasReplaceUsing: false;
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				if { m:hasModifier(kw: Keyword:REPLACE) } then {
					hasReplaceUsing: true;
				}
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									collectUsingEntry(segs: segs, cls: cls, mLine: m:line, out: out, checkDup: checkDup);
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			mi++;
		}
		if { !hasReplaceUsing } then {
			each cls:baseClasses { (String is baseName)
				local ClassInfo is bCls: :findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					:collectUsingBindings(cls: bCls, out: out, checkDup: false, visited: visited);
				}
			}
		}
	}

	Function of String is importQualifiedFor(ClassInfo is cls, String is bareName){
		if { cls:name == '' } then { return ''; }
		local String is curKey: "{{cls:namespaceJoined()}}:{{cls:name}}";
		if { currentImportMapFor != curKey } then {
			currentImportMap: Map();
			currentImportMapFor: curKey;
			:collectUsingBindings(cls: cls, out: currentImportMap, checkDup: false);
		}
		return currentImportMap:getString(key: bareName);
	}

	Function of String is currentImportQualified(String is bareName){
		return :importQualifiedFor(cls: currentClassDef, bareName: bareName);
	}

	## Collects nested class definitions from a statement tree.
	##
	## @param stmt: The statement to walk.
	## @param acc: Output array.
	Function is collectClassesFromStatement(Statement is stmt, [ClassInfo] is acc){
		match stmt when [
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				:collectClasses(c: nestedClass, acc: acc);
			},
			else: {}
		]
	}

	## Collects a class and all nested definitions into the flat registry.
	##
	## @param c: The class to collect.
	## @param acc: Output array.
	Function is collectClasses(ClassInfo is c, [ClassInfo] is acc){
		acc:push(item: c);
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			match m:kind when [
				MemberKind:CLASS: {
					:collectClasses(c: m:nestedClass, acc: acc);
				},
				MemberKind:METHOD: {
					times m:body:length() { (Int is sbi)
						:collectClassesFromStatement(stmt: m:body:get(index: sbi), acc: acc);
					}
				},
				else: {}
			]
		}
	}

	## Validates one class's instance imports (as-form using entries,
	## §2.1): the target must be a loaded non-enum class, and
	## v1 restricts the form to field-less classes with no constructor
	## arguments — the elided dispatch covers the whole known migration
	## surface; the synthetic-field form is deferred. At most one import
	## per class name (E2, E3).
	##
	## @param classDef: Class definition.
	Function is checkInstanceImports(ClassInfo is classDef){
		local Map of String is seen: Map();
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local [Expression] is asEntries: [];
									times segs:length() { (Int is si)
										local Expression is seg: segs:get(index: si);
										match seg when [
											Expression:UsingAs: local Function(String is _cn, [NamedArg] is _a){
												asEntries:push(item: seg);
											},
											Expression:ArrayLit: local Function([Expression] is grp){
												times grp:length() { (Int is gi)
													local Expression is g: grp:get(index: gi);
													match g when [
														Expression:UsingAs: local Function(String is _gcn, [NamedArg] is _ga){
															asEntries:push(item: g);
														}
													] default {}
												}
											}
										] default {}
									}
									times asEntries:length() { (Int is aei)
										local Expression is ae: asEntries:get(index: aei);
										local String is asName: '';
										local String is asAlias: ae:usingAsAlias;
										match ae when [
											Expression:UsingAs: local Function(String is className, [NamedArg] is _args){
												asName: className;
											}
										] default {}
										if { asName != '' } then {
											local String is seenKey: if({ asAlias != '' }, { asAlias }, { asName });
											if { seen:has(key: seenKey) } then {
												:addError(line: m:line, msg: errText:errDuplicateInstanceImport(className: classDef:name, asName: seenKey));
											} else {
												seen:set(key: seenKey, value: 'true');
												local ClassInfo is target: :findClass(name: asName);
												if { target:name != '' } then {
													if { target:baseClass == names:enumHeader() } then {
														:addError(line: m:line, msg: errText:errCannotInstanceImportEnum(asName: asName));
													} else {
														if { target:typeParams:length() > 0 } then {
															:addError(line: m:line, msg: 'Generic classes cannot be instance-imported yet (§10).');
														}
													}
												}
											}
										}
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			mi++;
		}
	}

	## Collects the instance-import target names of one class.
	##
	## @param classDef: Class definition.
	## @return: The as-form target class names, declaration order.
	Function of Array of String is instanceImportTargets(ClassInfo is classDef){
		local Array of String is out: Array();
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						times items:length() { (Int is ii)
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									times segs:length() { (Int is si)
										match segs:get(index: si) when [
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												out:add(item: className);
											},
											Expression:ArrayLit: local Function([Expression] is grp){
												times grp:length() { (Int is gi)
													match grp:get(index: gi) when [
														Expression:UsingAs: local Function(String is gClassName, [NamedArg] is _ga){
															out:add(item: gClassName);
														}
													] default {}
												}
											}
										] default {}
									}
								}
							] default {}
						}
					}
				] default {}
			}
		}
		return out;
	}

	## Verifies the instance-import graph is a DAG (E4):
	## A importing as B and B importing as A would recurse construction
	## forever at first init. DFS with gray/black coloring.
	Function is checkInstanceImportGraph(){
		local Map of String is color: Map();
		times programClasses:length() { (Int is pci)
			:visitImportNode(c: programClasses:get(index: pci), color: color, path: '');
		}
	}

	## One DFS visit of the import graph.
	##
	## @param c: Class being visited.
	## @param color: Node states ('g' in progress, 'b' done).
	## @param path: Cycle-report prefix.
	Function is visitImportNode(ClassInfo is c, Map of String is color, String is path){
		local String is state: color:getString(key: c:name);
		if { state == 'b' } then {
			return;
		}
		if { state == 'g' } then {
			:addError(line: 0, msg: errText:errInstanceImportCycle(cycle: path . c:name));
			return;
		}
		color:set(key: c:name, value: 'g');
		local Array of String is targets: :instanceImportTargets(classDef: c);
		targets:each(action: local Function(String is t){
			local ClassInfo is next: :findClass(name: t);
			if { next:name != '' } then {
				:visitImportNode(c: next, color: color, path: path . c:name . ' -> ');
			}
		});
		color:set(key: c:name, value: 'b');
	}

	## Shares frozen read-only Phase 1 tables from the coordinating TypeChecker
	## into a parallel Pass 2 worker instance.
	Function is shareFrozenTables(
		[ClassInfo] is progClasses,
		Map of String is regClasses,
		Map of String is enumNames,
		Map of String is enumVariants,
		Map of String is strEnums
	){
		programClasses: progClasses;
		:rebuildClassIndex();
		registeredClasses: regClasses;
		allEnumNames: enumNames;
		allEnumVariants: enumVariants;
		allStringBackedEnums: strEnums;
	}

	## Pre-resolves cross-class-visible method signature annotations
	## (`evaluate`/`iteration` Boolean return types) so all method signatures
	## are immutable before parallel Pass 2.
	local Function is resolveMethodSignaturePrepass([ClassInfo] is classes){
		times classes:length() { (Int is ci)
			local ClassInfo is c: classes:get(index: ci);
			times c:members:length() { (Int is mi)
				local Member is m: c:members:get(index: mi);
				if { m:kind == MemberKind:METHOD } then {
					local SemType is rSem: :semReturnTypeFromAst(t: m:memberType);
					if { rSem:isEmpty() || rSem:isVoid() } then {
						if { m:name == ContractMethod:EVALUATE:value() || m:name == ContractMethod:ITERATION:value() } then {
							m:memberType: Type(name: 'Boolean');
						}
					}
				}
			}
		}
	}

	local Function is runPhase1(ProgramNode is program){
		errors: [];
		local [ClassInfo] is flattened: [];
		times program:classes:length() { (Int is pci)
			:collectClasses(c: program:classes:get(index: pci), acc: flattened);
		}
		# the same-named inner classes
		# under DIFFERENT enclosing classes are distinct by qualified
		# identity — the ambiguity moves to the reference (the provider
		# walk names the providers). The duplicate WITHIN one outer stays
		# the declaration error.
		local Map of String is innerSeen: Map();
		local Int is fi: 0;
		while { fi < flattened:length() } {
			local ClassInfo is c: flattened:get(index: fi);
			if { c:outerName != '' } then {
				local String is innerKey: "{{c:namespaceJoined()}}:{{c:qualifiedName()}}";
				if { innerSeen:has(key: innerKey) } then {
					local String is msg: "Inner class '{{c:qualifiedName()}}' is declared more than once in '{{c:outerName}}'; rename one.";
					:addError(line: c:line, msg: msg);
				} else {
					innerSeen:set(key: innerKey, value: c:outerName);
				}
			}
			fi++;
		}
		times flattened:length() { (Int is pi)
			flattened:get(index: pi):precomputeCaches();
		}
		programClasses: flattened;
		:rebuildClassIndex();

		registeredClasses: Map();
		allEnumNames: Map();
		allEnumVariants: Map();
		allStringBackedEnums: Map();
		genericMethodTemplates: Map();
		groundedGenericMethods: Map();
		genericMethodLines: Map();
		genericMethodFiles: Map();
		currentMethodTypeParams: Map();

		# Builtin container types resolve like primitives: their methods
		# work with or without an import (the container branches
		# were unconditional). When the declaration is loaded its real
		# signatures apply; when not, calls resolve to the container type.
		local Array of String is builtinNames: Array(['Array', 'Map', 'Table', 'List', 'String', 'Function']);
		builtinNames:each(action: local Function(String is bn){
			registeredClasses:set(key: bn, value: bn);
		});
		fi: 0;
		while { fi < flattened:length() } {
			local ClassInfo is c: flattened:get(index: fi);
			local String is cFull: c:fullQualifiedName();
			if { c:outerName == '' } then {
				registeredClasses:set(key: c:name, value: c:name);
			} else {
				registeredClasses:set(key: c:qualifiedName(), value: c:qualifiedName());
			}
			if { cFull != c:name && cFull != c:qualifiedName() } then {
				registeredClasses:set(key: cFull, value: cFull);
			}
			if { c:baseClass == names:enumHeader() && !bindings:isClassModelEnum(c: c) } then {
				local String is enumKey: :classLookupKey(cls: c);
				allEnumNames:set(key: enumKey, value: 'true');
				times c:members:length() { (Int is mi)
					local Member is m: c:members:get(index: mi);
					# The namespace declaration is metadata, not a variant.
					local Boolean is isArrayInit: false;
					if { m:hasInit } then {
						match m:initExpr when [
							Expression:ArrayLit: local Function([Expression] is items){
								isArrayInit: true;
							}
						] default {}
					}
					if { !isArrayInit } then {
						allEnumVariants:set(key: m:name, value: c:name);
						if { m:memberType:name == names:stringName() } then {
							allStringBackedEnums:set(key: enumKey, value: 'true');
						}
					}
				}
			}
			fi++;
		}

		# E2/E3: validate as-form instance imports per class.
		if { !skipAnnotateSkippedDefaults } then {
			fi: 0;
			while { fi < flattened:length() } {
				local ClassInfo is c1: flattened:get(index: fi);
				if { !c1:skipBodyCheck } then {
					:checkInstanceImports(classDef: c1);
					:collectUsingBindings(cls: c1, out: Map(), checkDup: true);
				}
				fi++;
			}
			# E4: the instance-import graph must be a DAG.
			:checkInstanceImportGraph();
			# §I.1: overload legality across all classes.
			:checkOverloadLegality();
		}

		# Pass 1: Inheritance contract validation & type propagation
		fi: 0;
		while { fi < flattened:length() } {
			local ClassInfo is c2: flattened:get(index: fi);
			if { !c2:skipBodyCheck } then {
				:checkInheritance(classDef: c2);
			}
			fi++;
		}
	}

	local Function is checkUngroundedGenericMethods(){
		local Array of String is gmKeys: genericMethodTemplates:keys();
		gmKeys:each(action: local Function(String is gmKey){
			if { !groundedGenericMethods:has(key: gmKey) } then {
				local Array of String is gmParts: gmKey:split(delimiter: ':');
				local String is mName: if({ gmParts:length() >= 2 }, { gmParts:get(index: gmParts:length() - 1) }, { gmKey });
				local String is ownerName: if({ gmParts:length() >= 2 }, { gmKey:substring(start: 0, end: gmKey:length() - mName:length() - 1) }, { gmKey });
				local ClassInfo is ownerCls: :findClass(name: ownerName);
				local Array of String is nsSegs: ownerCls:namespaceSegments();
				local Boolean is isStdlibOwner: nsSegs:length() > 0 && nsSegs:get(index: 0) == 'base';
				if { !isStdlibOwner && !ownerCls:skipBodyCheck } then {
					local String is tpName: genericMethodTemplates:getString(key: gmKey);
					local Int is ln: genericMethodLines:get(key: gmKey, default: 0);
					local String is savedFile: currentSourceFile;
					currentSourceFile: genericMethodFiles:getString(key: gmKey);
					:addError(line: ln, msg: "Generic method '{{ownerName}}:{{mName}}' (type parameter '{{tpName}}') is defined but never grounded by any concrete call.");
					currentSourceFile: savedFile;
				}
			}
		});
	}

	Function of [TypeError] is checkProgram(ProgramNode is program){
		:runPhase1(program: program);

		# Pass 2: Full expression type inference & AST annotation
		times program:classes:length() { (Int is ci)
			:checkClass(classDef: program:classes:get(index: ci));
		}

		:checkUngroundedGenericMethods();
		return errors;
	}

	local Function of [[Int]] is partitionClassesLpt(ProgramNode is program, Int is nWorkers){
		local Int is nCls: program:classes:length();
		local [Int] is sortedIdx: [];
		times nCls { (Int is idx0)
			sortedIdx:push(item: idx0);
		}
		range 1 nCls { (Int is si)
			local Int is keyIdx: sortedIdx:get(index: si);
			local ClassInfo is kCls: program:classes:get(index: keyIdx);
			local Int is keyW: if({ kCls:skipBodyCheck }, { 1 }, { kCls:members:length() * 8 + 8 });
			local Int is sj: si - 1;
			local Boolean is shifting: true;
			while { sj >= 0 && shifting } {
				local ClassInfo is jCls: program:classes:get(index: sortedIdx:get(index: sj));
				local Int is jW: if({ jCls:skipBodyCheck }, { 1 }, { jCls:members:length() * 8 + 8 });
				if { jW < keyW } then {
					sortedIdx:set(index: sj + 1, item: sortedIdx:get(index: sj));
					sj: sj - 1;
				} else {
					shifting: false;
				}
			}
			sortedIdx:set(index: sj + 1, item: keyIdx);
		}
		local [[Int]] is buckets: [];
		local [Int] is bucketWeights: [];
		repeat nWorkers {
			local [Int] is emptyBucket: [];
			buckets:push(item: emptyBucket);
			bucketWeights:push(item: 0);
		}
		times nCls { (Int is pi)
			local Int is ci: sortedIdx:get(index: pi);
			local ClassInfo is pCls: program:classes:get(index: ci);
			local Int is wVal: if({ pCls:skipBodyCheck }, { 1 }, { pCls:members:length() * 8 + 8 });
			local Int is bestW: 0;
			local Int is bestLoad: bucketWeights:get(index: 0);
			range 1 nWorkers { (Int is bi)
				local Int is curLoad: bucketWeights:get(index: bi);
				if { curLoad < bestLoad } then {
					bestLoad: curLoad;
					bestW: bi;
				}
			}
			buckets:get(index: bestW):push(item: ci);
			bucketWeights:set(index: bestW, item: bestLoad + wVal);
		}
		return buckets;
	}

	local Function of Task of TypeChecker is spawnCheckWorker(
		ThreadScope is scope,
		[Int] is myBucket,
		[ClassInfo] is progClasses,
		Map of String is regClasses,
		Map of String is enumNames,
		Map of String is enumVariants,
		Map of String is strEnums,
		[ClassInfo] is topClasses,
		PluginScopeMap is scopesIn,
		Boolean is skipDefaults: false
	){
		local >>[Int]<< is myIdxQ: ();
		myIdxQ:push(item: myBucket);
		local >>[ClassInfo]<< is progQ: ();
		progQ:push(item: progClasses);
		local >>Map of String<< is regQ: ();
		regQ:push(item: regClasses);
		local >>Map of String<< is enumQ: ();
		enumQ:push(item: enumNames);
		local >>Map of String<< is enumVarQ: ();
		enumVarQ:push(item: enumVariants);
		local >>Map of String<< is strEnumQ: ();
		strEnumQ:push(item: strEnums);
		local >>[ClassInfo]<< is topQ: ();
		topQ:push(item: topClasses);
		local >>PluginScopeMap<< is scopeQ: ();
		scopeQ:push(item: scopesIn);
		return scope:spawnTyped(task: local Function of TypeChecker(){
			local TypeChecker is wTc: ();
			wTc:skipAnnotateSkippedDefaults: skipDefaults;
			wTc:setPluginScopes(scopes: scopeQ:pop(default: PluginScopeMap()));
			wTc:shareFrozenTables(
				progClasses: progQ:pop(default: []),
				regClasses: regQ:pop(default: Map()),
				enumNames: enumQ:pop(default: Map()),
				enumVariants: enumVarQ:pop(default: Map()),
				strEnums: strEnumQ:pop(default: Map())
			);
			local [Int] is myIndicesLocal: myIdxQ:pop(default: []);
			local [ClassInfo] is topClassesLocal: topQ:pop(default: []);
			times myIndicesLocal:length() { (Int is k)
				local Int is clsIdx: myIndicesLocal:get(index: k);
				local Int is errStart: wTc:errors:length();
				wTc:checkClass(classDef: topClassesLocal:get(index: clsIdx));
				local Int is errEnd: wTc:errors:length();
				if { errEnd > errStart } then {
					local [TypeError] is slice: [];
					range errStart errEnd { (Int is ei)
						slice:push(item: wTc:errors:get(index: ei));
					}
					wTc:workerClassErrors:set(key: clsIdx, value: slice);
				}
			}
			return wTc;
		});
	}

	## Type-checks [program] with Pass 2 (per-class body inference & annotation)
	## parallelized across [threads] workers inside [scope]. Errors and generic
	## method grounding are merged in deterministic class order.
	Function of [TypeError] is checkProgramScoped(ProgramNode is program, ThreadScope is scope, Int is threads: 1){
		local Int is nCls: program:classes:length();
		if { threads <= 1 || nCls <= 1 } then {
			return :checkProgram(program: program);
		}

		:runPhase1(program: program);
		:resolveMethodSignaturePrepass(classes: programClasses);

		local [ClassInfo] is topClasses: [];
		times nCls { (Int is tci)
			topClasses:push(item: program:classes:get(index: tci));
		}
		Process:mapFreeze(m: registeredClasses);
		Process:mapFreeze(m: allEnumNames);
		Process:mapFreeze(m: allEnumVariants);
		Process:mapFreeze(m: allStringBackedEnums);
		pluginScopes:freeze();

		local Int is nWorkers: if({ threads < nCls }, { threads }, { nCls });
		local [[Int]] is buckets: partitionClassesLpt(program: program, nWorkers: nWorkers);

		local [Task of TypeChecker] is workerTasks: [];
		local Int is w: 0;
		while { w < nWorkers } {
			workerTasks:push(item: spawnCheckWorker(
				scope: scope,
				myBucket: buckets:get(index: w),
				progClasses: programClasses,
				regClasses: registeredClasses,
				enumNames: allEnumNames,
				enumVariants: allEnumVariants,
				strEnums: allStringBackedEnums,
				topClasses: topClasses,
				scopesIn: pluginScopes,
				skipDefaults: skipAnnotateSkippedDefaults
			));
			w++;
		}

		local Map[Int, [TypeError]] is allClassErrs: Map();
		local [TypeError] is emptyErrs: [];
		times workerTasks:length() { (Int is wi)
			local TypeChecker is doneTc: workerTasks:get(index: wi):await();
			local Array of Int is errKeys: doneTc:workerClassErrors:keys();
			errKeys:each(action: local Function(Int is ck){
				allClassErrs:set(key: ck, value: doneTc:workerClassErrors:get(key: ck, default: emptyErrs));
			});
			local Array of String is tKeys: doneTc:genericMethodTemplates:keys();
			tKeys:each(action: local Function(String is tk){
				genericMethodTemplates:set(key: tk, value: doneTc:genericMethodTemplates:getString(key: tk));
				genericMethodLines:set(key: tk, value: doneTc:genericMethodLines:get(key: tk, default: 0));
				genericMethodFiles:set(key: tk, value: doneTc:genericMethodFiles:getString(key: tk));
			});
			local Array of String is gKeys: doneTc:groundedGenericMethods:keys();
			gKeys:each(action: local Function(String is gk){
				groundedGenericMethods:set(key: gk, value: true);
			});
			doneTc:cleanup();
		}

		times nCls { (Int is mi)
			if { allClassErrs:has(key: mi) } then {
				local [TypeError] is clsErrs: allClassErrs:get(key: mi, default: emptyErrs);
				times clsErrs:length() { (Int is cei)
					errors:push(item: clsErrs:get(index: cei));
				}
			}
		}

		:checkUngroundedGenericMethods();
		return errors;
	}

	## Releases semantic maps, scopes, and caches after type checking completes.
	Function is cleanup(){
		registeredClasses: Map();
		nestedScopeMap: Map();
		allEnumNames: Map();
		allEnumVariants: Map();
		allStringBackedEnums: Map();
		programClasses: [];
		localVars: Map();
		movedVars: Map();
		movedTargets: Map();
		aliasedVars: Map();
		closureMutatedLocals: Map();
		localVarLoopDepth: Map();
		fieldTypes: Map();
		unassignedFields: Map();
		currentClassDef: ClassInfo(name: '', baseClass: '', members: []);
		genericMethodTemplates: Map();
		groundedGenericMethods: Map();
		genericMethodLines: Map();
		genericMethodFiles: Map();
		currentMethodTypeParams: Map();
		classByQual: Map();
		nsToClasses: Map();
		classByBare: Map();
		classByFloor: Map();
		classByNested: Map();
		classesByFile: Map();
		accessGrantCache: Map();
		returnCallerCache: Map();
		semTypeCache: Map();
		workerClassErrors: Map();
		errors: [];
	}

	# --- Delegators to extracted checker subsystems ---

	Function is rebuildClassIndex(){
		hAssign:rebuildClassIndex();
	}

	Function of ClassInfo is findClass(String is name){
		return hAssign:findClass(name: name);
	}

	Function of String is classLookupKey(ClassInfo is cls){
		return hAssign:classLookupKey(cls: cls);
	}

	## Scope-aware check for whether [name] resolves to a simple (non-class-model) enum.
	Function of Boolean is isSimpleEnumName(String is name){
		if { name == '' } then { return false; }
		local ClassInfo is cls: :findClass(name: name);
		if { cls:name != '' } then {
			return allEnumNames:has(key: :classLookupKey(cls: cls));
		}
		return allEnumNames:has(key: name);
	}

	## Scope-aware check for whether [name] resolves to a String-backed simple enum.
	Function of Boolean is isStringBackedEnumName(String is name){
		if { name == '' } then { return false; }
		local ClassInfo is cls: :findClass(name: name);
		if { cls:name != '' } then {
			return allStringBackedEnums:has(key: :classLookupKey(cls: cls));
		}
		return allStringBackedEnums:has(key: name);
	}

	## Scope-aware check for whether [name] is a registered class or alias.
	Function of Boolean is isRegisteredClassName(String is name){
		if { name == '' } then { return false; }
		if { registeredClasses:has(key: name) } then { return true; }
		local ClassInfo is cls: :findClass(name: name);
		return cls:name != '';
	}

	Function of String is directImportQualifiedFor(ClassInfo is cls, String is bareName){
		return hAssign:directImportQualifiedFor(cls: cls, bareName: bareName);
	}

	Function of ClassInfo is findBaseClass(ClassInfo is childCls, String is baseName){
		return hAssign:findBaseClass(childCls: childCls, baseName: baseName);
	}

	Function of Boolean is isSubclassOf(String is subName, String is baseName, Map of String is visited: Map()){
		return hAssign:isSubclassOf(subName: subName, baseName: baseName, visited: visited);
	}

	Function of Boolean is isImplicitRootClass(String is name){
		return hAssign:isImplicitRootClass(name: name);
	}

	Function is collectUserAncestors(String is className, Map of String is visited: Map(), Array of String is acc){
		hAssign:collectUserAncestors(className: className, visited: visited, acc: acc);
	}

	Function of SemType is unifyArrayElementTypes([SemType] is elemTypes){
		return hAssign:unifyArrayElementTypes(elemTypes: elemTypes);
	}

	Function of Boolean is isAssignableSem(SemType is targetSem, SemType is sourceSem){
		return hAssign:isAssignableSem(targetSem: targetSem, sourceSem: sourceSem);
	}

	Function of String is memberLookupRoot(String is className){
		return hAssign:memberLookupRoot(className: className);
	}

	Function of Member is lookupAnyMember(String is className, String is methodName){
		return hAssign:lookupAnyMember(className: className, methodName: methodName);
	}

	Function of Member is lookupEnumVariant(String is enumName, String is variantName){
		return hAssign:lookupEnumVariant(enumName: enumName, variantName: variantName);
	}

	Function of SemType is lookupFieldSemType(SemType is recvSem, String is fieldName){
		return hAssign:lookupFieldSemType(recvSem: recvSem, fieldName: fieldName);
	}

	Function of SemType is lookupMethodReturnSem(SemType is recvSem, String is methodName){
		return hAssign:lookupMethodReturnSem(recvSem: recvSem, methodName: methodName);
	}

	Function of Boolean is isNonEmptyMatchDefault(Expression is expr){
		return hMatch:isNonEmptyMatchDefault(expr: expr);
	}

	Function of SemType is checkMatchArmYield(Expression is val, SemType is expected){
		return hMatch:checkMatchArmYield(val: val, expected: expected);
	}

	Function of SemType is checkUnionMatchArms(SemType is subjSem, Expression is arms, SemType is expected, Expression is defaultArm, Boolean is hasDefault){
		return hMatch:checkUnionMatchArms(subjSem: subjSem, arms: arms, expected: expected, defaultArm: defaultArm, hasDefault: hasDefault);
	}

	Function of SemType is checkMatchArms(
		Expression is subj,
		Expression is arms,
		SemType is expected,
		Expression is defaultArm,
		Boolean is hasDefault,
		Boolean is hasExplicitDefault: false
	){
		return hMatch:checkMatchArms(
			subj: subj,
			arms: arms,
			expected: expected,
			defaultArm: defaultArm,
			hasDefault: hasDefault,
			hasExplicitDefault: hasExplicitDefault
		);
	}

	Function of SemType is checkPredicateArms(Expression is arms, SemType is expected, Expression is defaultArm, Boolean is hasDefault){
		return hMatch:checkPredicateArms(arms: arms, expected: expected, defaultArm: defaultArm, hasDefault: hasDefault);
	}

	Function is checkCallArguments(Expression is callExpr){
		hOverload:checkCallArguments(callExpr: callExpr);
	}

	Function is checkVariadicInitRequiredFields(ClassInfo is recvCls, CallData is cd){
		hOverload:checkVariadicInitRequiredFields(recvCls: recvCls, cd: cd);
	}

	Function is validateArgsAgainstSignature(
		Expression is callExpr,
		[Parameter] is params,
		ClassInfo is recvCls,
		String is displayTarget,
		[SemType] is recvTypeArgs: [],
		[String] is methodTypeParams: []
	){
		hOverload:validateArgsAgainstSignature(
			callExpr: callExpr,
			params: params,
			recvCls: recvCls,
			displayTarget: displayTarget,
			recvTypeArgs: recvTypeArgs,
			methodTypeParams: methodTypeParams
		);
	}

	Function of Member is selectOverload(String is className, String is methodName, Expression is expr){
		return hOverload:selectOverload(className: className, methodName: methodName, expr: expr);
	}

	Function is collectOverloadGroup(
		String is className,
		String is methodName,
		Map of String is visited: Map(),
		[Member] is acc,
		Array of String is ownerAcc
	){
		hOverload:collectOverloadGroup(className: className, methodName: methodName, visited: visited, acc: acc, ownerAcc: ownerAcc);
	}

	Function of Boolean is scopeSlotOk(Member is m, Int is explicitCount){
		return hOverload:scopeSlotOk(m: m, explicitCount: explicitCount);
	}

	Function of Boolean is isUnboundTypeIdent(String is tp, ClassInfo is cls){
		return hOverload:isUnboundTypeIdent(tp: tp, cls: cls);
	}

	Function is collectUnboundTypeIdents(Type is t, ClassInfo is cls, Array of String is out){
		hOverload:collectUnboundTypeIdents(t: t, cls: cls, out: out);
	}

	Function of [String] is detectMethodTypeParamsForMember(Member is m, ClassInfo is cls){
		return hOverload:detectMethodTypeParamsForMember(m: m, cls: cls);
	}

	Function of String is detectMethodTypeParamForMember(Member is m, ClassInfo is cls){
		return hOverload:detectMethodTypeParamForMember(m: m, cls: cls);
	}

	Function of Boolean is isMethodTypeParam(
		String is tp,
		Member is m: (kind: MemberKind:METHOD),
		ClassInfo is cls: (name: '', baseClass: '', members: [])
	){
		return hOverload:isMethodTypeParam(tp: tp, m: m, cls: cls);
	}

	Function of Boolean is exactTypeMatch(Member is m, Expression is expr){
		return hOverload:exactTypeMatch(m: m, expr: expr);
	}

	Function of Int is indexOfMember([Member] is group, Member is m){
		return hOverload:indexOfMember(group: group, m: m);
	}

	Function of SemType is selectedReturnSem(SemType is recvSem, Member is selected, Expression is expr: Expression:Unknown){
		return hOverload:selectedReturnSem(recvSem: recvSem, selected: selected, expr: expr);
	}

	Function of Member is lookupOverloadedMember(String is className, String is methodName, Int is idx){
		return hOverload:lookupOverloadedMember(className: className, methodName: methodName, idx: idx);
	}

	Function of Boolean is isAsImportedInherited(String is className){
		return hAccess:isAsImportedInherited(className: className);
	}

	Function of Boolean is shadowsAsFunction(String is name, Boolean is isBareCall: true){
		return hAccess:shadowsAsFunction(name: name, isBareCall: isBareCall);
	}

	Function of Boolean is importsAsAnywhere(String is clsName, String is targetName, Map of String is visited: Map()){
		return hAccess:importsAsAnywhere(clsName: clsName, targetName: targetName, visited: visited);
	}

	Function of Array of String is bareScopeProviders(String is methodName){
		return hAccess:bareScopeProviders(methodName: methodName);
	}

	Function is collectBareProviders(String is clsName, String is methodName, Map of String is visited: Map(), Array of String is acc){
		hAccess:collectBareProviders(clsName: clsName, methodName: methodName, visited: visited, acc: acc);
	}

	Function of Array of String is nestedScopeResolve(String is className, String is typeName){
		return hAccess:nestedScopeResolve(className: className, typeName: typeName);
	}

	Function is collectNestedScopeEntries(String is clsName, Map of String is visited: Map()){
		hAccess:collectNestedScopeEntries(clsName: clsName, visited: visited);
	}

	Function is appendNestedScopeEntry(String is bare, String is q){
		hAccess:appendNestedScopeEntry(bare: bare, q: q);
	}

	Function of Boolean is ancestorDeclares(String is className, String is methodName, Map of String is visited: Map()){
		return hAccess:ancestorDeclares(className: className, methodName: methodName, visited: visited);
	}

	Function of Boolean is declaresOrInherits(String is className, String is methodName, Map of String is visited: Map()){
		return hAccess:declaresOrInherits(className: className, methodName: methodName, visited: visited);
	}

	Function of Boolean is ancestorOverloaded(String is className, String is methodName, Map of String is visited: Map()){
		return hAccess:ancestorOverloaded(className: className, methodName: methodName, visited: visited);
	}

	Function of Boolean is nearestGroupOverloaded(String is className, String is methodName, Map of String is visited: Map()){
		return hAccess:nearestGroupOverloaded(className: className, methodName: methodName, visited: visited);
	}

	Function is checkOverloadLegality(){
		hAccess:checkOverloadLegality();
	}

	Function of Boolean is checkerSameSignature(Member is a, Member is b){
		return hAccess:checkerSameSignature(a: a, b: b);
	}

	Function of Boolean is classHasAccess(String is className, String is targetName){
		return hAccess:classHasAccess(className: className, targetName: targetName);
	}

	Function of Boolean is namespaceHasPrefix(Array of String is fullSegs, Array of String is prefixSegs){
		return hAccess:namespaceHasPrefix(fullSegs: fullSegs, prefixSegs: prefixSegs);
	}

	Function of Boolean is namespaceEquals(Array of String is segs, Array of String is want){
		return hAccess:namespaceEquals(segs: segs, want: want);
	}

	Function of Boolean is fileGrants(String is sourceFile, String is targetName, Array of String is targetNsSegs){
		return hAccess:fileGrants(sourceFile: sourceFile, targetName: targetName, targetNsSegs: targetNsSegs);
	}

	Function of Boolean is accessInClass(String is className, String is targetName, Map of String is visited: Map()){
		return hAccess:accessInClass(className: className, targetName: targetName, visited: visited);
	}

	Function is validateTypeAccess(Type is t, Int is line){
		hAccess:validateTypeAccess(t: t, line: line);
	}

	Function is bindContainerCallbackParams(SemType is targetSem, String is method, Expression is expr){
		hExpr:bindContainerCallbackParams(targetSem: targetSem, method: method, expr: expr);
	}

	Function of Boolean is isBindingDeclaration(ClassInfo is cls){
		return hExpr:isBindingDeclaration(cls: cls);
	}

	Function of SemType is inferIdentExpr(String is name){
		return hExpr:inferIdentExpr(name: name);
	}

	Function of SemType is inferPathExpr([String] is segs){
		return hExpr:inferPathExpr(segs: segs);
	}

	Function of Boolean is isIfCallExpr(Expression is e){
		return hExpr:isIfCallExpr(e: e);
	}

	Function of SemType is inferBinaryExpr(String is op, Expression is left, Expression is right, SemType is expected){
		return hExpr:inferBinaryExpr(op: op, left: left, right: right, expected: expected);
	}

	Function of SemType is inferCastExpr(Expression is inner, String is target, [Expression] is args){
		return hExpr:inferCastExpr(inner: inner, target: target, args: args);
	}

	Function of SemType is inferUnaryExpr(String is op, Expression is operand){
		return hExpr:inferUnaryExpr(op: op, operand: operand);
	}

	Function of SemType is inferArrayLitExpr([Expression] is items, SemType is expSem){
		return hExpr:inferArrayLitExpr(items: items, expSem: expSem);
	}

	Function of SemType is inferMapLitExpr([Expression] is keys, [Expression] is values, SemType is expSem){
		return hExpr:inferMapLitExpr(keys: keys, values: values, expSem: expSem);
	}

	Function of SemType is inferFieldAccessExpr(Expression is target, String is fName){
		return hExpr:inferFieldAccessExpr(target: target, fName: fName);
	}

	Function of SemType is inferIndexExpr(Expression is target, Expression is index){
		return hExpr:inferIndexExpr(target: target, index: index);
	}

	Function of SemType is inferAnonFnExpr(Expression is expr, Type is returnType, [Parameter] is params, [Statement] is body, SemType is expSem){
		return hExpr:inferAnonFnExpr(expr: expr, returnType: returnType, params: params, body: body, expSem: expSem);
	}

	Function of SemType is inferExpressionType(Expression is expr, SemType is expected: SemTypes:EMPTY){
		return hExpr:inferExpressionType(expr: expr, expected: expected);
	}

	Function is checkThreadScopeOpenArgs(CallData is call){
		hThread:checkThreadScopeOpenArgs(call: call);
	}

	Function of Boolean is classHasInstanceFields(String is clsName, Map of Boolean is visited){
		return hThread:classHasInstanceFields(clsName: clsName, visited: visited);
	}

	Function of Boolean is isThreadSafeCaptureSem(SemType is st){
		return hThread:isThreadSafeCaptureSem(st: st);
	}

	Function is reportUnsafeSelfCapture(Map of Boolean is reported){
		hThread:reportUnsafeSelfCapture(reported: reported);
	}

	Function is reportUnsafeLocalCapture(String is varName, Map of Boolean is reported){
		hThread:reportUnsafeLocalCapture(varName: varName, reported: reported);
	}

	Function is scanSpawnExpr(Expression is expr, Map of Boolean is shadowed, Map of Boolean is reported){
		hThread:scanSpawnExpr(expr: expr, shadowed: shadowed, reported: reported);
	}

	Function is scanSpawnStmts([Statement] is stmts, Map of Boolean is shadowed, Map of Boolean is reported){
		hThread:scanSpawnStmts(stmts: stmts, shadowed: shadowed, reported: reported);
	}

	## Clones a moved-variable line map for isolated branch checking.
	Function of Map of Int is cloneMovedVarsMap(Map of Int is src){
		local Map of Int is out: Map();
		src:keys():each(action: local Function(String is k){
			out:set(key: k, value: src:get(key: k, default: 0));
		});
		return out;
	}

	## Clones the current moved-variable line map.
	Function of Map of Int is cloneMovedVars(){
		return cloneMovedVarsMap(src: movedVars);
	}

	## Merges moved-variable entries from [src] into [dst] conservatively across branches.
	Function is unionMovedVars(Map of Int is dst, Map of Int is src){
		src:keys():each(action: local Function(String is k){
			if { !dst:has(key: k) } then {
				dst:set(key: k, value: src:get(key: k, default: 0));
			}
		});
	}

	## Resets all moved-variable and transfer-target tracking for a new method body.
	Function is resetMovedVars(){
		movedVars: Map();
		movedTargets: Map();
	}

	## Records a single-transfer ownership move of local [name] to [target] at [line].
	Function is recordMovedVar(String is name, String is target, Int is line){
		movedVars:set(key: name, value: line);
		movedTargets:set(key: name, value: target);
	}

	## Clears moved-variable tracking for [name] (e.g., on reassignment or shadowing).
	## Preserves [movedTargets] until method reset so sibling branch snapshots retain accurate target names.
	Function is clearMovedVar(String is name){
		if { movedVars:has(key: name) } then {
			movedVars:remove(key: name);
		}
	}

	## Emits a move-after-transfer diagnostic for local variable [name].
	Function is reportMovedVarUse(String is name){
		local String is target: movedTargets:get(key: name, default: 'ThreadScope:spawn');
		local Int is line: movedVars:get(key: name, default: 0);
		addError(line: currentLine, msg: "Use of moved variable '{{name}}' (ownership was transferred to '{{target}}' at line {{line}}).");
	}

	Function is checkSpawnTaskCaptures(CallData is call, String is argName, Boolean is allowMove: false){
		hThread:checkSpawnTaskCaptures(call: call, argName: argName, allowMove: allowMove);
	}

	Function is checkThreadingCallRules(SemType is targetSem, String is recvName, CallData is call, String is method){
		hThread:checkThreadingCallRules(targetSem: targetSem, recvName: recvName, call: call, method: method);
	}

	Function of Boolean is containsThreadScopeSem(SemType is st){
		return hThread:containsThreadScopeSem(st: st);
	}

	## True when the current class belongs to `base:sys:thread`.
	Function of Boolean is isInThreadPackage(){
		local Array of String is segs: currentClassDef:namespaceSegments();
		return namespaceEquals(segs: segs, want: Array(['base', 'sys', 'thread']));
	}

	## True when the current class belongs to `base:sys` or any subpackage (such as `base:sys:thread`).
	Function of Boolean is isInSysPackage(){
		local Array of String is segs: currentClassDef:namespaceSegments();
		return segs:length() >= 2 && segs:get(index: 0, default: '') == 'base' && segs:get(index: 1, default: '') == 'sys';
	}

	## Wraps [st] in `<<...>>` unless it is already inherently immutable (primitive, String/Str, simple enum, ReadOnly/Queue/Atomic).
	Function of SemType is deepReadOnlySem(SemType is st){
		if { hAssign:isInherentlyImmutableSem(st: st) || st:isVoid() } then {
			return st;
		}
		return SemTypes:readOnlyOf(inner: st);
	}

	## Structural purity check: true when [method] on [className] does not mutate `self` fields
	## or call mutating `Mem` / `self` methods.
	Function of Boolean is isMethodReadOnly(String is className, Member is method){
		if { method:name == '' } then { return true; }
		if { method:cachedPurity == 1 } then { return true; }
		if { method:cachedPurity == 2 } then { return false; }
		local String is pKey: "{{className}}:{{method:name}}:{{method:params:length()}}";
		if { methodPurityCache:has(key: pKey) } then {
			return methodPurityCache:get(key: pKey, default: false);
		}
		local Map of Boolean is visited: Map();
		local Boolean is pure: checkMethodPurity(className: className, method: method, visited: visited);
		methodPurityCache:set(key: pKey, value: pure);
		return pure;
	}

	## Precomputes and caches read-only purity on all methods of classes loaded from [fileKeys]
	## so interface-only `.speci` files preserve exact `<<T>>` mutability checks.
	Function is cacheMethodPurities(ProgramNode is program, Map of String is fileKeys){
		each program:classes { (ClassInfo is cls)
			if { cls:sourceFile != '' && !cls:bodiesOmitted && fileKeys:has(key: cls:sourceFile) } then {
				local String is cKey: classLookupKey(cls: cls);
				each cls:members { (Member is m)
					if { m:kind == MemberKind:METHOD && m:cachedPurity == 0 && !m:isAbstract } then {
						local Boolean is pure: isMethodReadOnly(className: cKey, method: m);
						m:cachedPurity: if({ pure }, { 1 }, { 2 });
					}
					if { m:kind == MemberKind:METHOD && !m:isAbstract } then {
						m:cachedSyncCbMask: hAlias:syncReenterMaskFor(cls: cls, m: m);
						m:cachedMutParamMask: hAlias:mutatedParamMaskFor(cls: cls, m: m);
						m:cachedEscapeParamMask: hAlias:escapingParamMaskFor(cls: cls, m: m);
					}
				}
			}
		}
	}

	local Function of Boolean is checkMethodPurity(String is className, Member is method, Map of Boolean is visited){
		if { method:cachedPurity == 1 } then { return true; }
		if { method:cachedPurity == 2 } then { return false; }
		local String is key: "{{className}}:{{method:name}}:{{method:params:length()}}";
		if { methodPurityCache:has(key: key) } then { return methodPurityCache:get(key: key, default: false); }
		if { visited:has(key: key) } then { return true; }
		visited:set(key: key, value: true);
		local Map of Boolean is selfFields: Map();
		collectClassFieldNames(className: className, out: selfFields);
		local Boolean is pure: areStmtsPure(stmts: method:body, className: className, selfFields: selfFields, visited: visited);
		methodPurityCache:set(key: key, value: pure);
		return pure;
	}

	local Function is collectClassFieldNames(String is className, Map of Boolean is out){
		local ClassInfo is cls: findClass(name: className);
		if { cls:name == '' } then { return; }
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD } then {
				out:set(key: m:name, value: true);
			}
		}
		times cls:baseClasses:length() { (Int is bi)
			local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: cls:baseClasses:get(index: bi));
			if { bCls:name != '' } then {
				collectClassFieldNames(className: classLookupKey(cls: bCls), out: out);
			}
		}
	}

	local Function of Boolean is areStmtsPure([Statement] is stmts, String is className, Map of Boolean is selfFields, Map of Boolean is visited){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Boolean is ok: match stmts:get(index: si) when [
				Statement:Assign: local Function of Boolean(Expression is target, Expression is val){
					if { isSelfMutationTarget(target: target, selfFields: selfFields) } then { return false; }
					return isExprPure(expr: target, className: className, selfFields: selfFields, visited: visited)
						&& isExprPure(expr: val, className: className, selfFields: selfFields, visited: visited);
				},
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is _n, Expression is initE, Boolean is hasI){
					if { hasI } then {
						return isExprPure(expr: initE, className: className, selfFields: selfFields, visited: visited);
					}
					return true;
				},
				Statement:Return: local Function of Boolean(Expression is retE, Boolean is hasR){
					if { hasR } then {
						return isExprPure(expr: retE, className: className, selfFields: selfFields, visited: visited);
					}
					return true;
				},
				Statement:Expr: local Function of Boolean(Expression is e){
					return isExprPure(expr: e, className: className, selfFields: selfFields, visited: visited);
				},
				else: { true }
			];
			if { !ok } then { return false; }
			si++;
		}
		return true;
	}

	local Function of Boolean is isSelfMutationTarget(Expression is target, Map of Boolean is selfFields){
		return match target when [
			Expression:Ident: local Function of Boolean(String is nm){ return selfFields:has(key: nm); },
			Expression:FieldAccess: local Function of Boolean(Expression is recv, String is _fn){
				return match recv when [
					Expression:Ident: local Function of Boolean(String is rnm){ return rnm == ':' || rnm == 'self' || selfFields:has(key: rnm); },
					else: { false }
				];
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if { segs:length() >= 2 } then {
					local String is s0: segs:get(index: 0);
					return s0 == ':' || s0 == 'self' || selfFields:has(key: s0);
				}
				return false;
			},
			Expression:Index: local Function of Boolean(Expression is recv, Expression is _idx){
				return isSelfMutationTarget(target: recv, selfFields: selfFields);
			},
			else: { false }
		];
	}

	local Function of Boolean is isExprPure(Expression is expr, String is className, Map of Boolean is selfFields, Map of Boolean is visited){
		return match expr when [
			Expression:Call: local Function of Boolean(CallData is c){
				local Int is ai: 0;
				while { ai < c:args:length() } {
					if { !isExprPure(expr: c:args:get(index: ai):value, className: className, selfFields: selfFields, visited: visited) } then {
						return false;
					}
					ai++;
				}
				local Boolean is memTarget: match c:target when [
					Expression:Ident: local Function of Boolean(String is tn){ return tn == 'Mem'; },
					Expression:Path: local Function of Boolean([String] is segs){
						return segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Mem';
					},
					else: { false }
				];
				if { memTarget && classByQual:has(key: 'base:sys:Mem') } then {
					local String is mn: c:name;
					if { mn == 'panic' } then { return true; }
					local Member is memM: lookupAnyMember(className: 'Mem', methodName: mn);
					if { memM:kind != MemberKind:METHOD } then { return false; }
					local SemType is memRet: semReturnTypeFromAst(t: memM:memberType);
					if { memRet:isEmpty() || memRet:isVoid() } then { return false; }
					if { mn == 'alloc' || mn == 'realloc' || mn == 'prune'
						|| mn == 'takePendingErrorAddr' || mn == 'callConstruct'
						|| mn:startsWith(prefix: 'atomicAdd') || mn:startsWith(prefix: 'atomicSub')
						|| mn:startsWith(prefix: 'atomicCas') } then {
						return false;
					}
					return true;
				}
				local Boolean is isSelfRecv: match c:target when [
					Expression:Ident: local Function of Boolean(String is tn){ return tn == ':' || tn == 'self'; },
					else: { false }
				];
				if { !isSelfRecv && !memTarget } then {
					local Boolean is passesSelf: false;
					times c:args:length() { (Int is sai)
						match c:args:get(index: sai):value when [
							Expression:Ident: local Function(String is anm){
								if { anm == ':' || anm == 'self' } then { passesSelf: true; }
							},
							else: {}
						]
					}
					if { passesSelf } then { return false; }
					local String is fieldRecv: match c:target when [
						Expression:Ident: local Function of String(String is tn){
							return if({ selfFields:has(key: tn) }, { tn }, { '' });
						},
						else: { '' }
					];
					if { fieldRecv != '' } then {
						local SemType is fSem: lookupFieldSemType(recvSem: SemTypes:named(name: className), fieldName: fieldRecv);
						local String is fBase: fSem:unwrapReadOnly():baseName();
						if { fBase != '' && isRegisteredClassName(name: fBase) } then {
							local Member is fCallee: lookupAnyMember(className: fBase, methodName: c:name);
							if { fCallee:kind == MemberKind:METHOD && !checkMethodPurity(className: fBase, method: fCallee, visited: visited) } then {
								return false;
							}
						}
					}
				}
				if { isSelfRecv && (!c:isBareCall || findMemberOwnerClass(className: className, memberName: c:name) != '') } then {
					local Member is callee: lookupAnyMember(className: className, methodName: c:name);
					if { callee:kind == MemberKind:METHOD && !checkMethodPurity(className: className, method: callee, visited: visited) } then {
						return false;
					}
				}
				return isExprPure(expr: c:target, className: className, selfFields: selfFields, visited: visited);
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return areStmtsPure(stmts: body, className: className, selfFields: selfFields, visited: visited);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return isExprPure(expr: l, className: className, selfFields: selfFields, visited: visited)
					&& isExprPure(expr: r, className: className, selfFields: selfFields, visited: visited);
			},
			Expression:Unary: local Function of Boolean(String is op, Expression is opd){
				if { (op == '++' || op == '--' || op == 'post++' || op == 'post--') && isSelfMutationTarget(target: opd, selfFields: selfFields) } then {
					return false;
				}
				return isExprPure(expr: opd, className: className, selfFields: selfFields, visited: visited);
			},
			else: { true }
		];
	}

	Function is validateCallReceiverModel(String is recvName, CallData is call, Boolean is targetIsPath, [String] is targetPathSegs){
		CallTypeInferrer(tc: :):validateCallReceiverModel(recvName: recvName, call: call, targetIsPath: targetIsPath, targetPathSegs: targetPathSegs);
	}

	Function of SemType is inferMatchCall(Expression is expr, CallData is call, SemType is expected, Boolean is targetIsSelf){
		return CallTypeInferrer(tc: :):inferMatchCall(expr: expr, call: call, expected: expected, targetIsSelf: targetIsSelf);
	}

	Function of SemType is unifyValueBranchTypes(Expression is expr){
		return CallTypeInferrer(tc: :):unifyValueBranchTypes(expr: expr);
	}

	Function of SemType is inferBareScopeCall(Expression is expr, CallData is call, SemType is expected, String is provider){
		return CallTypeInferrer(tc: :):inferBareScopeCall(expr: expr, call: call, expected: expected, provider: provider);
	}

	Function of SemType is inferTryCall(Expression is expr, CallData is call, SemType is expected){
		return CallTypeInferrer(tc: :):inferTryCall(expr: expr, call: call, expected: expected);
	}

	Function of Boolean is isValueBranchCall(Expression is expr, Boolean is isBranchCall, SemType is expected){
		return CallTypeInferrer(tc: :):isValueBranchCall(expr: expr, isBranchCall: isBranchCall, expected: expected);
	}

	Function of SemType is inferWhileLoopCall(Expression is expr, CallData is call, SemType is targetSem, String is method){
		return CallTypeInferrer(tc: :):inferWhileLoopCall(expr: expr, call: call, targetSem: targetSem, method: method);
	}

	Function is inferCallArgs(CallData is call, SemType is targetSem, String is method, SemType is expected, Boolean is isBranchCall, Boolean is isValueBranch){
		CallTypeInferrer(tc: :):inferCallArgs(
			call: call,
			targetSem: targetSem,
			method: method,
			expected: expected,
			isBranchCall: isBranchCall,
			isValueBranch: isValueBranch
		);
	}

	Function of SemType is inferHeldCall(Expression is expr, CallData is call, String is heldRoot, String is method, Member is heldCallFn, SemType is expected){
		return CallTypeInferrer(tc: :):inferHeldCall(expr: expr, call: call, heldRoot: heldRoot, method: method, heldCallFn: heldCallFn, expected: expected);
	}

	Function of SemType is inferRegisteredClassCall(Expression is expr, CallData is call, SemType is targetSem, String is method, Boolean is targetIsSelf){
		return CallTypeInferrer(tc: :):inferRegisteredClassCall(expr: expr, call: call, targetSem: targetSem, method: method, targetIsSelf: targetIsSelf);
	}

	Function of SemType is inferCall(Expression is expr, CallData is call, SemType is expected: SemTypes:EMPTY){
		return CallTypeInferrer(tc: :):inferCall(expr: expr, call: call, expected: expected);
	}

	Function of SemType is inferLazyCall(CallData is call, SemType is expected){
		return CallTypeInferrer(tc: :):inferLazyCall(call: call, expected: expected);
	}

	Function of Boolean is classHasCustomErrorHandler(String is className){
		return CallTypeInferrer(tc: :):classHasCustomErrorHandler(className: className);
	}

	Function of Boolean is classHasCustomErrorHandlerWalk(String is className, Array of String is visited){
		return CallTypeInferrer(tc: :):classHasCustomErrorHandlerWalk(className: className, visited: visited);
	}

	Function of Boolean is isLazyLocalTarget(Expression is expr){
		return hStmt:isLazyLocalTarget(expr: expr);
	}

	Function of Boolean is isCastable(String is src, String is target){
		return hStmt:isCastable(src: src, target: target);
	}

	Function of String is castableMethod(SemType is srcSem, String is target){
		return hStmt:castableMethod(srcSem: srcSem, target: target);
	}

	Function is checkStatement(Statement is stmt, Boolean is isTailValue: false){
		hStmt:checkStatement(stmt: stmt, isTailValue: isTailValue);
	}

	Function of String is voidUseNote(Expression is expr){
		return hStmt:voidUseNote(expr: expr);
	}

	Function is checkForward([NamedArg] is args, Int is line){
		hStmt:checkForward(args: args, line: line);
	}

	Function is checkMethod(Member is method){
		hStmt:checkMethod(method: method);
	}

	Function of Boolean is stmtsAlwaysReturn([Statement] is stmts){
		return hStmt:stmtsAlwaysReturn(stmts: stmts);
	}

	Function of Boolean is anonAlwaysTerminates(Expression is expr){
		return hStmt:anonAlwaysTerminates(expr: expr);
	}

	Function of Boolean is exprAlwaysTerminates(Expression is expr){
		return hStmt:exprAlwaysTerminates(expr: expr);
	}

	Function of Member is findFirstSuperMethod(String is className, String is methodName){
		return hInherit:findFirstSuperMethod(className: className, methodName: methodName);
	}

	Function is collectConcreteDeclarers(String is className, String is methodName, Map of String is seen, Array of String is acc){
		hInherit:collectConcreteDeclarers(className: className, methodName: methodName, seen: seen, acc: acc);
	}

	Function of Member is findAncestorMember(String is className, String is memberName){
		return hInherit:findAncestorMember(className: className, memberName: memberName);
	}

	Function of String is findMemberOwnerClass(String is className, String is memberName){
		return hInherit:findMemberOwnerClass(className: className, memberName: memberName);
	}

	Function of String is findHeldOwnerClass(String is className, String is memberName){
		return hInherit:findHeldOwnerClass(className: className, memberName: memberName);
	}

	Function of Member is findHeldMember(String is className, String is memberName){
		return hInherit:findHeldMember(className: className, memberName: memberName);
	}

	Function of Member is findHeldMethod(String is className, String is methodName){
		return hInherit:findHeldMethod(className: className, methodName: methodName);
	}

	Function of String is findHeldMethodOwner(String is className, String is methodName){
		return hInherit:findHeldMethodOwner(className: className, methodName: methodName);
	}

	Function of SemType is lookupHeldFieldSem(String is className, String is fieldName){
		return hInherit:lookupHeldFieldSem(className: className, fieldName: fieldName);
	}

	Function is checkMemberVisibility(String is ownerClass, Member is member, String is memberName){
		hInherit:checkMemberVisibility(ownerClass: ownerClass, member: member, memberName: memberName);
	}

	Function is checkShadowTargets(ClassInfo is classDef){
		hInherit:checkShadowTargets(classDef: classDef);
	}

	Function is checkHeldMembers(ClassInfo is classDef){
		hInherit:checkHeldMembers(classDef: classDef);
	}

	Function is checkMethodConflicts(ClassInfo is classDef){
		hInherit:checkMethodConflicts(classDef: classDef);
	}

	Function is checkInheritance(ClassInfo is classDef){
		hInherit:checkInheritance(classDef: classDef);
	}

	Function is checkMetadataFieldTypes(ClassInfo is classDef){
		hInherit:checkMetadataFieldTypes(classDef: classDef);
	}

	Function is applyMerge(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName){
		hInherit:applyMerge(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
	}

	Function is collectClassFieldTypes(ClassInfo is classDef){
		hInherit:collectClassFieldTypes(classDef: classDef);
	}

	Function is checkSpecErrorHandlerGroup(ClassInfo is classDef){
		hInherit:checkSpecErrorHandlerGroup(classDef: classDef);
	}

	Function is checkClass(ClassInfo is classDef){
		hInherit:checkClass(classDef: classDef);
	}
}
