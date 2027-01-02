#! Package base:plugin:specnative
#! Computes provably acyclic [IrStruct] types so [SpecNativeLowerer] allocates
#! them via `spec_rt_alloc_acyclic` (`sf |= 16`), skipping cycle-root tracking.

Class is AcyclicStructAnalysis{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrStruct],
		['base', 'struct', Map]
	];

	local Function of Boolean is hasCustomVisitOrAny(IrStruct is st){
		local Boolean is found: false;
		each st:vtableMethodNames { (String is mn)
			if { mn == 'visitArc' } then { found: true; }
		}
		each st:metaMethodNames { (String is mn)
			if { mn == 'visitArc' } then { found: true; }
		}
		local Int is fi: 2;
		while { fi < st:fieldNames:length() && !found } {
			if { st:fieldNames:get(index: fi):startsWith(prefix: '_arc_') } then { found: true; }
			fi++;
		}
		return found;
	}

	local Function of Boolean is isScalarOrStringType(String is ft){
		return ft == 'String' || ft == 'Str' || ft == 'Int' || ft == 'Int8' || ft == 'Int16'
			|| ft == 'Int32' || ft == 'Int64' || ft == 'Int128' || ft == 'ISize'
			|| ft == 'UInt8' || ft == 'UInt16' || ft == 'UInt32' || ft == 'UInt64'
			|| ft == 'UInt128' || ft == 'USize' || ft == 'Float' || ft == 'Float32'
			|| ft == 'Float64' || ft == 'Boolean' || ft == 'Byte' || ft == 'Rune'
			|| ft == 'RawPtr';
	}

	local Function of Boolean is pushTypeDep(String is ft, Map of String is nameByKey, [String] is outDeps){
		if { isScalarOrStringType(ft: ft) } then { return true; }
		local String is depName: nameByKey:get(key: ft, default: '');
		if { depName != '' } then {
			outDeps:push(item: depName);
			return true;
		}
		return false;
	}

	local Function of Boolean is collectSpecializedContainerDeps(String is sname, Map of String is nameByKey, [String] is outDeps){
		if { sname:startsWith(prefix: 'Array__') } then {
			return pushTypeDep(ft: sname:substring(start: 7, end: sname:length()), nameByKey: nameByKey, outDeps: outDeps);
		}
		if { sname:startsWith(prefix: 'List__') } then {
			return pushTypeDep(ft: sname:substring(start: 6, end: sname:length()), nameByKey: nameByKey, outDeps: outDeps);
		}
		if { sname:startsWith(prefix: 'Map__') } then {
			local String is rest: sname:substring(start: 5, end: sname:length());
			local Int is sep: rest:indexOf(search: '__', default: -1);
			if { sep <= 0 } then { return false; }
			local String is kType: rest:substring(start: 0, end: sep);
			local String is vType: rest:substring(start: sep + 2, end: rest:length());
			if { vType:contains(needle: '__') } then { return false; }
			return pushTypeDep(ft: kType, nameByKey: nameByKey, outDeps: outDeps)
				&& pushTypeDep(ft: vType, nameByKey: nameByKey, outDeps: outDeps);
		}
		return false;
	}

	local Function of Boolean is collectStructDeps(
		IrStruct is st,
		Map of String is nameByKey,
		Map of Boolean is customVisit,
		[String] is outDeps
	){
		if { st:isAnonymous || st:name == 'SpecUnion' } then { return false; }
		if { st:name:startsWith(prefix: 'Array__') || st:name:startsWith(prefix: 'List__') || st:name:startsWith(prefix: 'Map__') } then {
			return collectSpecializedContainerDeps(sname: st:name, nameByKey: nameByKey, outDeps: outDeps);
		}
		if { customVisit:get(key: st:name, default: false) } then { return false; }
		local Map[Int, String] is typeByIdx: Map();
		times st:metaFieldIndices:length() { (Int is mfi)
			if { mfi < st:metaFieldTypes:length() } then {
				typeByIdx:set(key: st:metaFieldIndices:get(index: mfi), value: st:metaFieldTypes:get(index: mfi));
			}
		}
		local Boolean is candidate: true;
		local Int is arcFields: 0;
		local Int is fi: 2;
		while { fi < st:fieldIsArc:length() && candidate } {
			if { st:fieldIsArc:get(index: fi) } then {
				arcFields++;
				local String is ft: typeByIdx:get(key: fi, default: '');
				if { ft != 'String' && ft != 'Str' } then {
					local String is depName: nameByKey:get(key: ft, default: '');
					if { depName != '' } then {
						outDeps:push(item: depName);
					} else {
						candidate: false;
					}
				}
			}
			fi++;
		}
		if { candidate && arcFields == 0 && st:visitFn != '' && st:visitFn != 'null' } then {
			return false;
		}
		return candidate;
	}

	local Function of Boolean is typeTreeInSet(
		String is clsName,
		Map of Boolean is setA,
		Map of Boolean is setB,
		Map[String, [String]] is children
	){
		local [String] is stack: [clsName];
		local Map of Boolean is visited: Map();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			if { !visited:has(key: cur) } then {
				visited:set(key: cur, value: true);
				if { !setA:get(key: cur, default: false) && !setB:get(key: cur, default: false) } then { return false; }
				each children:get(key: cur, default: []) { (String is sub)
					if { !visited:has(key: sub) } then { stack:push(item: sub); }
				}
			}
		}
		return true;
	}

	local Function is markCustomVisitDescendants(
		[IrStruct] is structs,
		Map[String, [String]] is children,
		Map of Boolean is customVisit
	){
		local [String] is stack: [];
		each structs { (IrStruct is st)
			if { hasCustomVisitOrAny(st: st) } then {
				customVisit:set(key: st:name, value: true);
				stack:push(item: st:name);
			}
		}
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			each children:get(key: cur, default: []) { (String is sub)
				if { !customVisit:get(key: sub, default: false) } then {
					customVisit:set(key: sub, value: true);
					stack:push(item: sub);
				}
			}
		}
	}

	local Function is propagateAcyclic(
		[IrStruct] is pending,
		Map[String, [String]] is depsMap,
		Map[String, [String]] is children,
		Map of Boolean is acyclic
	){
		local Map of Boolean is empty: Map();
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			each pending { (IrStruct is st)
				if { !acyclic:get(key: st:name, default: false) } then {
					local [String] is deps: depsMap:get(key: st:name, default: []);
					local Boolean is allOk: true;
					local Int is di: 0;
					while { di < deps:length() && allOk } {
						if { !typeTreeInSet(clsName: deps:get(index: di), setA: acyclic, setB: empty, children: children) } then {
							allOk: false;
						}
						di++;
					}
					if { allOk } then {
						acyclic:set(key: st:name, value: true);
						changed: true;
					}
				}
			}
		}
	}

	local Function is markPureImmutableEnums(
		[IrStruct] is pending,
		Map[String, [String]] is depsMap,
		Map[String, [String]] is children,
		Map of Boolean is acyclic
	){
		local Map of Boolean is pureEnum: Map();
		local [String] is stack: ['Enum'];
		local Map of Boolean is enumVisited: Map();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			if { !enumVisited:has(key: cur) } then {
				enumVisited:set(key: cur, value: true);
				each children:get(key: cur, default: []) { (String is sub)
					if { !enumVisited:has(key: sub) } then { stack:push(item: sub); }
				}
			}
		}
		each pending { (IrStruct is st)
			if { enumVisited:has(key: st:name) && !acyclic:get(key: st:name, default: false) } then {
				pureEnum:set(key: st:name, value: true);
			}
		}
		if { pureEnum:length() == 0 } then { return; }
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			each pending { (IrStruct is st)
				if { pureEnum:get(key: st:name, default: false) } then {
					local [String] is deps: depsMap:get(key: st:name, default: []);
					local Boolean is allOk: true;
					local Int is di: 0;
					while { di < deps:length() && allOk } {
						if { !typeTreeInSet(clsName: deps:get(index: di), setA: acyclic, setB: pureEnum, children: children) } then {
							allOk: false;
						}
						di++;
					}
					if { !allOk } then {
						pureEnum:set(key: st:name, value: false);
						changed: true;
					}
				}
			}
		}
		each pending { (IrStruct is st)
			if { pureEnum:get(key: st:name, default: false) } then {
				acyclic:set(key: st:name, value: true);
			}
		}
	}

	## Returns the set of provably acyclic struct names in [structs].
	Function of Map of Boolean is compute([IrStruct] is structs){
		local Map of Boolean is acyclic: Map();
		local Map of String is nameByKey: Map();
		local Map[String, [String]] is children: Map();
		each structs { (IrStruct is st)
			nameByKey:set(key: st:name, value: st:name);
			if { st:qualifiedName != '' && st:qualifiedName != st:name } then {
				if { nameByKey:has(key: st:qualifiedName) } then {
					nameByKey:set(key: st:qualifiedName, value: '');
				} else {
					nameByKey:set(key: st:qualifiedName, value: st:name);
				}
			}
			if { st:fullName != '' } then { nameByKey:set(key: st:fullName, value: st:name); }
		}
		each structs { (IrStruct is st)
			each st:baseNames { (String is b)
				local String is bName: nameByKey:get(key: b, default: '');
				if { bName != '' } then {
					local [String] is list: children:get(key: bName, default: []);
					list:push(item: st:name);
					children:set(key: bName, value: list);
				}
			}
		}
		local Map of Boolean is customVisit: Map();
		markCustomVisitDescendants(structs: structs, children: children, customVisit: customVisit);
		local [IrStruct] is pending: [];
		local Map[String, [String]] is depsMap: Map();
		each structs { (IrStruct is st)
			local [String] is deps: [];
			if { collectStructDeps(st: st, nameByKey: nameByKey, customVisit: customVisit, outDeps: deps) } then {
				if { deps:length() == 0 } then {
					acyclic:set(key: st:name, value: true);
				} else {
					pending:push(item: st);
					depsMap:set(key: st:name, value: deps);
				}
			}
		}
		propagateAcyclic(pending: pending, depsMap: depsMap, children: children, acyclic: acyclic);
		markPureImmutableEnums(pending: pending, depsMap: depsMap, children: children, acyclic: acyclic);
		propagateAcyclic(pending: pending, depsMap: depsMap, children: children, acyclic: acyclic);
		return acyclic;
	}
}
