#! Package base:suit
#! Standard animation stepping and channel control contract implemented by [Node] and all Suit widgets.

Interface is IAnimatable{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [AnimEasing, AnimKind]]
	];

	## Advances active animations at [nowMs]; returns `true` while any channel remains active.
	Function of Boolean is stepAnimations(Int is nowMs);

	## Starts or retargets an animation channel of [kind] toward [target].
	Function is animateChannel(
		AnimKind is kind,
		Float is target,
		Int is durationMs: 150,
		AnimEasing is easing: AnimEasing:EASE_OUT
	);
}
