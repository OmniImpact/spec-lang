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
		['base', 'sys', as Reflection()],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	Function is checkThreadScopeOpenArgs(CallData is call){
		if({ tc:namespaceEquals(segs: tc:currentClassDef:namespaceSegments(), want: Array(['base', 'sys', 'thread'])) }, {
			return;
		});
		local Boolean is hasOnErrorArg: false;
		local Int is ai: 0;
		while({ ai < call:args:length() }, {
			local NamedArg is arg: call:args:get(index: ai);
			if({ arg:name == 'onError' }, {
				hasOnErrorArg: true;
				match(on: arg:value, when: [
					Expression:AnonFn: local Function(Type is fnRetT, [Parameter] is _p, [Statement] is _b){
						local String is rt: tc:resolveReturnType(t: fnRetT);
						if({ rt != Primitive:BOOLEAN:value() }, {
							tc:addError(line: tc:currentLine, msg: "ThreadScope:open 'onError' handler must return Boolean (true if handled, false to keep bubbling), found '{{rt}}'.");
						});
					}
				], default: {});
			});
			ai++;
		});
		if({ !hasOnErrorArg && !tc:classHasCustomErrorHandler(className: tc:currentClassName) }, {
			tc:addError(line: tc:currentLine, msg: "ThreadScope:open requires either an 'onError:' handler argument or an enclosing class that replaces 'SpecErrorHandler'.");
		});
	}

	Function of Boolean is classHasInstanceFields(String is clsName, Map of String to Boolean is visited){
		if({ clsName == '' || visited:has(key: clsName) }, { return false; });
		visited:set(key: clsName, value: true);
		local ClassInfo is cls: tc:findClass(name: clsName);
		if({ cls:name == '' }, { return false; });
		local Boolean is found: false;
		times(count: cls:members:length(), worker: local Function(Int is mi){
			if({ !found }, {
				local Member is m: cls:members:get(index: mi);
				local Boolean is isInstanceField: m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD)
					&& m:name != 'using' && m:name != 'namespace' && m:name != 'castable'
					&& !m:name:startsWith(prefix: '_import_');
				if({ isInstanceField }, {
					found: true;
				});
			});
		});
		if({ found }, { return true; });
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			if({ !found }, {
				local String is bname: cls:baseClasses:get(index: bi);
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: bname);
				if({ bCls:name != '' && classHasInstanceFields(clsName: tc:classLookupKey(cls: bCls), visited: visited) }, {
					found: true;
				});
			});
		});
		return found;
	}

	Function of Boolean is isThreadSafeCaptureType(String is t){
		if({ t == '' }, { return true; });
		local SemType is st: tc:parseSemType(s: t);
		local String is base: st:baseName();
		if({ base == '' }, { return true; });
		if({ base:contains(needle: ':') }, {
			local Array of String is segs: base:split(delimiter: ':');
			if({ segs:length() > 0 }, {
				base: segs:get(index: segs:length() - 1);
			});
		});
		if({ base == 'Int' || base == 'Float' || base == 'Boolean' || base == 'Byte' || base == 'UInt' || base == 'I8' || base == 'I16' || base == 'I32' || base == 'I64' || base == 'U8' || base == 'U16' || base == 'U32' || base == 'U64' || base == 'F32' || base == 'F64' || base == 'Void' || base == 'String' || base == 'Str' || base == 'Function' || base == 'Any' }, {
			return true;
		});
		if({ base == 'Shared' || base == 'ReadOnly' || base == 'Channel' || base == 'Task' || base == 'ThreadScope' || base == 'SpinLock' || base == 'RowSlice' || base == 'ParallelBatch' || base == 'Flow' }, {
			return true;
		});
		if({ tc:allEnumNames:has(key: base) || tc:bindings:isClassModelEnum(c: tc:findClass(name: base)) }, {
			return true;
		});
		local Map of String to Boolean is vis: Map();
		if({ !classHasInstanceFields(clsName: base, visited: vis) }, {
			return true;
		});
		return false;
	}

	Function is reportUnsafeSelfCapture(Map of String to Boolean is reported){
		if({ reported:has(key: '__self__') }, { return; });
		if({ isThreadSafeCaptureType(t: tc:currentClassName) }, { return; });
		reported:set(key: '__self__', value: true);
		tc:addError(line: tc:currentLine, msg: "Cannot capture mutable 'self' ('{{tc:currentClassName}}') in concurrent task; wrap shared state in 'Shared of T' or 'ReadOnly of T'.");
	}

	Function is reportUnsafeLocalCapture(String is varName, Map of String to Boolean is reported){
		if({ reported:has(key: varName) }, { return; });
		local String is vType: tc:localVars:get(key: varName, default: SemType:Empty):toKey();
		if({ isThreadSafeCaptureType(t: vType) }, { return; });
		reported:set(key: varName, value: true);
		tc:addError(
			line: tc:currentLine,
			msg: "Cannot capture mutable '{{varName}}' of type '{{tc:displayType(t: vType)}}' in concurrent task; wrap it in 'Shared of T', 'ReadOnly of T', or pass via 'Channel'."
		);
	}

	Function is scanSpawnExpr(Expression is expr, Map of String to Boolean is shadowed, Map of String to Boolean is reported){
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				if({ name == ':' || name == 'self' }, {
					reportUnsafeSelfCapture(reported: reported);
				}, {
					if({ !shadowed:has(key: name) }, {
						if({ tc:localVars:has(key: name) }, {
							reportUnsafeLocalCapture(varName: name, reported: reported);
						}, {
							if({ tc:fieldTypes:has(key: name) }, {
								reportUnsafeSelfCapture(reported: reported);
							});
						});
					});
				});
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() >= 1 }, {
					local String is seg0: segments:get(index: 0);
					if({ seg0 == ':' || seg0 == 'self' }, {
						reportUnsafeSelfCapture(reported: reported);
					}, {
						if({ !shadowed:has(key: seg0) && tc:localVars:has(key: seg0) }, {
							reportUnsafeLocalCapture(varName: seg0, reported: reported);
						});
					});
				});
			},
			Expression:Call: local Function(CallData is c){
				times(count: c:args:length(), worker: local Function(Int is ai){
					scanSpawnExpr(expr: c:args:get(index: ai):value, shadowed: shadowed, reported: reported);
				});
				local Boolean is handledTarget: false;
				match(on: c:target, when: [
					Expression:Ident: local Function(String is tname){
						if({ tname == ':' || tname == 'self' }, {
							handledTarget: true;
							if({ c:name != 'raiseError' }, {
								if({ !c:isBareCall || tc:findMemberOwnerClass(className: tc:currentClassName, memberName: c:name) != '' }, {
									reportUnsafeSelfCapture(reported: reported);
								});
							});
						});
					},
					else: {}
				]);
				if({ !handledTarget }, {
					scanSpawnExpr(expr: c:target, shadowed: shadowed, reported: reported);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _fieldName){
				scanSpawnExpr(expr: target, shadowed: shadowed, reported: reported);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				scanSpawnExpr(expr: target, shadowed: shadowed, reported: reported);
				scanSpawnExpr(expr: index, shadowed: shadowed, reported: reported);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				scanSpawnExpr(expr: left, shadowed: shadowed, reported: reported);
				scanSpawnExpr(expr: right, shadowed: shadowed, reported: reported);
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				scanSpawnExpr(expr: operand, shadowed: shadowed, reported: reported);
			},
			Expression:Cast: local Function(Expression is inner, String is _target, [Expression] is args){
				scanSpawnExpr(expr: inner, shadowed: shadowed, reported: reported);
				times(count: args:length(), worker: local Function(Int is ai){
					scanSpawnExpr(expr: args:get(index: ai), shadowed: shadowed, reported: reported);
				});
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					scanSpawnExpr(expr: items:get(index: ii), shadowed: shadowed, reported: reported);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is ki){
					scanSpawnExpr(expr: keys:get(index: ki), shadowed: shadowed, reported: reported);
				});
				times(count: values:length(), worker: local Function(Int is vi){
					scanSpawnExpr(expr: values:get(index: vi), shadowed: shadowed, reported: reported);
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is innerParams, [Statement] is innerBody){
				local Map of String to Boolean is innerShadowed: Map();
				local Array of String is sKeys: shadowed:keys();
				times(count: sKeys:length(), worker: local Function(Int is si){
					innerShadowed:set(key: sKeys:get(index: si), value: true);
				});
				times(count: innerParams:length(), worker: local Function(Int is pi){
					innerShadowed:set(key: innerParams:get(index: pi):name, value: true);
				});
				scanSpawnStmts(stmts: innerBody, shadowed: innerShadowed, reported: reported);
			},
			else: {}
		]);
	}

	Function is scanSpawnStmts([Statement] is stmts, Map of String to Boolean is shadowed, Map of String to Boolean is reported){
		times(count: stmts:length(), worker: local Function(Int is si){
			match(on: stmts:get(index: si), when: [
				Statement:VarDecl: local Function([String] is _mods, Type is _vt, String is varName, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, {
						scanSpawnExpr(expr: initExpr, shadowed: shadowed, reported: reported);
					});
					shadowed:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					scanSpawnExpr(expr: assignTarget, shadowed: shadowed, reported: reported);
					scanSpawnExpr(expr: assignValue, shadowed: shadowed, reported: reported);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if({ hasReturnExpr }, {
						scanSpawnExpr(expr: returnExpr, shadowed: shadowed, reported: reported);
					});
				},
				Statement:Expr: local Function(Expression is exprStmt){
					scanSpawnExpr(expr: exprStmt, shadowed: shadowed, reported: reported);
				},
				Statement:Forward: local Function([NamedArg] is forwardArgs){
					times(count: forwardArgs:length(), worker: local Function(Int is fi){
						scanSpawnExpr(expr: forwardArgs:get(index: fi):value, shadowed: shadowed, reported: reported);
					});
				},
				else: {}
			]);
		});
	}

	Function is checkSpawnTaskCaptures(CallData is call, String is argName){
		if({ tc:namespaceEquals(segs: tc:currentClassDef:namespaceSegments(), want: Array(['base', 'sys', 'thread'])) }, {
			return;
		});
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is arg: call:args:get(index: ai);
			if({ arg:name == argName || (arg:name == '' && call:args:length() == 1) }, {
				match(on: arg:value, when: [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is body){
						local Map of String to Boolean is shadowed: Map();
						times(count: params:length(), worker: local Function(Int is pi){
							shadowed:set(key: params:get(index: pi):name, value: true);
						});
						local Map of String to Boolean is reported: Map();
						scanSpawnStmts(stmts: body, shadowed: shadowed, reported: reported);
					},
					else: {}
				]);
			});
		});
	}

	Function is checkThreadingCallRules(String is targetType, String is recvName, CallData is call, String is method){
		if({ (targetType == 'ThreadScope' || recvName == 'ThreadScope') && method == 'init' && tc:currentClassName != 'ThreadScope' }, {
			tc:addError(line: tc:currentLine, msg: "Cannot construct 'ThreadScope' directly with 'ThreadScope:init'; use 'ThreadScope:open(body: ...)' so all spawned threads are joined before scope exit.");
		});
		if({ (targetType == 'ThreadScope' || recvName == 'ThreadScope') && method == 'open' }, {
			checkThreadScopeOpenArgs(call: call);
		});
		if({ (targetType == 'ThreadScope' || recvName == 'ThreadScope') && method == 'spawn' }, {
			checkSpawnTaskCaptures(call: call, argName: 'task');
		});
		local Boolean is inThreadPkg: tc:namespaceEquals(
			segs: tc:currentClassDef:namespaceSegments(),
			want: Array(['base', 'sys', 'thread'])
		);
		local Boolean is isScopeInternal: (targetType == 'ThreadScope' || recvName == 'ThreadScope')
			&& (method == 'joinAll' || method == 'destroy' || method == 'registerTask');
		if({ isScopeInternal && !inThreadPkg }, {
			tc:addError(line: tc:currentLine, msg: "Method 'ThreadScope:{{method}}' is internal to 'base:sys:thread'; 'ThreadScope:open' joins all tasks automatically.");
		});
		local Boolean is isTaskInternal: (tc:parseSemType(s: targetType):baseName() == 'Task' || recvName == 'Task')
			&& (method == 'init' || method == 'start' || method == 'markRunning' || method == 'complete'
				|| method == 'completeVoid' || method == 'spawnInScope' || method == 'fail'
				|| method == 'failAddr' || method == 'joinOnly' || method == 'destroy');
		if({ isTaskInternal && !inThreadPkg }, {
			tc:addError(line: tc:currentLine, msg: "Method 'Task:{{method}}' is internal to 'base:sys:thread'; tasks must be spawned via 'scope:spawn(task: ...)' inside a 'ThreadScope:open' block.");
		});
		if({ (targetType == 'Thread' || recvName == 'Thread' || call:bareProvider == 'Thread') && (method == 'threadSpawn' || method == 'threadJoin') }, {
			if({ !tc:namespaceEquals(segs: tc:currentClassDef:namespaceSegments(), want: Array(['base', 'sys', 'thread'])) }, {
				tc:addError(line: tc:currentLine, msg: "Raw thread management ('Thread:{{method}}') is restricted to 'base:sys:thread'; all threads must be spawned inside a 'ThreadScope:open' block.");
			});
		});
	}

	Function of String is inferParallelCall(CallData is call, String is method){
		if({ method == 'sync' || method == 'syncWith' }, {
			local Boolean is hasAction: false;
			local String is actRetT: 'Void';
			times(count: call:args:length(), worker: local Function(Int is ai){
				local NamedArg is arg: call:args:get(index: ai);
				local String is aName: arg:name;
				local SemType is aSem: tc:inferExpressionType(expr: arg:value);
				local String is aType: aSem:toKey();
				if({ aName == 'lock' }, {
					if({ aType != Primitive:INT:value() && aType != 'Any' }, {
						tc:addError(line: tc:currentLine, msg: "Parallel:syncWith 'lock' argument must be Int, found '{{aType}}'.");
					});
				}, {
					if({ aName == 'action' }, {
						hasAction: true;
						if({ !aSem:isFunction() && !aSem:isAny() }, {
							tc:addError(line: tc:currentLine, msg: "Parallel:{{method}} 'action' argument must be a Function, found '{{aType}}'.");
						}, {
							if({ aSem:hasFunctionReturn() }, {
								actRetT: aSem:functionReturn():toKey();
							});
						});
					});
				});
			});
			if({ !hasAction }, {
				tc:addError(line: tc:currentLine, msg: "Parallel:{{method}} requires 'action' named argument.");
			});
			return actRetT;
		});
		local Boolean is hasScope: false;
		local Boolean is hasWorker: false;
		times(count: call:args:length(), worker: local Function(Int is rai){
			local NamedArg is arg: call:args:get(index: rai);
			local String is aName: arg:name;
			local SemType is aSem: tc:inferExpressionType(expr: arg:value);
			local String is aType: aSem:toKey();
			if({ aName == 'scope' }, {
				hasScope: true;
				if({ aType != 'ThreadScope' && aType != 'Any' }, {
					tc:addError(line: tc:currentLine, msg: "Parallel:run 'scope' argument must be ThreadScope, found '{{aType}}'.");
				});
			}, {
				if({ aName == 'threads' || aName == 'iterations' }, {
					if({ aType != Primitive:INT:value() && aType != 'Any' }, {
						tc:addError(line: tc:currentLine, msg: "Parallel:run '{{aName}}' argument must be Int, found '{{aType}}'.");
					});
				}, {
					if({ aName == 'worker' }, {
						hasWorker: true;
						if({ !aSem:isFunction() && !aSem:isAny() }, {
							tc:addError(line: tc:currentLine, msg: "Parallel:run 'worker' argument must be a Function, found '{{aType}}'.");
						}, {
							checkSpawnTaskCaptures(call: call, argName: 'worker');
						});
					});
				});
			});
		});
		if({ !hasScope }, {
			tc:addError(line: tc:currentLine, msg: 'Parallel:run requires \'scope\' (ThreadScope) named argument; all parallel execution must run in a ThreadScope.');
		});
		if({ !hasWorker }, {
			tc:addError(line: tc:currentLine, msg: 'Parallel:run requires \'worker\' named argument.');
		});
		return Primitive:INT:value();
	}

	## True when [t] is `ThreadScope` or embeds `ThreadScope` as a type argument.
	Function of Boolean is containsThreadScopeType(String is t){
		if({ t == 'ThreadScope' }, { return true; });
		if({ t:contains(needle: ':ThreadScope') || t:contains(needle: 'ThreadScope:') || t:contains(needle: ' of ThreadScope') }, {
			return true;
		});
		return false;
	}
}
