#! Package base:struct
#! Sorting utilities for integer, string, and custom-comparator arrays.

## In-place and copying sorting utilities for arrays of integers, strings, and custom-compared items.
Class is Sort{
	replace [String] is namespace: ['base', 'struct'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Sorts [values] in place in ascending integer order using quicksort.
	Function is sortInts(Array of Int is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortInts(values: values, lo: 0, hi: len - 1, desc: false);
		}
	}

	## Sorts [values] in place in descending integer order using quicksort.
	Function is sortIntsDesc(Array of Int is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortInts(values: values, lo: 0, hi: len - 1, desc: true);
		}
	}

	## Returns a new array containing [values] sorted in ascending integer order.
	Function of Array of Int is ints(Array of Int is values){
		local Array of Int is out: values:copy();
		sortInts(values: out);
		return out;
	}

	## Returns a new array containing [values] sorted in descending integer order.
	Function of Array of Int is intsDesc(Array of Int is values){
		local Array of Int is out: values:copy();
		sortIntsDesc(values: out);
		return out;
	}

	## Sorts [values] in place in ascending lexicographical order.
	Function is sortStrings(Array of String is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortStrings(values: values, lo: 0, hi: len - 1, desc: false);
		}
	}

	## Sorts [values] in place in descending lexicographical order.
	Function is sortStringsDesc(Array of String is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortStrings(values: values, lo: 0, hi: len - 1, desc: true);
		}
	}

	## Returns a new array containing [values] sorted in ascending lexicographical order.
	Function of Array of String is strings(Array of String is values){
		local Array of String is out: values:copy();
		sortStrings(values: out);
		return out;
	}

	## Returns a new array containing [values] sorted in descending lexicographical order.
	Function of Array of String is stringsDesc(Array of String is values){
		local Array of String is out: values:copy();
		sortStringsDesc(values: out);
		return out;
	}

	## Sorts [values] in place using [compare](a, b) returning `< 0` if `a < b`, `0` if equal, `> 0` if `a > b`.
	Function is sortBy(Array is values, Function of Int is compare){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortBy(values: values, lo: 0, hi: len - 1, compare: compare);
		}
	}

	## Returns a new array containing [values] sorted using [compare](a, b).
	Function of Array is by(Array is values, Function of Int is compare){
		local Array is out: values:copy();
		sortBy(values: out, compare: compare);
		return out;
	}

	local Function is qsortInts(Array of Int is values, Int is lo, Int is hi, Boolean is desc){
		if { lo >= hi } then {
			return;
		}
		local Int is pivot: values:get(index: (lo + hi) / 2, default: 0);
		local Int is i: lo;
		local Int is j: hi;
		while { i <= j } {
			if { desc } then {
				while { values:get(index: i, default: 0) > pivot } { i: i + 1; }
				while { values:get(index: j, default: 0) < pivot } { j: j - 1; }
			} else {
				while { values:get(index: i, default: 0) < pivot } { i: i + 1; }
				while { values:get(index: j, default: 0) > pivot } { j: j - 1; }
			}
			if { i <= j } then {
				local Int is tmp: values:get(index: i, default: 0);
				values:set(index: i, item: values:get(index: j, default: 0));
				values:set(index: j, item: tmp);
				i: i + 1;
				j: j - 1;
			}
		}
		if { lo < j } then { qsortInts(values: values, lo: lo, hi: j, desc: desc); }
		if { i < hi } then { qsortInts(values: values, lo: i, hi: hi, desc: desc); }
	}

	local Function is qsortStrings(Array of String is values, Int is lo, Int is hi, Boolean is desc){
		if { lo >= hi } then {
			return;
		}
		local String is pivot: values:get(index: (lo + hi) / 2, default: '');
		local Int is i: lo;
		local Int is j: hi;
		while { i <= j } {
			if { desc } then {
				while { values:get(index: i, default: '') > pivot } { i: i + 1; }
				while { values:get(index: j, default: '') < pivot } { j: j - 1; }
			} else {
				while { values:get(index: i, default: '') < pivot } { i: i + 1; }
				while { values:get(index: j, default: '') > pivot } { j: j - 1; }
			}
			if { i <= j } then {
				local String is tmp: values:get(index: i, default: '');
				values:set(index: i, item: values:get(index: j, default: ''));
				values:set(index: j, item: tmp);
				i: i + 1;
				j: j - 1;
			}
		}
		if { lo < j } then { qsortStrings(values: values, lo: lo, hi: j, desc: desc); }
		if { i < hi } then { qsortStrings(values: values, lo: i, hi: hi, desc: desc); }
	}

	local Function is qsortBy(Array is values, Int is lo, Int is hi, Function of Int is compare){
		if { lo >= hi } then {
			return;
		}
		local Any is pivot: values:get(index: (lo + hi) / 2, default: '');
		local Int is i: lo;
		local Int is j: hi;
		while { i <= j } {
			local Boolean is scanI: true;
			while { scanI } {
				local Any is curI: values:get(index: i, default: '');
				if { compare(curI, pivot) < 0 } then {
					i: i + 1;
				} else {
					scanI: false;
				}
			}
			local Boolean is scanJ: true;
			while { scanJ } {
				local Any is curJ: values:get(index: j, default: '');
				if { compare(curJ, pivot) > 0 } then {
					j: j - 1;
				} else {
					scanJ: false;
				}
			}
			if { i <= j } then {
				local Any is tmp: values:get(index: i, default: '');
				values:set(index: i, item: values:get(index: j, default: ''));
				values:set(index: j, item: tmp);
				i: i + 1;
				j: j - 1;
			}
		}
		if { lo < j } then { qsortBy(values: values, lo: lo, hi: j, compare: compare); }
		if { i < hi } then { qsortBy(values: values, lo: i, hi: hi, compare: compare); }
	}

	## Sorts [values] in place in ascending floating-point order.
	Function is sortFloats(Array of Float is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortFloats(values: values, lo: 0, hi: len - 1, desc: false);
		}
	}

	## Sorts [values] in place in descending floating-point order.
	Function is sortFloatsDesc(Array of Float is values){
		local Int is len: values:length();
		if { len > 1 } then {
			qsortFloats(values: values, lo: 0, hi: len - 1, desc: true);
		}
	}

	## Returns a new array containing [values] sorted in ascending floating-point order.
	Function of Array of Float is floats(Array of Float is values){
		local Array of Float is out: values:copy();
		sortFloats(values: out);
		return out;
	}

	## Returns a new array containing [values] sorted in descending floating-point order.
	Function of Array of Float is floatsDesc(Array of Float is values){
		local Array of Float is out: values:copy();
		sortFloatsDesc(values: out);
		return out;
	}

	local Function is qsortFloats(Array of Float is values, Int is lo, Int is hi, Boolean is desc){
		if { lo >= hi } then { return; }
		local Float is pivot: values:get(index: (lo + hi) / 2, default: 0.0);
		local Int is i: lo;
		local Int is j: hi;
		while { i <= j } {
			local Boolean is scanI: true;
			while { scanI } {
				local Float is curI: values:get(index: i, default: 0.0);
				local Boolean is advI: if({ desc }, { curI > pivot }, { curI < pivot });
				if { advI } then { i: i + 1; } else { scanI: false; }
			}
			local Boolean is scanJ: true;
			while { scanJ } {
				local Float is curJ: values:get(index: j, default: 0.0);
				local Boolean is advJ: if({ desc }, { curJ < pivot }, { curJ > pivot });
				if { advJ } then { j: j - 1; } else { scanJ: false; }
			}
			if { i <= j } then {
				local Float is tmp: values:get(index: i, default: 0.0);
				values:set(index: i, item: values:get(index: j, default: 0.0));
				values:set(index: j, item: tmp);
				i: i + 1;
				j: j - 1;
			}
		}
		if { lo < j } then { qsortFloats(values: values, lo: lo, hi: j, desc: desc); }
		if { i < hi } then { qsortFloats(values: values, lo: i, hi: hi, desc: desc); }
	}

}
