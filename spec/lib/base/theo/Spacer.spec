#! Package base:theo
#! Flexible or fixed empty spacer inside [Row] or [Col].

Class of Widget is Spacer{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', Widget]
	];

	Float is weight: 1.0;
	Int is size: 0;

	## Initializes a new [Spacer] instance with [weight], [size].
	replace Function is init(Float is weight: 1.0, Int is size: 0){
		:weight: weight;
		:size: size;
	}

	## Computes/returns flex weight (`Float`).
	replace Function of Float is flexWeight(){ weight }

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){ size }

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ size }
}
