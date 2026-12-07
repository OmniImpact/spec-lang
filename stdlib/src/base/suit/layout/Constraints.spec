#! Package base:suit:layout
#! Min/max layout constraints passed down during the measure pass.

Class is Constraints{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	held Int is UNBOUNDED: 1000000000;

	Int is minW: 0;
	Int is maxW: 0;
	Int is minH: 0;
	Int is maxH: 0;

	## Performs equals ([other]), returning `true` on success.
	Function of Boolean is equals(Constraints is other){
		return minW == other:minW && maxW == other:maxW && minH == other:minH && maxH == other:maxH;
	}

	## Returns `true` when is bounded w.
	Function of Boolean is isBoundedW(){
		return maxW > 0 && maxW < 500000;
	}

	## Returns `true` when is bounded h.
	Function of Boolean is isBoundedH(){
		return maxH > 0 && maxH < 500000;
	}

	## Computes/returns clamp w (`Int`) from [w].
	Function of Int is clampW(Int is w){
		if { w < minW } then { return minW; }
		if { maxW > 0 && w > maxW } then { return maxW; }
		return w;
	}

	## Computes/returns clamp h (`Int`) from [h].
	Function of Int is clampH(Int is h){
		if { h < minH } then { return minH; }
		if { maxH > 0 && h > maxH } then { return maxH; }
		return h;
	}

	## Computes/returns deflate (`Constraints`) from [dw], [dh].
	Function of Constraints is deflate(Int is dw, Int is dh){
		local Int is nMinW: if({ minW > dw }, { minW - dw }, { 0 });
		local Int is nMaxW: if({ maxW > dw }, { maxW - dw }, { 0 });
		local Int is nMinH: if({ minH > dh }, { minH - dh }, { 0 });
		local Int is nMaxH: if({ maxH > dh }, { maxH - dh }, { 0 });
		return Constraints(minW: nMinW, maxW: nMaxW, minH: nMinH, maxH: nMaxH);
	}
}
