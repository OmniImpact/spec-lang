#! Package base:compiler:opt
#! Shared parallel fixed-point analysis identifying noreturn always-panicking IR functions.

Class is PanicAnalysis{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	replace Function is init(){
		return;
	}

	## Returns true when [inst] is a direct call to a panic intrinsic or known [alwaysPanic] function.
	held Function of Boolean is isPanicInst(IrInst is inst, Map of Boolean is alwaysPanic){
		return match(on: inst, when: [
			IrInst:IrCall: local Function of Boolean(
				String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
			){
				local String is bare: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
				return RuntimeSymbols:isPanic(callee: bare) || alwaysPanic:has(key: bare);
			},
			else: { return false; }
		]);
	}

	## Returns true when every reachable path from entry in [fn] hits a noreturn
	## panic call before reaching any Ret instruction.
	held Function of Boolean is fnAlwaysPanics(IrFunction is fn, Map of Boolean is alwaysPanic){
		if { fn:blocks:length() == 0 } then { return false; }
		local Map of Int is lblIdx: Map();
		times fn:blocks:length() { (Int is bi)
			lblIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		local [Int] is work: [0];
		local Map of Boolean is vis: Map();
		vis:set(key: fn:blocks:get(index: 0):label, value: true);
		local Int is wi: 0;
		local Boolean is sawPanic: false;
		while { wi < work:length() } {
			local IrBlock is blk: fn:blocks:get(index: work:get(index: wi));
			wi++;
			local Boolean is blkPanicked: false;
			local Int is ii: 0;
			while { ii < blk:insts:length() && !blkPanicked } {
				local IrInst is inst: blk:insts:get(index: ii);
				if { PanicAnalysis:isPanicInst(inst: inst, alwaysPanic: alwaysPanic) } then {
					blkPanicked: true;
					sawPanic: true;
				} else {
					local Int is st: match(on: inst, when: [
						IrInst:Ret: { return 1; },
						IrInst:Br: local Function of Int(String is target){
							if { lblIdx:has(key: target) && !vis:has(key: target) } then {
								vis:set(key: target, value: true);
								work:push(item: lblIdx:get(key: target, default: 0));
							}
							return 0;
						},
						IrInst:CondBr: local Function of Int(String is _c, String is tLbl, String is eLbl){
							if { lblIdx:has(key: tLbl) && !vis:has(key: tLbl) } then {
								vis:set(key: tLbl, value: true);
								work:push(item: lblIdx:get(key: tLbl, default: 0));
							}
							if { lblIdx:has(key: eLbl) && !vis:has(key: eLbl) } then {
								vis:set(key: eLbl, value: true);
								work:push(item: lblIdx:get(key: eLbl, default: 0));
							}
							return 0;
						},
						else: { return 0; }
					]);
					if { st == 1 } then { return false; }
				}
				ii++;
			}
		}
		return sawPanic;
	}

	local held Function of Boolean is fnCallsAny(IrFunction is fn, Map of Boolean is targets){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is hit: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of Boolean(
						String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args
					){
						local String is bare: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
						return targets:has(key: bare);
					},
					else: { return false; }
				]);
				if { hit } then { return true; }
				ii++;
			}
			bi++;
		}
		return false;
	}

	local Function of [String] is scanRange(
		IrModule is mod, Map of Boolean is curPanic, Map of Boolean is frontier, Boolean is filterFrontier, Int is sIdx, Int is eIdx
	){
		local [String] is found: [];
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && !curPanic:has(key: fn:name) } then {
				if { !filterFrontier || PanicAnalysis:fnCallsAny(fn: fn, targets: frontier) } then {
					if { PanicAnalysis:fnAlwaysPanics(fn: fn, alwaysPanic: curPanic) } then {
						found:push(item: fn:name);
					}
				}
			}
		}
		return found;
	}

	local Function of Task of [String] is spawnScanWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is curPanic, Map of Boolean is frontier,
		Boolean is filterFrontier, Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is curQ: ();
		local >>Map of Boolean<< is frQ: ();
		local >>PanicAnalysis<< is paQ: ();
		modQ:push(item: mod);
		curQ:push(item: curPanic);
		frQ:push(item: frontier);
		paQ:push(item: :);
		return scope:spawnTyped(task: local Function of [String](){
			local PanicAnalysis is pa: paQ:pop(default: PanicAnalysis());
			return pa:scanRange(
				mod: modQ:pop(default: IrModule()),
				curPanic: curQ:pop(default: Map()),
				frontier: frQ:pop(default: Map()),
				filterFrontier: filterFrontier,
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	## Computes all always-panicking defined functions in [mod] serially.
	held Function of Map of Boolean is compute(IrModule is mod, Map of Boolean is seedPanic: Map()){
		local Map of Boolean is alwaysPanic: Map();
		each seedPanic:keys() { (String is sk)
			alwaysPanic:set(key: sk, value: true);
		}
		local Map of Boolean is frontier: Map();
		local PanicAnalysis is pa: ();
		local Boolean is filterFrontier: false;
		local Boolean is keepGoing: true;
		while { keepGoing } {
			local [String] is added: pa:scanRange(
				mod: mod, curPanic: alwaysPanic, frontier: frontier,
				filterFrontier: filterFrontier, sIdx: 0, eIdx: mod:functions:length()
			);
			if { added:length() == 0 } then {
				keepGoing: false;
			} else {
				frontier: Map();
				each added { (String is fnm)
					alwaysPanic:set(key: fnm, value: true);
					frontier:set(key: fnm, value: true);
				}
				filterFrontier: true;
			}
		}
		return alwaysPanic;
	}

	## Computes all always-panicking defined functions in [mod] using [threads] workers in [scope].
	held Function of Map of Boolean is computeScoped(
		IrModule is mod, ThreadScope is scope, Int is threads: 1, Map of Boolean is seedPanic: Map()
	){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			return PanicAnalysis:compute(mod: mod, seedPanic: seedPanic);
		}
		local PanicAnalysis is pa: ();
		local Map of Boolean is alwaysPanic: Map();
		each seedPanic:keys() { (String is sk)
			alwaysPanic:set(key: sk, value: true);
		}
		local Map of Boolean is frontier: Map();
		local Boolean is filterFrontier: false;
		local Boolean is keepGoing: true;
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;

		while { keepGoing } {
			local Map of Boolean is snapPanic: Map();
			each alwaysPanic:keys() { (String is pk)
				snapPanic:set(key: pk, value: true);
			}
			Process:mapFreeze(m: snapPanic);
			Process:mapFreeze(m: frontier);

			local [Task of [String]] is tasks: [];
			local Int is curStart: 0;
			times nWorkers { (Int is w)
				local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
				local Int is sIdx: curStart;
				local Int is eIdx: curStart + cnt;
				curStart: eIdx;
				tasks:push(item: pa:spawnScanWorker(
					scope: scope, mod: mod, curPanic: snapPanic, frontier: frontier,
					filterFrontier: filterFrontier, sIdx: sIdx, eIdx: eIdx
				));
			}

			local Map of Boolean is nextFrontier: Map();
			local Boolean is anyAdded: false;
			times tasks:length() { (Int is wi)
				local [String] is added: tasks:get(index: wi):await();
				each added { (String is fnm)
					if { !alwaysPanic:has(key: fnm) } then {
						alwaysPanic:set(key: fnm, value: true);
						nextFrontier:set(key: fnm, value: true);
						anyAdded: true;
					}
				}
			}
			if { !anyAdded } then {
				keepGoing: false;
			} else {
				frontier: nextFrontier;
				filterFrontier: true;
			}
		}
		return alwaysPanic;
	}

	local held Function is scanPreOptNoReturn(IrModule is mod, Map of Boolean is alwaysPanic){
		if { mod:detachedPreOptFns:length() == 0 } then { return; }
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times mod:detachedPreOptFns:length() { (Int is fi)
				local IrFunction is fn: mod:detachedPreOptFns:get(index: fi);
				if { !fn:isExternal && !alwaysPanic:has(key: fn:name) } then {
					if { PanicAnalysis:fnAlwaysPanics(fn: fn, alwaysPanic: alwaysPanic) } then {
						alwaysPanic:set(key: fn:name, value: true);
						fn:isNoReturn: true;
						changed: true;
					}
				}
			}
		}
	}

	## Marks `fn:isNoReturn = true` for all always-panicking functions in [mod] and returns the set.
	held Function of Map of Boolean is markNoReturnScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Map of Boolean is seedPanic: Map();
		PanicAnalysis:scanPreOptNoReturn(mod: mod, alwaysPanic: seedPanic);
		local Map of Boolean is alwaysPanic: PanicAnalysis:computeScoped(
			mod: mod, scope: scope, threads: threads, seedPanic: seedPanic
		);
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && alwaysPanic:has(key: fn:name) } then {
				fn:isNoReturn: true;
			}
		}
		return alwaysPanic;
	}

	## Single-threaded variant of [markNoReturnScoped].
	held Function of Map of Boolean is markNoReturn(IrModule is mod){
		local Map of Boolean is seedPanic: Map();
		PanicAnalysis:scanPreOptNoReturn(mod: mod, alwaysPanic: seedPanic);
		local Map of Boolean is alwaysPanic: PanicAnalysis:compute(mod: mod, seedPanic: seedPanic);
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && alwaysPanic:has(key: fn:name) } then {
				fn:isNoReturn: true;
			}
		}
		return alwaysPanic;
	}
}
