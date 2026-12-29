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

	## Transfers ownership of local variable [varName] to [targetName] when eligible
	## (unaliased, declared at current loop depth, not already moved).
	Function is transferLocalVar(String is varName, String is targetName){
		if { tc:movedVars:has(key: varName) } then { return; }
		local SemType is vSem: tc:localVars:get(key: varName, default: SemType:Empty);
		if { isThreadSafeCaptureSem(st: vSem) } then { return; }
		local Int is declDepth: tc:localVarLoopDepth:get(key: varName, default: 0);
		if { tc:loopDepth > declDepth } then {
			tc:addError(
				line: tc:currentLine,
				msg: "Cannot transfer mutable local '{{varName}}' into '{{targetName}}' inside a loop because '{{varName}}' was declared outside the loop; declare it inside the loop or wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'."
			);
			return;
		}
		if { tc:aliasedVars:has(key: varName) } then {
			tc:addError(
				line: tc:currentLine,
				msg: "Cannot transfer aliased mutable local '{{varName}}' of type '{{vSem:toDisplayString()}}' into '{{targetName}}'; wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'."
			);
			return;
		}
		tc:recordMovedVar(name: varName, target: targetName, line: tc:currentLine);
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
			transferLocalVar(varName: varName, targetName: 'ThreadScope:spawn');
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
		if { (targetBase == 'Parallel' || recvName == 'Parallel') && (method == 'run' || method == 'runScoped') } then {
			checkSpawnTaskCaptures(call: call, argName: 'worker');
		}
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

	## Strictly true only for value types, enums, and thread-safe handles that can safely cross a `||T||:with` boundary.
	## Excludes `Function` (closures/bound method refs may capture borrowed state), `Any`, and arbitrary fieldless classes/interfaces.
	local Function of Boolean is isLockSafeSem(SemType is st){
		if { st:isEmpty() || st:isAny() || st:isFunction() } then { return false; }
		if { st:isReadOnly() } then {
			return isLockSafeSem(st: st:unwrapReadOnly());
		}
		if { st:isQueue() || st:isAtomic() || st:isLocked() } then {
			return true;
		}
		local String is base: st:baseName();
		if { base == '' } then { return false; }
		if { base:contains(needle: ':') } then {
			local Array of String is segs: base:split(delimiter: ':');
			if { segs:length() > 0 } then {
				base: segs:get(index: segs:length() - 1);
			}
		}
		if { base == 'Int' || base == 'Float' || base == 'Boolean' || base == 'Byte' || base == 'UInt'
			|| base == 'Int8' || base == 'Int16' || base == 'Int32' || base == 'Int64'
			|| base == 'UInt8' || base == 'UInt16' || base == 'UInt32' || base == 'UInt64'
			|| base == 'Float32' || base == 'Float64' || base == 'RawPtr'
			|| base == 'I8' || base == 'I16' || base == 'I32' || base == 'I64'
			|| base == 'U8' || base == 'U16' || base == 'U32' || base == 'U64'
			|| base == 'F32' || base == 'F64' || base == 'Void' || base == 'String' || base == 'Str' } then {
			return true;
		}
		if { base == 'Task' || base == 'ThreadScope' || base == 'ThreadControl' || base == 'ServiceHandle'
			|| base == 'ThreadPool' || base == 'SpinLock' || base == 'Mutex' || base == 'RowSlice' || base == 'SpecError' } then {
			return true;
		}
		if { base == 'Result' } then {
			local Boolean is allSafe: true;
			match st when [
				SemType:Named: local Function([String] is _path, [SemType] is params){
					times params:length() { (Int is pi)
						if { !isLockSafeSem(st: params:get(index: pi)) } then {
							allSafe: false;
						}
					}
				}
			] default {}
			return allSafe;
		}
		local ClassInfo is cls: tc:findClass(name: base);
		if { cls:name != '' && cls:isValueType } then { return true; }
		return tc:isSimpleEnumName(name: base) || tc:bindings:isClassModelEnum(c: cls);
	}

	## Returns the deepest active lock-borrow depth (> 0) referenced by [expr], or 0 if not borrowed.
	Function of Int is lockBorrowDepth(Expression is expr){
		return lockBorrowDepthInMap(expr: expr, borrowed: tc:lockBorrowedVars);
	}

	## True when [expr] evaluates to a mutable reference (or closure/literal containing one) borrowed from an active `||T||:with` lock.
	Function of Boolean is isLockBorrowedExpr(Expression is expr){
		return lockBorrowDepthInMap(expr: expr, borrowed: tc:lockBorrowedVars) > 0;
	}

	## Rejects passing a lock-borrowed value into a call on a receiver outside that same lock depth.
	Function is checkLockEscapeInCall(CallData is call){
		if { tc:lockWithDepth <= 0 } then { return; }
		local Int is tgtDepth: if({ call:isBareCall }, { 0 }, { lockBorrowDepth(expr: call:target) });
		times call:args:length() { (Int is ai)
			local Expression is argVal: call:args:get(index: ai):value;
			local Int is argDepth: lockBorrowDepth(expr: argVal);
			if { argDepth > 0 && argDepth != tgtDepth } then {
				tc:addError(line: tc:currentLine, msg: "Cannot pass lock-borrowed value out of '||...||:with' via '{{call:name}}'.");
			}
		}
	}

	local Function of Int is maxInt(Int is a, Int is b){
		return if({ a > b }, { a }, { b });
	}

	local Function of Int is exprRefBorrowedDepth(Expression is expr, Map of Int is borrowed, Map of Boolean is shadowed){
		return match(on: expr, when: [
			Expression:Ident: local Function of Int(String is nm){
				if { shadowed:has(key: nm) } then { return 0; }
				return borrowed:get(key: nm, default: 0);
			},
			Expression:FieldAccess: local Function of Int(Expression is t, String is _f){
				return exprRefBorrowedDepth(expr: t, borrowed: borrowed, shadowed: shadowed);
			},
			Expression:Index: local Function of Int(Expression is t, Expression is i){
				return maxInt(
					a: exprRefBorrowedDepth(expr: t, borrowed: borrowed, shadowed: shadowed),
					b: exprRefBorrowedDepth(expr: i, borrowed: borrowed, shadowed: shadowed)
				);
			},
			Expression:Cast: local Function of Int(Expression is t, String is _ty){
				return exprRefBorrowedDepth(expr: t, borrowed: borrowed, shadowed: shadowed);
			},
			Expression:Path: local Function of Int([String] is segs){
				if { segs:length() == 0 || shadowed:has(key: segs:get(index: 0)) } then { return 0; }
				return borrowed:get(key: segs:get(index: 0), default: 0);
			},
			Expression:ArrayLit: local Function of Int([Expression] is items){
				local Int is best: 0;
				times items:length() { (Int is ii)
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: items:get(index: ii), borrowed: borrowed, shadowed: shadowed));
				}
				return best;
			},
			Expression:MapLit: local Function of Int([Expression] is keys, [Expression] is values){
				local Int is best: 0;
				times keys:length() { (Int is ki)
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: keys:get(index: ki), borrowed: borrowed, shadowed: shadowed));
				}
				times values:length() { (Int is vi)
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: values:get(index: vi), borrowed: borrowed, shadowed: shadowed));
				}
				return best;
			},
			Expression:Call: local Function of Int(CallData is cd){
				local Int is best: exprRefBorrowedDepth(expr: cd:target, borrowed: borrowed, shadowed: shadowed);
				times cd:args:length() { (Int is ai)
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: cd:args:get(index: ai):value, borrowed: borrowed, shadowed: shadowed));
				}
				return best;
			},
			Expression:AnonFn: local Function of Int(Type is _rt, [Parameter] is ps, [Statement] is body){
				local Map of Boolean is innerSh: Map();
				local Array of String is sks: shadowed:keys();
				times sks:length() { (Int is si) innerSh:set(key: sks:get(index: si, default: ''), value: true); }
				times ps:length() { (Int is pi) innerSh:set(key: ps:get(index: pi):name, value: true); }
				return stmtsRefBorrowedDepth(stmts: body, borrowed: borrowed, shadowed: innerSh);
			},
			else: { 0 }
		]);
	}

	local Function of Int is stmtsRefBorrowedDepth([Statement] is stmts, Map of Int is borrowed, Map of Boolean is shadowed){
		local Int is best: 0;
		times stmts:length() { (Int is si)
			local Statement is st: stmts:get(index: si);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
					if { hi } then {
						best: maxInt(a: best, b: exprRefBorrowedDepth(expr: ie, borrowed: borrowed, shadowed: shadowed));
					}
					shadowed:set(key: vn, value: true);
				},
				Statement:Assign: local Function(Expression is tg, Expression is ve){
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: tg, borrowed: borrowed, shadowed: shadowed));
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: ve, borrowed: borrowed, shadowed: shadowed));
				},
				Statement:Return: local Function(Expression is re, Boolean is hr){
					if { hr } then {
						best: maxInt(a: best, b: exprRefBorrowedDepth(expr: re, borrowed: borrowed, shadowed: shadowed));
					}
				},
				Statement:Expr: local Function(Expression is e){
					best: maxInt(a: best, b: exprRefBorrowedDepth(expr: e, borrowed: borrowed, shadowed: shadowed));
				}
			] default {}
		}
		return best;
	}

	## True when [cd] is a structural inline control-flow call (`Conditional`/`Loops` or any `as Function` method).
	local Function of Boolean is isControlFlowCall(CallData is cd){
		if { cd:bareProvider == 'Conditional' || cd:bareProvider == 'Loops' } then {
			return true;
		}
		local String is recvBase: cd:target:getSemType():baseName();
		if { recvBase == 'Conditional' || recvBase == 'Loops' } then {
			return true;
		}
		if { recvBase != '' && tc:isRegisteredClassName(name: recvBase) } then {
			local Member is m: tc:lookupAnyMember(className: recvBase, methodName: cd:name);
			if { m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:AS) } then {
				return true;
			}
		}
		if { cd:isBareCall } then {
			local Array of String is provs: tc:bareScopeProviders(methodName: cd:name);
			if { provs:length() == 1 } then {
				local Member is pm: tc:lookupAnyMember(className: provs:get(index: 0, default: ''), methodName: cd:name);
				if { pm:kind == MemberKind:METHOD && pm:hasModifier(kw: Keyword:AS) } then {
					return true;
				}
			}
		}
		return false;
	}

	local Function of Boolean is stmtsReturnAliasedSelf([Statement] is stmts, Map of Int is mutableSelf, Map of Boolean is emptySh){
		local Boolean is aliasesSelf: false;
		times stmts:length() { (Int is si)
			if { !aliasesSelf } then {
				match stmts:get(index: si) when [
					Statement:Return: local Function(Expression is re, Boolean is hr){
						local Boolean is badRet: hr && (exprRefBorrowedDepth(expr: re, borrowed: mutableSelf, shadowed: emptySh) > 0
							|| exprNestedReturnsAliasedSelf(expr: re, mutableSelf: mutableSelf, emptySh: emptySh));
						if { badRet } then {
							aliasesSelf: true;
						}
					},
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
						if { hi } then {
							if { exprNestedReturnsAliasedSelf(expr: ie, mutableSelf: mutableSelf, emptySh: emptySh) } then {
								aliasesSelf: true;
							} else if { exprRefBorrowedDepth(expr: ie, borrowed: mutableSelf, shadowed: emptySh) > 0 } then {
								mutableSelf:set(key: vn, value: 1);
							}
						}
					},
					Statement:Assign: local Function(Expression is tg, Expression is ve){
						if { exprNestedReturnsAliasedSelf(expr: ve, mutableSelf: mutableSelf, emptySh: emptySh) } then {
							aliasesSelf: true;
						} else if { exprRefBorrowedDepth(expr: ve, borrowed: mutableSelf, shadowed: emptySh) > 0 } then {
							match tg when [
								Expression:Ident: local Function(String is vn){ mutableSelf:set(key: vn, value: 1); }
							] default {}
						}
					},
					Statement:Expr: local Function(Expression is e){
						if { exprNestedReturnsAliasedSelf(expr: e, mutableSelf: mutableSelf, emptySh: emptySh) } then {
							aliasesSelf: true;
						}
					}
				] default {}
			}
		}
		if { !aliasesSelf && stmts:length() > 0 } then {
			local Statement is lastSt: stmts:get(index: stmts:length() - 1);
			match lastSt when [
				Statement:Expr: local Function(Expression is le){
					if { exprRefBorrowedDepth(expr: le, borrowed: mutableSelf, shadowed: emptySh) > 0 } then {
						aliasesSelf: true;
					}
				}
			] default {}
		}
		return aliasesSelf;
	}

	local Function of Boolean is exprNestedReturnsAliasedSelf(Expression is expr, Map of Int is mutableSelf, Map of Boolean is emptySh){
		return match(on: expr, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsReturnAliasedSelf(stmts: body, mutableSelf: mutableSelf, emptySh: emptySh);
			},
			Expression:Call: local Function of Boolean(CallData is cd){
				if { !cd:isBareCall && exprNestedReturnsAliasedSelf(expr: cd:target, mutableSelf: mutableSelf, emptySh: emptySh) } then { return true; }
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprNestedReturnsAliasedSelf(expr: cd:args:get(index: ai):value, mutableSelf: mutableSelf, emptySh: emptySh) } then {
						hit: true;
					}
				}
				return hit;
			},
			Expression:MapLit: local Function of Boolean([Expression] is _ks, [Expression] is vs){
				local Boolean is hit: false;
				times vs:length() { (Int is i)
					if { !hit && exprNestedReturnsAliasedSelf(expr: vs:get(index: i), mutableSelf: mutableSelf, emptySh: emptySh) } then {
						hit: true;
					}
				}
				return hit;
			},
			else: { false }
		]);
	}

	## Structurally checks whether calling [cd] on a borrowed receiver is guaranteed to return
	## a fresh object without aliasing `self` or any mutable field of `self`.
	local Function of Boolean is calleeReturnsFreshUnaliased(CallData is cd){
		local String is recvBase: cd:target:getSemType():baseName();
		if { recvBase == '' || !tc:isRegisteredClassName(name: recvBase) } then { return false; }
		local Member is m: tc:lookupAnyMember(className: recvBase, methodName: cd:name);
		if { m:kind != MemberKind:METHOD || m:body:length() == 0 } then { return false; }
		local ClassInfo is cls: tc:findClass(name: recvBase);
		if { cls:name == '' } then { return false; }
		local Map of Int is mutableSelf: Map();
		mutableSelf:set(key: ':', value: 1);
		mutableSelf:set(key: 'self', value: 1);
		mutableSelf:set(key: 'Mem', value: 1);
		times cls:members:length() { (Int is fi)
			local Member is fm: cls:members:get(index: fi);
			if { fm:kind == MemberKind:FIELD && !isLockSafeSem(st: tc:semTypeFromAst(t: fm:memberType)) } then {
				mutableSelf:set(key: fm:name, value: 1);
			}
		}
		return !stmtsReturnAliasedSelf(stmts: m:body, mutableSelf: mutableSelf, emptySh: Map());
	}

	local Function of Int is lockBorrowDepthInMap(Expression is expr, Map of Int is borrowed){
		local SemType is eSem: expr:getSemType();
		if { isLockSafeSem(st: eSem) } then {
			return 0;
		}
		return match(on: expr, when: [
			Expression:Ident: local Function of Int(String is nm){
				return borrowed:get(key: nm, default: 0);
			},
			Expression:FieldAccess: local Function of Int(Expression is target, String is _fld){
				return lockBorrowDepthInMap(expr: target, borrowed: borrowed);
			},
			Expression:Index: local Function of Int(Expression is target, Expression is _idx){
				return lockBorrowDepthInMap(expr: target, borrowed: borrowed);
			},
			Expression:Cast: local Function of Int(Expression is inner, String is _t, [Expression] is _args){
				return lockBorrowDepthInMap(expr: inner, borrowed: borrowed);
			},
			Expression:Path: local Function of Int([String] is segs){
				if { segs:length() == 0 } then { return 0; }
				return borrowed:get(key: segs:get(index: 0), default: 0);
			},
			Expression:ArrayLit: local Function of Int([Expression] is items){
				local Int is best: 0;
				times items:length() { (Int is ii)
					best: maxInt(a: best, b: lockBorrowDepthInMap(expr: items:get(index: ii), borrowed: borrowed));
				}
				return best;
			},
			Expression:MapLit: local Function of Int([Expression] is keys, [Expression] is values){
				local Int is best: 0;
				times keys:length() { (Int is ki)
					best: maxInt(a: best, b: lockBorrowDepthInMap(expr: keys:get(index: ki), borrowed: borrowed));
				}
				times values:length() { (Int is vi)
					best: maxInt(a: best, b: lockBorrowDepthInMap(expr: values:get(index: vi), borrowed: borrowed));
				}
				return best;
			},
			Expression:AnonFn: local Function of Int(Type is _rt, [Parameter] is ps, [Statement] is body){
				local Map of Boolean is sh: Map();
				times ps:length() { (Int is pi) sh:set(key: ps:get(index: pi):name, value: true); }
				return stmtsRefBorrowedDepth(stmts: body, borrowed: borrowed, shadowed: sh);
			},
			Expression:Call: local Function of Int(CallData is cd){
				if { isControlFlowCall(cd: cd) } then {
					local Int is best: 0;
					times cd:args:length() { (Int is ai)
						best: maxInt(a: best, b: lockBorrowDepthInMap(expr: cd:args:get(index: ai):value, borrowed: borrowed));
					}
					return best;
				}
				if { cd:isBareCall || calleeReturnsFreshUnaliased(cd: cd) } then {
					return 0;
				}
				return lockBorrowDepthInMap(expr: cd:target, borrowed: borrowed);
			},
			else: { 0 }
		]);
	}

	local Function of Boolean is stmtEscapesBorrowed(Statement is stmt, Map of Int is borrowed, Map of Boolean is selfFields, Boolean is retIsSafe){
		return match(on: stmt, when: [
			Statement:VarDecl: local Function of Boolean([String] is _mods, Type is _vt, String is vName, Expression is initE, Boolean is hasInit){
				if { hasInit } then {
					local Int is bd: lockBorrowDepthInMap(expr: initE, borrowed: borrowed);
					if { bd > 0 } then {
						borrowed:set(key: vName, value: bd);
					}
				}
				return false;
			},
			Statement:Assign: local Function of Boolean(Expression is tgt, Expression is valE){
				local Int is valDepth: lockBorrowDepthInMap(expr: valE, borrowed: borrowed);
				if { valDepth == 0 } then {
					return false;
				}
				return match(on: tgt, when: [
					Expression:Ident: local Function of Boolean(String is nm){
						if { selfFields:has(key: nm) } then { return true; }
						borrowed:set(key: nm, value: valDepth);
						return false;
					},
					Expression:FieldAccess: local Function of Boolean(Expression is ft, String is _fn){
						return lockBorrowDepthInMap(expr: ft, borrowed: borrowed) != valDepth;
					},
					Expression:Index: local Function of Boolean(Expression is it, Expression is _ie){
						return lockBorrowDepthInMap(expr: it, borrowed: borrowed) != valDepth;
					},
					Expression:Path: local Function of Boolean([String] is segs){
						return segs:length() == 0 || borrowed:get(key: segs:get(index: 0), default: 0) != valDepth;
					},
					else: { true }
				]);
			},
			Statement:Return: local Function of Boolean(Expression is retE, Boolean is hasRet){
				if { retIsSafe } then { return false; }
				return hasRet && lockBorrowDepthInMap(expr: retE, borrowed: borrowed) > 0;
			},
			Statement:Expr: local Function of Boolean(Expression is e){
				return exprEscapesBorrowed(expr: e, borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe);
			},
			else: { false }
		]);
	}

	local Function of Boolean is exprEscapesBorrowed(Expression is expr, Map of Int is borrowed, Map of Boolean is selfFields, Boolean is retIsSafe){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				local Int is tgtDepth: if({ cd:isBareCall }, { 0 }, { lockBorrowDepthInMap(expr: cd:target, borrowed: borrowed) });
				local Boolean is hit: false;
				local Boolean is isBranch: isControlFlowCall(cd: cd);
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					if { !isBranch } then {
						local Int is argDepth: lockBorrowDepthInMap(expr: av, borrowed: borrowed);
						if { argDepth > 0 && argDepth != tgtDepth } then {
							hit: true;
						}
					}
					if { exprEscapesBorrowed(expr: av, borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe) } then {
						hit: true;
					}
				}
				return hit || (!cd:isBareCall && exprEscapesBorrowed(expr: cd:target, borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe));
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsEscapeBorrowed(stmts: body, borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe);
			},
			else: { false }
		]);
	}

	local Function of Boolean is stmtsEscapeBorrowed([Statement] is stmts, Map of Int is borrowed, Map of Boolean is selfFields, Boolean is retIsSafe){
		local Int is si: 0;
		while { si < stmts:length() } {
			if { stmtEscapesBorrowed(stmt: stmts:get(index: si), borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe) } then {
				return true;
			}
			si++;
		}
		if { !retIsSafe && stmts:length() > 0 } then {
			local Statement is lastSt: stmts:get(index: stmts:length() - 1);
			local Boolean is implicitLeak: false;
			match lastSt when [
				Statement:Expr: local Function(Expression is lastEx){
					if { lockBorrowDepthInMap(expr: lastEx, borrowed: borrowed) > 0 } then {
						implicitLeak: true;
					}
				}
			] default {}
			if { implicitLeak } then { return true; }
		}
		return false;
	}

	local Function is collectAllSelfFields(ClassInfo is cls, Map of Boolean is out, Map of Boolean is visited){
		local String is key: tc:classLookupKey(cls: cls);
		if { key == '' || visited:has(key: key) } then { return; }
		visited:set(key: key, value: true);
		times cls:members:length() { (Int is fi)
			local Member is fm: cls:members:get(index: fi);
			if { fm:kind == MemberKind:FIELD } then {
				out:set(key: fm:name, value: true);
			}
		}
		times cls:baseClasses:length() { (Int is bi)
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: cls:baseClasses:get(index: bi));
			if { bCls:name != '' } then {
				collectAllSelfFields(cls: bCls, out: out, visited: visited);
			}
		}
	}

	local Function of Boolean is verifySingleMethodBodyNoEscape(ClassInfo is cls, Member is m, String is ownerCls, String is methodName){
		if { m:params:length() == 0 } then { return true; }
		if { m:body:length() == 0 } then {
			tc:addError(line: tc:currentLine, msg: "Method '{{ownerCls}}:{{methodName}}' has no concrete body and cannot be verified for '||...||:with'.");
			return false;
		}
		local Map of Boolean is selfFields: Map();
		local Map of Boolean is visited: Map();
		collectAllSelfFields(cls: cls, out: selfFields, visited: visited);
		local Map of Int is borrowed: Map();
		borrowed:set(key: m:params:get(index: 0):name, value: 1);
		local SemType is retSem: tc:semReturnTypeFromAst(t: m:memberType);
		local Boolean is retIsSafe: isLockSafeSem(st: retSem);
		if { stmtsEscapeBorrowed(stmts: m:body, borrowed: borrowed, selfFields: selfFields, retIsSafe: retIsSafe) } then {
			tc:addError(line: tc:currentLine, msg: "Method '{{ownerCls}}:{{methodName}}' escapes its locked parameter and cannot be passed to '||...||:with'.");
			return false;
		}
		return true;
	}

	## Structurally verifies that a resolved method reference passed to `||T||:with`
	## does not escape its first parameter into fields (including inherited), outer containers,
	## closures, or its return value, and checks all overriding subclasses for instance methods.
	Function is checkMethodRefDoesNotEscape(String is ownerCls, String is methodName, Int is overloadIdx, Boolean is isHeld){
		local ClassInfo is cls: tc:findClass(name: ownerCls);
		if { cls:name == '' } then { return; }
		local Int is matchCount: 0;
		local Member is found: (
			kind: MemberKind:METHOD,
			name: '',
			memberType: Type:EMPTY,
			params: [],
			body: [],
			hasInit: false,
			initExpr: Expression:Unknown,
			modifiers: []
		);
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName && m:hasModifier(kw: Keyword:HELD) == isHeld } then {
				if { matchCount == overloadIdx } then {
					found: m;
				}
				matchCount++;
			}
		}
		if { found:name == '' } then { return; }
		if { !verifySingleMethodBodyNoEscape(cls: cls, m: found, ownerCls: ownerCls, methodName: methodName) } then {
			return;
		}
		if { !isHeld } then {
			local Array of String is allKeys: tc:registeredClasses:keys();
			times allKeys:length() { (Int is ki)
				local String is subKey: allKeys:get(index: ki, default: '');
				if { subKey != '' && subKey != ownerCls && tc:isSubclassOf(subName: subKey, baseName: ownerCls) } then {
					local ClassInfo is subCls: tc:findClass(name: subKey);
					times subCls:members:length() { (Int is smi)
						local Member is sm: subCls:members:get(index: smi);
						if { sm:kind == MemberKind:METHOD && sm:name == methodName && !sm:hasModifier(kw: Keyword:HELD) } then {
							verifySingleMethodBodyNoEscape(cls: subCls, m: sm, ownerCls: subKey, methodName: methodName);
						}
					}
				}
			}
		}
	}
}
