#! Package base:plugin:specnative
#! Orders basic blocks so entry block `0` stays first, hot blocks stay contiguous
#! for fallthrough and L1 I-cache density, and cold/panic blocks move to the tail.

Class of INativePass is NativeBlockLayoutPass{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrFunction],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan]],
		['base', 'struct', Array]
	];

	replace Function of String is name(){
		return 'native-block-layout';
	}

	replace Function of Int is order(){
		return 30;
	}

	replace Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is debugMode){
		plan:blockOrder: Array();
		local Int is nb: fn:blocks:length();
		if { nb == 0 } then { return; }
		if { debugMode || nb <= 2 } then {
			times nb { (Int is bi)
				plan:blockOrder:add(item: bi);
			}
			return;
		}
		plan:blockOrder:add(item: 0);
		local Array of Int is coldIndices: Array();
		local Int is bi: 1;
		while { bi < nb } {
			if { plan:blockIsCold:get(index: bi, default: false) } then {
				coldIndices:add(item: bi);
			} else {
				plan:blockOrder:add(item: bi);
			}
			bi++;
		}
		times coldIndices:length() { (Int is ci)
			plan:blockOrder:add(item: coldIndices:get(index: ci, default: 0));
		}
	}
}
