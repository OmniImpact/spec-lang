#! Package base:suit
#! Shared keyboard-focus traversal (`Tab`/`Shift+Tab`) with `focusPriority` ordering and click-focus synchronization.

Class is FocusNav{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node]
	];

	held FocusNav is shared: ();

	## Collects focusable nodes under [root] and stable-sorts descending by [Node:focusPriority].
	Function of Array of Node is collectSorted(Node is root){
		local Array of Node is list: Array();
		root:collectFocusables(out: list);
		local Int is n: list:length();
		local Int is i: 1;
		while { i < n } {
			local Node is keyNode: list:get(index: i);
			local Int is keyPrio: keyNode:focusPriority;
			local Int is j: i - 1;
			local Boolean is shifting: true;
			while { shifting && j >= 0 } {
				if { list:get(index: j):focusPriority < keyPrio } then {
					list:set(index: j + 1, item: list:get(index: j));
					j: j - 1;
				} else {
					shifting: false;
				}
			}
			list:set(index: j + 1, item: keyNode);
			i: i + 1;
		}
		return list;
	}

	## Advances keyboard focus across focusable descendants of [root] (forward or [reverse]).
	## Skips focus traversal while an overlay is open so focus cannot move underneath it.
	Function of Boolean is stepTab(Node is root, Boolean is reverse){
		if { root:hasOpenOverlay() } then { return false; }
		local Array of Node is focusables: collectSorted(root: root);
		local Int is n: focusables:length();
		if { n == 0 } then { return false; }
		local Int is curIdx: -1;
		local Int is i: 0;
		while { i < n } {
			local Node is cur: focusables:get(index: i);
			if { cur:isFocused() } then {
				if { curIdx < 0 } then { curIdx: i; }
				cur:setFocused(next: false);
			}
			i: i + 1;
		}
		local Int is nextIdx: 0;
		if { reverse } then {
			nextIdx: if({ curIdx <= 0 }, { n - 1 }, { curIdx - 1 });
		} else {
			nextIdx: if({ curIdx < 0 || curIdx + 1 >= n }, { 0 }, { curIdx + 1 });
		}
		local Node is target: focusables:get(index: nextIdx);
		target:setFocused(next: true);
		target:notifyParentEnsureVisible(targetBounds: target:bounds);
		return true;
	}

	## Synchronizes focus across focusable descendants of [root] after a pointer click at ([x], [y]).
	## Focuses only the topmost hit focusable node (in reverse z-order) and clears focus on all others.
	Function of Boolean is syncClick(Node is root, Int is x, Int is y){
		local Array of Node is focusables: collectSorted(root: root);
		local Int is n: focusables:length();
		local Int is hitIdx: -1;
		local Int is scan: n - 1;
		while { scan >= 0 && hitIdx < 0 } {
			local Node is cand: focusables:get(index: scan);
			if { cand:isEnabled() && !cand:isPointerTransparent() && cand:isPointClippedVisible(x: x, y: y) } then {
				hitIdx: scan;
			}
			scan: scan - 1;
		}
		local Boolean is changed: false;
		local Int is i: 0;
		while { i < n } {
			local Node is node: focusables:get(index: i);
			local Boolean is wantFocus: i == hitIdx;
			if { node:isFocused() != wantFocus } then {
				node:setFocused(next: wantFocus);
				changed: true;
			}
			i: i + 1;
		}
		return changed;
	}
}
