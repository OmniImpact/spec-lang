#! Package base:suit
#! Cached rendered texture entry for a [Material] at a specific pixel size and key.

Class is MaterialTexEntry{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', SuitCanvas]
	];

	Int is width: 1;
	Int is height: 1;
	String is key: '';
	SuitCanvas is canvas: (width: 0, height: 0);
}
