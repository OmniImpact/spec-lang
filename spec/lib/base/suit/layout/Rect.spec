#! Package base:suit:layout
#! 2D integer rectangle assigned during [Node:arrange].

Class is Rect{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	Int is x: 0;
	Int is y: 0;
	Int is width: 0;
	Int is height: 0;

	## Initializes a new [Rect] instance with [x], [y], [width], [height].
	replace Function is init(Int is x: 0, Int is y: 0, Int is width: 0, Int is height: 0){
		:x: x;
		:y: y;
		:width: width;
		:height: height;
	}

	## True when ([px], [py]) lies inside this rectangle.
	Function of Boolean is contains(Int is px, Int is py){
		return px >= :x && px < :x + :width && py >= :y && py < :y + :height;
	}
}
