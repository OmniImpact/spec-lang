#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: ThreadingChecker.

Class is ThreadingChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	Function is checkThreadScopeOpenArgs(CallData is call){
		if { tc:isInThreadPackage() } then {
			return;
		}
		local Boolean is hasOnErrorArg: false;
		local Int is ai: 0;
		while { ai < call:args:length() } {
			local NamedArg is arg: call:args:get(index: ai);
			if { arg:name == 'onError' } then {
				hasOnErrorArg: true;
				match arg:value when [
					Expression:AnonFn: local Function(Type is fnRetT, [Parameter] is _p, [Statement] is _b){
						local SemType is rtSem: tc:semReturnTypeFromAst(t: fnRetT);
						if { rtSem:primitive() != Primitive:BOOLEAN } then {
							tc:addError(line: tc:currentLine, msg: "ThreadScope:open 'onError' handler must return Boolean (true if handled, false to keep bubbling), found '{{rtSem:toDisplayString()}}'.");
						}
					}
				] default {}
			}
			ai++;
		}
		if { !hasOnErrorArg && !tc:classHasCustomErrorHandler(className: tc:currentClassName) } then {
			tc:addError(line: tc:currentLine, msg: "ThreadScope:open requires either an 'onError:' handler argument or an enclosing class that replaces 'SpecErrorHandler'.");
		}
	}

	Function of Boolean is classHasInstanceFields(String is clsName, Map of Boolean is visited){
		if { clsName == '' || visited:has(key: clsName) } then { return false; }
		visited:set(key: clsName, value: true);
		local ClassInfo is cls: tc:findClass(name: clsName);
		if { cls:name == '' } then { return false; }
		local Boolean is found: false;
		times cls:members:length() { (Int is mi)
			if { !found } then {
				local Member is m: cls:members:get(index: mi);
				local Boolean is isInstanceField: m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD)
					&& m:name != 'using' && m:name != 'namespace' && m:name != 'castable'
					&& !m:name:startsWith(prefix: '_import_');
				if { isInstanceField } then {
					found: true;
				}
			}
		}
		if { found } then { return true; }
		times cls:baseClasses:length() { (Int is bi)
			if { !found } then {
				local String is bname: cls:baseClasses:get(index: bi);
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: bname);
				if { bCls:name != '' && classHasInstanceFields(clsName: tc:classLookupKey(cls: bCls), visited: visited) } then {
					found: true;
				}
			}
		}
		return found;
	}

	Function of Boolean is isThreadSafeCaptureSem(SemType is st){
		if { st:isEmpty() || st:isReadOnly() || st:isQueue() || st:isAtomic() || st:isLocked() } then {
			return true;
		}
		local String is base: st:baseName();
		if { base == '' } then { return true; }
		if { base:contains(needle: ':') } then {
			local Array of String is segs: base:split(delimiter: ':');
			if { segs:length() > 0 } then {
				base: segs:get(index: segs:length() - 1);
			}
		}
		if { base == 'Int' || base == 'Float' || base == 'Boolean' || base == 'Byte' || base == 'UInt' || base == 'I8' || base == 'I16' || base == 'I32' || base == 'I64' || base == 'U8' || base == 'U16' || base == 'U32' || base == 'U64' || base == 'F32' || base == 'F64' || base == 'Void' || base == 'String' || base == 'Str' || base == 'Function' || base == 'Any' } then {
			return true;
		}
		if { base == 'Task' || base == 'ThreadScope' || base == 'ThreadControl' || base == 'ServiceHandle' || base == 'ThreadPool' || base == 'SpinLock' || base == 'Mutex' || base == 'RowSlice' || base == 'SpecError' } then {
			return true;
		}
		if { base == 'Result' } then {
			local Boolean is allSafe: true;
			match st when [
				SemType:Named: local Function([String] is _path, [SemType] is params){
					times params:length() { (Int is pi)
						if { !isThreadSafeCaptureSem(st: params:get(index: pi)) } then {
							allSafe: false;
						}
					}
				}
			] default {}
			return allSafe;
		}
		if { tc:isSimpleEnumName(name: base) || tc:bindings:isClassModelEnum(c: tc:findClass(name: base)) } then {
			return true;
		}
		local Map of Boolean is vis: Map();
		if { !classHasInstanceFields(clsName: base, visited: vis) } then {
			return true;
		}
		return false;
	}

	Function is reportUnsafeSelfCapture(Map of Boolean is reported, Int is mode: 0){
		if { mode == 2 || reported:has(key: '__self__') } then { return; }
		if { isThreadSafeCaptureSem(st: SemTypes:named(name: tc:currentClassName)) } then { return; }
		reported:set(key: '__self__', value: true);
		tc:addError(line: tc:currentLine, msg: "Cannot capture mutable 'self' ('{{tc:currentClassName}}') in concurrent task; wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'.");
	}

	Function is reportUnsafeLocalCapture(String is varName, Map of Boolean is reported, Int is mode: 0){
		if { reported:has(key: varName) } then { return; }
		local SemType is vSem: tc:localVars:get(key: varName, default: SemType:Empty);
		if { isThreadSafeCaptureSem(st: vSem) } then { return; }
		reported:set(key: varName, value: true);
		if { mode == 2 } then {
			tc:aliasedVars:set(key: varName, value: true);
			return;
		}
		if { mode == 1 } then {
			if { tc:movedVars:has(key: varName) } then { return; }
			local Int is declDepth: tc:localVarLoopDepth:get(key: varName, default: 0);
			if { tc:loopDepth > declDepth } then {
				tc:addError(
					line: tc:currentLine,
					msg: "Cannot transfer mutable local '{{varName}}' into 'ThreadScope:spawn' inside a loop because '{{varName}}' was declared outside the loop; declare it inside the loop or wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'."
				);
				return;
			}
			if { tc:aliasedVars:has(key: varName) } then {
				tc:addError(
					line: tc:currentLine,
					msg: "Cannot transfer aliased mutable local '{{varName}}' of type '{{vSem:toDisplayString()}}' into 'ThreadScope:spawn'; wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'."
				);
				return;
			}
			tc:movedVars:set(key: varName, value: tc:currentLine);
			return;
		}
		tc:addError(
			line: tc:currentLine,
			msg: "Cannot capture mutable '{{varName}}' of type '{{vSem:toDisplayString()}}' in concurrent task; wrap it in '<<T>>', '>>T<<', or '|Scalar|'."
		);
	}

	Function is scanSpawnExpr(Expression is expr, Map of Boolean is shadowed, Map of Boolean is reported, Int is mode: 0){
		match expr when [
			Expression:Ident: local Function(String is name){
				if { name == ':' || name == 'self' } then {
					reportUnsafeSelfCapture(reported: reported, mode: mode);
				} else {
					if { !shadowed:has(key: name) } then {
						if { tc:localVars:has(key: name) } then {
							reportUnsafeLocalCapture(varName: name, reported: reported, mode: mode);
						} else {
							if { tc:fieldTypes:has(key: name) } then {
								reportUnsafeSelfCapture(reported: reported, mode: mode);
							}
						}
					}
				}
			},
			Expression:Path: local Function([String] is segments){
				if { segments:length() >= 1 } then {
					local String is seg0: segments:get(index: 0);
					if { seg0 == ':' || seg0 == 'self' } then {
						reportUnsafeSelfCapture(reported: reported, mode: mode);
					} else {
						if { !shadowed:has(key: seg0) } then {
							if { tc:localVars:has(key: seg0) } then {
								reportUnsafeLocalCapture(varName: seg0, reported: reported, mode: mode);
							} else {
								if { tc:fieldTypes:has(key: seg0) } then {
									reportUnsafeSelfCapture(reported: reported, mode: mode);
								}
							}
						}
					}
				}
			},
			Expression:Call: local Function(CallData is c){
				times c:args:length() { (Int is ai)
					scanSpawnExpr(expr: c:args:get(index: ai):value, shadowed: shadowed, reported: reported, mode: mode);
				}
				local Boolean is handledTarget: false;
				match c:target when [
					Expression:Ident: local Function(String is tname){
						if { tname == ':' || tname == 'self' } then {
							handledTarget: true;
							if { c:name != 'raiseError' } then {
								if { !c:isBareCall || tc:findMemberOwnerClass(className: tc:currentClassName, memberName: c:name) != '' } then {
									reportUnsafeSelfCapture(reported: reported, mode: mode);
								}
							}
						}
					},
					else: {}
				]
				if { !handledTarget } then {
					scanSpawnExpr(expr: c:target, shadowed: shadowed, reported: reported, mode: mode);
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _fieldName){
				scanSpawnExpr(expr: target, shadowed: shadowed, reported: reported, mode: mode);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				scanSpawnExpr(expr: target, shadowed: shadowed, reported: reported, mode: mode);
				scanSpawnExpr(expr: index, shadowed: shadowed, reported: reported, mode: mode);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				scanSpawnExpr(expr: left, shadowed: shadowed, reported: reported, mode: mode);
				scanSpawnExpr(expr: right, shadowed: shadowed, reported: reported, mode: mode);
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				scanSpawnExpr(expr: operand, shadowed: shadowed, reported: reported, mode: mode);
			},
			Expression:Cast: local Function(Expression is inner, String is _target, [Expression] is args){
				scanSpawnExpr(expr: inner, shadowed: shadowed, reported: reported, mode: mode);
				times args:length() { (Int is ai)
					scanSpawnExpr(expr: args:get(index: ai), shadowed: shadowed, reported: reported, mode: mode);
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					scanSpawnExpr(expr: items:get(index: ii), shadowed: shadowed, reported: reported, mode: mode);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times keys:length() { (Int is ki)
					scanSpawnExpr(expr: keys:get(index: ki), shadowed: shadowed, reported: reported, mode: mode);
				}
				times values:length() { (Int is vi)
					scanSpawnExpr(expr: values:get(index: vi), shadowed: shadowed, reported: reported, mode: mode);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is innerParams, [Statement] is innerBody){
				local Map of Boolean is innerShadowed: Map();
				local Array of String is sKeys: shadowed:keys();
				times sKeys:length() { (Int is si)
					innerShadowed:set(key: sKeys:get(index: si), value: true);
				}
				times innerParams:length() { (Int is pi)
					innerShadowed:set(key: innerParams:get(index: pi):name, value: true);
				}
				scanSpawnStmts(stmts: innerBody, shadowed: innerShadowed, reported: reported, mode: mode);
			},
			Expression:AnonClass: local Function(ClassInfo is _anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					scanSpawnExpr(expr: inputArgs:get(index: ai):value, shadowed: shadowed, reported: reported, mode: mode);
				}
			},
			else: {}
		]
	}

	Function is scanSpawnStmts([Statement] is stmts, Map of Boolean is shadowed, Map of Boolean is reported, Int is mode: 0){
		times stmts:length() { (Int is si)
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is _mods, Type is _vt, String is varName, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then {
						scanSpawnExpr(expr: initExpr, shadowed: shadowed, reported: reported, mode: mode);
					}
					shadowed:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					scanSpawnExpr(expr: assignTarget, shadowed: shadowed, reported: reported, mode: mode);
					scanSpawnExpr(expr: assignValue, shadowed: shadowed, reported: reported, mode: mode);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if { hasReturnExpr } then {
						scanSpawnExpr(expr: returnExpr, shadowed: shadowed, reported: reported, mode: mode);
					}
				},
				Statement:Expr: local Function(Expression is exprStmt){
					scanSpawnExpr(expr: exprStmt, shadowed: shadowed, reported: reported, mode: mode);
				},
				Statement:Forward: local Function([NamedArg] is forwardArgs){
					times forwardArgs:length() { (Int is fi)
						scanSpawnExpr(expr: forwardArgs:get(index: fi):value, shadowed: shadowed, reported: reported, mode: mode);
					}
				},
				else: {}
			]
		}
	}

	Function is collectAssignedOuterLocals([Statement] is stmts, Map of Boolean is shadowed, Map of Boolean is out){
		times stmts:length() { (Int is si)
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is _ie, Boolean is _hi){
					shadowed:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is _av){
					match assignTarget when [
						Expression:Ident: local Function(String is aNm){
							if { !shadowed:has(key: aNm) && tc:localVars:has(key: aNm) } then {
								out:set(key: aNm, value: true);
							}
						},
						else: {}
					]
				},
				Statement:Expr: local Function(Expression is exprStmt){
					collectAssignedOuterLocalsInExpr(expr: exprStmt, shadowed: shadowed, out: out);
				},
				else: {}
			]
		}
	}

	local Function is collectAssignedOuterLocalsInExpr(Expression is expr, Map of Boolean is shadowed, Map of Boolean is out){
		match expr when [
			Expression:Call: local Function(CallData is c){
				times c:args:length() { (Int is ai)
					collectAssignedOuterLocalsInExpr(expr: c:args:get(index: ai):value, shadowed: shadowed, out: out);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is innerPs, [Statement] is innerBd){
				local Map of Boolean is innerSh: Map();
				shadowed:keys():each(action: local Function(String is k){ innerSh:set(key: k, value: true); });
				times innerPs:length() { (Int is pi) innerSh:set(key: innerPs:get(index: pi):name, value: true); }
				collectAssignedOuterLocals(stmts: innerBd, shadowed: innerSh, out: out);
			},
			Expression:MapLit: local Function([Expression] is _ks, [Expression] is vs){
				times vs:length() { (Int is vi)
					collectAssignedOuterLocalsInExpr(expr: vs:get(index: vi), shadowed: shadowed, out: out);
				}
			},
			else: {}
		]
	}

	Function is markCapturedLocalsAliased([Parameter] is params, [Statement] is body){
		local Map of Boolean is shadowed: Map();
		times params:length() { (Int is pi)
			shadowed:set(key: params:get(index: pi):name, value: true);
		}
		local Map of Boolean is reported: Map();
		scanSpawnStmts(stmts: body, shadowed: shadowed, reported: reported, mode: 2);
	}

	Function is checkSpawnTaskCaptures(CallData is call, String is argName, Boolean is allowMove: false){
		if { tc:isInThreadPackage() } then {
			return;
		}
		local Int is scanMode: if({ allowMove }, { 1 }, { 0 });
		times call:args:length() { (Int is ai)
			local NamedArg is arg: call:args:get(index: ai);
			if { arg:name == argName || (arg:name == '' && call:args:length() == 1) } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is body){
						arg:value:isConcurrentTask: true;
						local Map of Boolean is shadowed: Map();
						times params:length() { (Int is pi)
							shadowed:set(key: params:get(index: pi):name, value: true);
						}
						local Map of Boolean is reported: Map();
						scanSpawnStmts(stmts: body, shadowed: shadowed, reported: reported, mode: scanMode);
					},
					else: {}
				]
			}
		}
	}

	Function is checkThreadingCallRules(SemType is targetSem, String is recvName, CallData is call, String is method){
		local String is targetBase: targetSem:baseName();
		if { (targetBase == 'ThreadScope' || recvName == 'ThreadScope') && method == 'init' && tc:currentClassName != 'ThreadScope' } then {
			tc:addError(line: tc:currentLine, msg: "Cannot construct 'ThreadScope' directly with 'ThreadScope:init'; use 'ThreadScope:open(body: ...)' so all spawned threads are joined before scope exit.");
		}
		if { (targetBase == 'ThreadScope' || recvName == 'ThreadScope') && method == 'open' } then {
			checkThreadScopeOpenArgs(call: call);
		}
		if { (targetBase == 'ThreadScope' || recvName == 'ThreadScope') && (method == 'spawn' || method == 'spawnTyped') } then {
			checkSpawnTaskCaptures(call: call, argName: 'task', allowMove: true);
		}
		local Boolean is inThreadPkg: tc:isInThreadPackage();
		local Boolean is isScopeInternal: (targetBase == 'ThreadScope' || recvName == 'ThreadScope')
			&& (method == 'joinAll' || method == 'destroy' || method == 'registerTask');
		if { isScopeInternal && !inThreadPkg } then {
			tc:addError(line: tc:currentLine, msg: "Method 'ThreadScope:{{method}}' is internal to 'base:sys:thread'; 'ThreadScope:open' joins all tasks automatically.");
		}
		local Boolean is isTaskInternal: (targetBase == 'Task' || recvName == 'Task')
			&& (method == 'init' || method == 'start' || method == 'markRunning' || method == 'complete'
				|| method == 'completeVoid' || method == 'spawnInScope' || method == 'fail'
				|| method == 'failAddr' || method == 'joinOnly' || method == 'destroy');
		if { isTaskInternal && !inThreadPkg } then {
			tc:addError(line: tc:currentLine, msg: "Method 'Task:{{method}}' is internal to 'base:sys:thread'; tasks must be spawned via 'scope:spawn(task: ...)' inside a 'ThreadScope:open' block.");
		}
		if { (targetBase == 'Thread' || recvName == 'Thread' || call:bareProvider == 'Thread') && (method == 'threadSpawn' || method == 'threadJoin') } then {
			if { !inThreadPkg } then {
				tc:addError(line: tc:currentLine, msg: "Raw thread management ('Thread:{{method}}') is restricted to 'base:sys:thread'; all threads must be spawned inside a 'ThreadScope:open' block.");
			}
		}
		if { (targetBase == 'Thread' || recvName == 'Thread' || call:bareProvider == 'Thread')
			&& (method == 'mutexCreate' || method == 'mutexDestroy' || method == 'mutexLock' || method == 'mutexUnlock') } then {
			if { !tc:isInSysPackage() } then {
				tc:addError(line: tc:currentLine, msg: "Raw mutex handle management ('Thread:{{method}}') is restricted to 'base:sys'; use 'base:sys:thread:Mutex' instead.");
			}
		}
	}

	Function of SemType is inferParallelCall(CallData is call, String is method){
		if { method == 'sync' || method == 'syncWith' } then {
			local Boolean is hasAction: false;
			local SemType is actRetSem: SemTypes:VOID;
			times call:args:length() { (Int is ai)
				local NamedArg is arg: call:args:get(index: ai);
				local String is aName: arg:name;
				local SemType is aSem: tc:inferExpressionType(expr: arg:value);
				local String is aType: aSem:toKey();
				if { aName == 'lock' } then {
					if { aType != Primitive:INT:value() && aType != 'Any' } then {
						tc:addError(line: tc:currentLine, msg: "Parallel:syncWith 'lock' argument must be Int, found '{{aType}}'.");
					}
				} else {
					if { aName == 'action' } then {
						hasAction: true;
						if { !aSem:isFunction() && !aSem:isAny() } then {
							tc:addError(line: tc:currentLine, msg: "Parallel:{{method}} 'action' argument must be a Function, found '{{aType}}'.");
						} else {
							if { aSem:hasFunctionReturn() } then {
								actRetSem: aSem:functionReturn();
							}
						}
					}
				}
			}
			if { !hasAction } then {
				tc:addError(line: tc:currentLine, msg: "Parallel:{{method}} requires 'action' named argument.");
			}
			return actRetSem;
		}
		local Boolean is hasScope: false;
		local Boolean is hasWorker: false;
		times call:args:length() { (Int is rai)
			local NamedArg is arg: call:args:get(index: rai);
			local String is aName: arg:name;
			local SemType is aSem: tc:inferExpressionType(expr: arg:value);
			local String is aType: aSem:toKey();
			if { aName == 'scope' } then {
				hasScope: true;
				if { aType != 'ThreadScope' && aType != 'Any' } then {
					tc:addError(line: tc:currentLine, msg: "Parallel:run 'scope' argument must be ThreadScope, found '{{aType}}'.");
				}
			} else {
				if { aName == 'threads' || aName == 'iterations' } then {
					if { aType != Primitive:INT:value() && aType != 'Any' } then {
						tc:addError(line: tc:currentLine, msg: "Parallel:run '{{aName}}' argument must be Int, found '{{aType}}'.");
					}
				} else {
					if { aName == 'worker' } then {
						hasWorker: true;
						if { !aSem:isFunction() && !aSem:isAny() } then {
							tc:addError(line: tc:currentLine, msg: "Parallel:run 'worker' argument must be a Function, found '{{aType}}'.");
						} else {
							checkSpawnTaskCaptures(call: call, argName: 'worker');
						}
					}
				}
			}
		}
		if { !hasScope } then {
			tc:addError(line: tc:currentLine, msg: 'Parallel:run requires \'scope\' (ThreadScope) named argument; all parallel execution must run in a ThreadScope.');
		}
		if { !hasWorker } then {
			tc:addError(line: tc:currentLine, msg: 'Parallel:run requires \'worker\' named argument.');
		}
		return SemTypes:INT;
	}

	## True when [st] is `ThreadScope` or embeds `ThreadScope` anywhere in its type tree.
	Function of Boolean is containsThreadScopeSem(SemType is st){
		return match(on: st, when: [
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				if { path:length() > 0 && path:get(index: path:length() - 1) == 'ThreadScope' } then {
					return true;
				}
				local Boolean is hit: false;
				times params:length() { (Int is pi)
					if { !hit && containsThreadScopeSem(st: params:get(index: pi)) } then {
						hit: true;
					}
				}
				return hit;
			},
			SemType:ArrayOf: local Function of Boolean(SemType is elem){
				return containsThreadScopeSem(st: elem);
			},
			SemType:ListOf: local Function of Boolean(SemType is elem){
				return containsThreadScopeSem(st: elem);
			},
			SemType:MapOf: local Function of Boolean(SemType is key, SemType is val){
				return containsThreadScopeSem(st: key) || containsThreadScopeSem(st: val);
			},
			SemType:FnOf: local Function of Boolean(SemType is ret, [SemType] is fp, Boolean is hp){
				if { containsThreadScopeSem(st: ret) } then { return true; }
				local Boolean is hit: false;
				times fp:length() { (Int is pi)
					if { !hit && containsThreadScopeSem(st: fp:get(index: pi)) } then {
						hit: true;
					}
				}
				return hit;
			},
			SemType:UnionOf: local Function of Boolean([SemType] is members){
				local Boolean is hit: false;
				times members:length() { (Int is mi)
					if { !hit && containsThreadScopeSem(st: members:get(index: mi)) } then {
						hit: true;
					}
				}
				return hit;
			},
			SemType:ReadOnlyOf: local Function of Boolean(SemType is inner){
				return containsThreadScopeSem(st: inner);
			},
			SemType:QueueOf: local Function of Boolean(SemType is elem){
				return containsThreadScopeSem(st: elem);
			},
			SemType:AtomicOf: local Function of Boolean(SemType is scalar){
				return containsThreadScopeSem(st: scalar);
			},
			SemType:LockedOf: local Function of Boolean(SemType is inner){
				return containsThreadScopeSem(st: inner);
			},
			else: { false }
		]);
	}
}
