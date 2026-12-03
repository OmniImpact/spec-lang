#! Package base:suit:layout
#! Resolution-independent point (pt) <-> physical pixel (px) conversion helpers.

Class is Scale{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'math', as Math()]
	];

	Float is factor: 1.0;

	## Initializes a new [Scale] instance with [factor].
	replace Function is init(Float is factor: 1.0){
		:factor: if({ factor > 0.0 }, { factor }, { 1.0 });
	}

	## Converts logical points ([pt]) to rounded physical pixels.
	Function of Int is px(Float is pt){
		local Float is v: Math:round(value: pt * :factor);
		return Math:toInt(value: v);
	}

	## Converts physical pixels ([px]) to logical points.
	Function of Float is pt(Int is px){
		return Math:toFloat(value: px) / :factor;
	}
}
