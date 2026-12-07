#! Package base:data
#! Representation of JSON numeric value (integer or float).

Class is JsonNumber{
	replace [String] is namespace: ['base', 'data'];

	local String is raw: '0';
	local Boolean is isFloat: false;

	## Initializes a new [JsonNumber] instance with [rawText], [isFloating].
	replace Function is init(String is rawText, Boolean is isFloating){
		raw: rawText;
		isFloat: isFloating;
	}

	## Returns a string representation of this [JsonNumber].
	replace Function of String is toString(){
		return raw;
	}

	## Computes/returns to int (`Int`) from [default].
	Function of Int is toInt(Int is default: 0){
		return raw:parseInt(base: 10, default: default);
	}

	## Computes/returns to float (`Float`) from [default].
	Function of Float is toFloat(Float is default: 0.0){
		local String is text: raw;
		local Int is len: text:length();
		if { len == 0 } then {
			return default;
		}
		local Boolean is neg: false;
		local Int is pos: 0;
		if { text:byteAt(index: 0, default: -1) == 45 } then {
			neg: true;
			pos: 1;
		}
		local Float is intVal: 0.0;
		while { pos < len && text:byteAt(index: pos, default: -1) >= 48 && text:byteAt(index: pos, default: -1) <= 57 } {
			intVal: (intVal * 10.0) + ((text:byteAt(index: pos, default: -1) - 48) as Float);
			pos: pos + 1;
		}
		if { pos < len && text:byteAt(index: pos, default: -1) == 46 } then {
			pos: pos + 1;
			local Float is div: 10.0;
			while { pos < len && text:byteAt(index: pos, default: -1) >= 48 && text:byteAt(index: pos, default: -1) <= 57 } {
				intVal: intVal + (((text:byteAt(index: pos, default: -1) - 48) as Float) / div);
				div: div * 10.0;
				pos: pos + 1;
			}
		}
		if { pos < len && (text:byteAt(index: pos, default: -1) == 101 || text:byteAt(index: pos, default: -1) == 69) } then {
			pos: pos + 1;
			local Boolean is expNeg: false;
			if { pos < len && text:byteAt(index: pos, default: -1) == 43 } then {
				pos: pos + 1;
			} else {
				if { pos < len && text:byteAt(index: pos, default: -1) == 45 } then {
					expNeg: true;
					pos: pos + 1;
				}
			}
			local Int is expVal: 0;
			while { pos < len && text:byteAt(index: pos, default: -1) >= 48 && text:byteAt(index: pos, default: -1) <= 57 } {
				expVal: (expVal * 10) + (text:byteAt(index: pos, default: -1) - 48);
				pos: pos + 1;
			}
			local Int is ei: 0;
			while { ei < expVal } {
				if { expNeg } then {
					intVal: intVal / 10.0;
				} else {
					intVal: intVal * 10.0;
				}
				ei: ei + 1;
			}
		}
		if { neg } then {
			return -intVal;
		}
		return intVal;
	}

	## Returns `true` when is floating.
	Function of Boolean is isFloating(){
		return isFloat;
	}
}
