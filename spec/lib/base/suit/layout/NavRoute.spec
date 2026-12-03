#! Package base:suit:layout
#! Named route entry pairing a route identifier with a child [Node] inside a [NavStack].

Class is NavRoute{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node]
	];

	String is name: '';
	Node is child: Node();
	Function of Node is builder: local Function of Node(){ return Node(); };
	Boolean is isLazy: false;
	Boolean is keepAlive: false;
	Boolean is mounted: false;

	## Initializes a new [NavRoute] instance with [name], [child].
	replace Function is init(String is name: '', Node is child: Node()){
		:name: name;
		:child: child;
		:isLazy: false;
		:keepAlive: true;
		:mounted: true;
	}

	## Initializes a new [NavRoute] instance with [name], [builder], [keepAlive].
	replace Function is init(String is name, Function of Node is builder, Boolean is keepAlive: false){
		:name: name;
		:builder: builder;
		:isLazy: true;
		:keepAlive: keepAlive;
		:mounted: false;
	}
}
