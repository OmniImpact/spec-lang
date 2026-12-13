#! Package base:suit
#! Contract for custom, SVG, bitmap, or animated mouse cursors in Suit.

## Custom or animated cursor surface provider for [CursorRegistry] and [SuitApp].
Interface is ICursor{
	replace [String] is namespace: ['base', 'suit'];

	replace [[String]] is using: [
		['base', 'suit', SuitCanvas]
	];

	## Logical cursor width in device-independent pixels.
	Function of Int is width();

	## Logical cursor height in device-independent pixels.
	Function of Int is height();

	## Logical hotspot X offset from the top-left corner.
	Function of Int is hotX();

	## Logical hotspot Y offset from the top-left corner.
	Function of Int is hotY();

	## When `true`, hides the OS cursor and composites this cursor in Suit's overlay pass.
	Function of Boolean is isSoftwareCursor();

	## When `true`, [step] is polled each frame to drive animated cursor frames.
	Function of Boolean is isAnimated();

	## Advances animation state to [nowMs], returning `true` when [renderFrame] should be called.
	Function of Boolean is step(Int is nowMs);

	## Renders the current cursor frame into [target] at display [scale] for [nowMs].
	Function is renderFrame(SuitCanvas is target, Float is scale, Int is nowMs);
}
