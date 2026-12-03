#! Package base:suit:layout
#! 2D integer size returned by [Node:measure].

Class is Size{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	Int is width: 0;
	Int is height: 0;

	## Initializes a new [Size] instance with [width], [height].
	replace Function is init(Int is width: 0, Int is height: 0){
		:width: width;
		:height: height;
	}
}
