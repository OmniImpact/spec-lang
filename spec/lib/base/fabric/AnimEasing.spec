#! Package base:fabric
#! Standard easing curves for UI widget animations.

Enum of Int is AnimEasing{
	replace [String] is namespace: ['base', 'fabric'];

	LINEAR: 0,
	EASE_OUT: 1,
	EASE_IN_OUT: 2
}
