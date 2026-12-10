#! Polymorphic virtual dispatch benchmark — Spec implementation.
#!
#! Exercises class inheritance, vtable dispatch across 4 heterogeneous Shape
#! subclasses in an Array, and Float arithmetic.
#!
#! Usage: pd_spec [rounds]
#! Output: checksum=<v> calls=<N> ms=<ms> rate=<calls/sec>

Class is Shape{
	Function of Float is area(){ return 0.0; }
	Function of Float is perimeter(){ return 0.0; }
}

Class of Shape is Circle{
	Float is r: 0.0;
	replace Function is init(Float is r){ :r: r; }
	replace Function of Float is area(){ return 3.141592653589793 * r * r; }
	replace Function of Float is perimeter(){ return 6.283185307179586 * r; }
}

Class of Shape is Rect{
	Float is w: 0.0;
	Float is h: 0.0;
	replace Function is init(Float is w, Float is h){ :w: w; :h: h; }
	replace Function of Float is area(){ return w * h; }
	replace Function of Float is perimeter(){ return 2.0 * (w + h); }
}

Class of Shape is Triangle{
	Float is b: 0.0;
	Float is h: 0.0;
	replace Function is init(Float is b, Float is h){ :b: b; :h: h; }
	replace Function of Float is area(){ return 0.5 * b * h; }
	replace Function of Float is perimeter(){ return b + h + ((b * b) + (h * h)); }
}

Class of Shape is Ellipse{
	Float is a: 0.0;
	Float is b: 0.0;
	replace Function is init(Float is a, Float is b){ :a: a; :b: b; }
	replace Function of Float is area(){ return 3.141592653589793 * a * b; }
	replace Function of Float is perimeter(){ return 3.141592653589793 * (a + b); }
}

Class is PolyDispatch{

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()]
	];

	replace Function is init(Map of String is args){
		local Array of String is argv: rawArgs();
		local Int is rounds: 20000;
		if { argv:length() > 0 } then {
			rounds: argv:get(index: 0, default: '20000'):parseInt(base: 10, default: 20000);
		}
		if { rounds < 1 } then { rounds: 1; }

		local Int is count: 4096;
		local [Shape] is shapes: [];
		local Int is i: 0;
		while { i < count } {
			local Float is a: ((i % 97) + 1) as Float;
			local Float is b: ((i % 53) + 1) as Float;
			local Int is kind: i & 3;
			if { kind == 0 } then {
				shapes:push(item: Circle(r: a));
			} else {
				if { kind == 1 } then {
					shapes:push(item: Rect(w: a, h: b));
				} else {
					if { kind == 2 } then {
						shapes:push(item: Triangle(b: a, h: b));
					} else {
						shapes:push(item: Ellipse(a: a, b: b));
					}
				}
			}
			i++;
		}

		local Int is t0: clockMs();
		local Float is sum: 0.0;
		local Int is r: 0;
		while { r < rounds } {
			local Int is j: 0;
			while { j < count } {
				local Shape is s: shapes:get(index: j);
				sum: sum + s:area() + s:perimeter();
				j++;
			}
			r++;
		}
		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }
		local Int is calls: rounds * count * 2;
		local Float is rate: (calls as Float) / ((ms as Float) / 1000.0);
		line("checksum={{sum}} calls={{calls}} ms={{ms}} rate={{rate}}");
	}
}
