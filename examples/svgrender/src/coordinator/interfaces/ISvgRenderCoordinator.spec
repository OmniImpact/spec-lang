#! Package svgrender:coordinator:interfaces
#! Capability contract for the `svgrender` CLI coordinator.

## Hoisted CIMV coordinator contract for `svgrender`.
Interface is ISvgRenderCoordinator{
	replace [String] is namespace: ['svgrender', 'coordinator', 'interfaces'];

	## Rasterizes [inputPath] to [outPath] at [size]x[size] over [bgHex]; returns `0` on success or `1` on error.
	Function of Int is runRender(String is inputPath, String is outPath, Int is size, String is bgHex);
}
