#! specunit: suite
#! High-value compiler stability tests: intrinsic shadowing, nested generics,
#! ThreadScope escape, ARC unwind/lazy/early-return cleanup, optimizer equivalence,
#! and multi-threaded IR emission determinism.

Class of SpecUnitTest is TestCompilerStability {
	replace [String] is namespace: ['tests', 'lang'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ir', RuntimeSymbols],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['compiler', 'stability'];
	replace TestScope is testScope: TestScope:DEEP;

	## Verifies a user method named 'lazy' called bare in a field init is not hijacked as Lazy intrinsic.
	Function is testUserLazyMethodNotHijacked(){
		local UserLazyOwner is u: ();
		Assert:areEqualInt(42, u:computed);
	}

	## Verifies a user class named 'Parallel' in a non-sys namespace is not hijacked by base:sys:Parallel.
	Function is testUserParallelClassNotHijacked(){
		local Parallel is p: ();
		Assert:areEqualInt(107, p:run(x: 7));
	}

	## Verifies generic methods on qualified nested classes ground cleanly.
	Function is testNestedGenericMethodGrounding(){
		local NestedGenericOuter:Inner is inner: ();
		Assert:areEqualInt(99, inner:identity(val: 99));
		Assert:areEqualString('nested-ok', inner:identity(val: 'nested-ok'));
	}

	## Verifies ThreadScope cannot escape inside generic containers or read-only wrappers.
	Function is testThreadScopeEscapeInContainersRejected(){
		Assert:compilerRejects(
			source: '''
Class is BadScopeArray {
	merge [[String]] is using: [['base', 'struct', Array], ['base', 'sys', 'thread', ThreadScope]];
	local Array of ThreadScope is scopes: Array();
}
''',
			expect: 'ThreadScope'
		);
		Assert:compilerRejects(
			source: '''
Class is BadScopeMap {
	merge [[String]] is using: [['base', 'struct', Map], ['base', 'sys', 'thread', ThreadScope]];
	local Map of ThreadScope is scopes: Map();
}
''',
			expect: 'ThreadScope'
		);
		Assert:compilerRejects(
			source: '''
Class is BadScopeReadOnly {
	merge [[String]] is using: [['base', 'sys', 'thread', ThreadScope]];
	Function is take(<<ThreadScope>> is s){ return; }
	local <<ThreadScope>> is held;
}
''',
			expect: 'ThreadScope'
		);
	}

	local Function of Int is runUnwindStep(ArcTracker is tracker){
		local UnwindArcWorker is w: (tracker: tracker);
		local Int is res: w:runCatching();
		Assert:areEqualInt(-99, res);
		Assert:areEqualInt(111, w:deferRan);
		return res;
	}

	## Verifies error unwinding across nested frames with ARC locals, Arrays, and defer blocks leaks 0 objects.
	Function is testErrorUnwindArcCleanup(){
		local ArcTracker is tracker: ();
		runUnwindStep(tracker: tracker);
		Assert:areEqualInt(0, tracker:liveCount);
		Assert:areEqualInt(5, tracker:destroyedCount);
	}

	local Function of Int is runLazyCaptureStep(ArcTracker is tracker){
		local LazyCaptureHolder is h: (source: ArcTracked(tracker: tracker, tag: 32));
		return h:cachedTag;
	}

	## Verifies lazy field capturing an ARC object cleans up cleanly on owner destruction.
	Function is testLazyFieldCaptureArcCleanup(){
		local ArcTracker is tracker: ();
		local Int is v: runLazyCaptureStep(tracker: tracker);
		Assert:areEqualInt(42, v);
		Assert:areEqualInt(0, tracker:liveCount);
		Assert:areEqualInt(1, tracker:destroyedCount);
	}

	local Function of Int is earlyReturnBranch(ArcTracker is tracker, Boolean is flag){
		local ArcTracked is a: (tracker: tracker, tag: 10);
		if { flag } then {
			local ArcTracked is b: (tracker: tracker, tag: 20);
			return a:tag + b:tag;
		}
		local Int is picked: if({ !flag }, {
			local ArcTracked is c: (tracker: tracker, tag: 30);
			c:tag
		}, { 0 });
		return a:tag + picked;
	}

	## Verifies early returns and value-yielding branches clean up all live ARC locals with 0 leaks.
	Function is testBranchEarlyReturnArcCleanup(){
		local ArcTracker is tracker: ();
		Assert:areEqualInt(30, earlyReturnBranch(tracker: tracker, flag: true));
		Assert:areEqualInt(0, tracker:liveCount);
		Assert:areEqualInt(2, tracker:destroyedCount);

		tracker:reset();
		Assert:areEqualInt(40, earlyReturnBranch(tracker: tracker, flag: false));
		Assert:areEqualInt(0, tracker:liveCount);
		Assert:areEqualInt(2, tracker:destroyedCount);
	}

	## Verifies RuntimeSymbols pool-release predicates cover both standard and transfer releases.
	Function is testRuntimeSymbolsPoolPredicates(){
		Assert:isTrue(RuntimeSymbols:isPoolRelease(callee: RuntimeSymbols:POOL_RELEASE));
		Assert:isTrue(RuntimeSymbols:isPoolRelease(callee: RuntimeSymbols:POOL_RELEASE_TRANSFER));
		Assert:isFalse(RuntimeSymbols:isPoolRelease(callee: RuntimeSymbols:POOL_FRAME));
		Assert:isTrue(RuntimeSymbols:isPoolFrameOrRelease(callee: RuntimeSymbols:POOL_FRAME));
		Assert:isTrue(RuntimeSymbols:isPoolFrameOrRelease(callee: RuntimeSymbols:POOL_RELEASE_TRANSFER));
		Assert:isTrue(RuntimeSymbols:isPoolClaim(callee: RuntimeSymbols:CLAIM_POOL));
		Assert:isTrue(RuntimeSymbols:isPoolClaim(callee: RuntimeSymbols:MEM_CLAIM_POOL_ADDR));
	}

	String is optimizerTestSource: '''
Class is ScalarMath {
	Function of Int is sumTo(Int is n){
		local Int is acc: 0;
		local Int is i: 1;
		while { i <= n } {
			acc: acc + i;
			i++;
		}
		return acc;
	}
}
Class is Box[T] {
	T is val;
	replace Function is init(T is val){ :val: val; }
	Function of T is get(){ return :val; }
}
Class is StabProg {
	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', as Mem()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()]
	];
	replace Function is init(Map of String is args){
		local ScalarMath is sm: ();
		local Int is s: sm:sumTo(n: 10);
		local Box[String] is b: (val: 'a' . '-' . 'b' . '-' . 'c');
		local Int is caught: try(
			body: local Function of Int(){
				Mem:raisePendingError(err: SpecError(description: 'err', kind: 'BOOM'));
				return 1;
			},
			guard: local Function of Int(SpecError is _e){ return 7; }
		);
		if { s != 55 || b:get() != 'a-b-c' || caught != 7 } then {
			Process:exit(status: 2);
		}
		Output:line(text: "{{s}}:{{b:get()}}:{{caught}}");
	}
}
''';

	## Verifies -j 1 and -j 4 produce byte-for-byte identical LLVM IR and PoolElisionPass
	## elides pool frames in scalar-only helpers (skips native link via --emit-llvm without -o).
	Function is testOptimizerDeterminismAndPoolElision(){
		local String is tmp: Uri:systemTempDir();
		local String is pid: Process:getPid() as String;
		local String is specPath: "{{tmp}}/spec_stab_det_{{pid}}.spec";
		local String is llJ1: "{{tmp}}/spec_stab_j1_{{pid}}.ll";
		local String is llJ4: "{{tmp}}/spec_stab_j4_{{pid}}.ll";

		Assert:isTrue(File:fileWriteResult(path: specPath, content: optimizerTestSource):isOk());
		local String is specBin: Process:getEnv(key: 'SPEC_BIN', default: 'bin/spec');

		Assert:areEqualInt(0, Process:execute(command: specBin, args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--quiet', '-j', '1', '--emit-llvm', llJ1, '-i', specPath])));
		Assert:areEqualInt(0, Process:execute(command: specBin, args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--quiet', '-j', '4', '--emit-llvm', llJ4, '-i', specPath])));

		local String is ir1: File:fileReadResult(path: llJ1):unwrapOr(default: '');
		local String is ir4: File:fileReadResult(path: llJ4):unwrapOr(default: '');
		Assert:isTrue(ir1:length() > 0);
		Assert:areEqualString(ir1, ir4);

		# Verify PoolElisionPass elided spec_pool_frame in scalar-only ScalarMath_sumTo.
		local Int is fnIdx: ir1:indexOf(search: 'define i64 @ScalarMath_sumTo(', default: -1);
		Assert:isTrue(fnIdx >= 0);
		local String is tailIr: ir1:substring(start: fnIdx, end: ir1:length());
		local Int is endOff: tailIr:indexOf(search: "\n}\n", default: -1);
		Assert:isTrue(endOff > 0);
		local String is sumFnIr: tailIr:substring(start: 0, end: endOff);
		Assert:isFalse(sumFnIr:contains(needle: 'spec_pool_frame'));

		File:fileRemove(path: specPath);
		File:fileRemove(path: llJ1);
		File:fileRemove(path: llJ4);
	}

	## Verifies --no-opt, default, and --release produce identical runtime behavior.
	Function is testOptimizerModesEquivalence(){
		local String is tmp: Uri:systemTempDir();
		local String is pid: Process:getPid() as String;
		local String is specPath: "{{tmp}}/spec_stab_eq_{{pid}}.spec";
		local String is binNoOpt: "{{tmp}}/spec_stab_noopt_{{pid}}";
		local String is binDef: "{{tmp}}/spec_stab_def_{{pid}}";
		local String is binRel: "{{tmp}}/spec_stab_rel_{{pid}}";

		Assert:isTrue(File:fileWriteResult(path: specPath, content: optimizerTestSource):isOk());
		local String is specBin: Process:getEnv(key: 'SPEC_BIN', default: 'bin/spec');

		Assert:areEqualInt(0, Process:execute(command: specBin, args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--no-opt', '-O', '0', '--quiet', '-i', specPath, '-o', binNoOpt])));
		Assert:areEqualInt(0, Process:execute(command: specBin, args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--quiet', '-i', specPath, '-o', binDef])));
		Assert:areEqualInt(0, Process:execute(command: specBin, args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '-O', 's', '--lto', '--quiet', '-i', specPath, '-o', binRel])));

		Assert:areEqualInt(0, Process:execute(command: binNoOpt, args: Array()));
		Assert:areEqualInt(0, Process:execute(command: binDef, args: Array()));
		Assert:areEqualInt(0, Process:execute(command: binRel, args: Array()));

		File:fileRemove(path: specPath);
		File:fileRemove(path: binNoOpt);
		File:fileRemove(path: binDef);
		File:fileRemove(path: binRel);
	}
}

Enum is StabErr {
	replace [String] is namespace: ['tests', 'lang'];
	BOOM
}

Class is ArcTracker {
	replace [String] is namespace: ['tests', 'lang'];
	Int is liveCount: 0;
	Int is destroyedCount: 0;

	Function is reset(){
		liveCount: 0;
		destroyedCount: 0;
	}
}

Class is ArcTracked {
	replace [String] is namespace: ['tests', 'lang'];

	ArcTracker is tracker;
	Int is tag: 0;

	replace Function is init(ArcTracker is tracker, Int is tag: 0){
		:tracker: tracker;
		:tag: tag;
		tracker:liveCount: tracker:liveCount + 1;
	}

	replace Function is destroy(){
		tracker:liveCount: tracker:liveCount - 1;
		tracker:destroyedCount: tracker:destroyedCount + 1;
	}
}

Class is UserLazyOwner {
	replace [String] is namespace: ['tests', 'lang'];
	Int is computed: lazy(x: 21);

	Function of Int is lazy(Int is x){
		return x * 2;
	}
}

Class is Parallel {
	replace [String] is namespace: ['tests', 'lang'];

	Function of Int is run(Int is x){
		return x + 100;
	}
}

Class is NestedGenericOuter {
	replace [String] is namespace: ['tests', 'lang'];

	Class is Inner {
		Function of T is identity(T is val){
			return val;
		}
	}
}

Class is LazyCaptureHolder {
	replace [String] is namespace: ['tests', 'lang'];
	merge [[String]] is using: [
		['base', 'sys', as Lazy()]
	];

	ArcTracked is source;
	Int is cachedTag: lazy({ :source:tag + 10 });

	replace Function is init(ArcTracked is source){
		:source: source;
	}
}

Class is UnwindArcWorker {
	replace [String] is namespace: ['tests', 'lang'];
	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Defer()],
		['base', 'sys', as Mem()]
	];

	ArcTracker is tracker;
	Int is deferRan: 0;

	replace Function is init(ArcTracker is tracker){
		:tracker: tracker;
	}

	Function of Int is level3(){
		local ArcTracked is t3: (tracker: tracker, tag: 3);
		local Function is d3: local Function(){ deferRan: deferRan + 1; };
		Defer:push(action: d3);
		Mem:raisePendingError(err: SpecError(description: 'boom-unwind', kind: StabErr:BOOM));
		return t3:tag;
	}

	Function of Int is level2(){
		local ArcTracked is t2: (tracker: tracker, tag: 2);
		local Array of ArcTracked is arr: Array([
			ArcTracked(tracker: tracker, tag: 20),
			ArcTracked(tracker: tracker, tag: 21)
		]);
		local Function is d2: local Function(){ deferRan: deferRan + 10; };
		Defer:push(action: d2);
		return level3() + t2:tag + arr:length();
	}

	Function of Int is level1(){
		local ArcTracked is t1: (tracker: tracker, tag: 1);
		local Function is d1: local Function(){ deferRan: deferRan + 100; };
		Defer:push(action: d1);
		return level2() + t1:tag;
	}

	Function of Int is runCatching(){
		return try(
			body: local Function of Int(){ return level1(); },
			guard: local Function of Int(SpecError is _e){ return -99; }
		);
	}
}
