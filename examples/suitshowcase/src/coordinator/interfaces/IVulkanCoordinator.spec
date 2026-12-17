#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [VulkanView].

Interface is IVulkanCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', Color]
	];

	## Returns the reactive 3D rotation speed multiplier emitter.
	Function of FloatEmitter is speedMult();

	## Returns the reactive sphere specularity (`0.0..1.0`) emitter.
	Function of FloatEmitter is specularity();

	## Returns the reactive sphere specularity percentage label emitter.
	Function of TextEmitter is specularityText();

	## Returns the reactive sphere reflectivity (`0.0..1.0`) emitter.
	Function of FloatEmitter is reflectivity();

	## Returns the reactive sphere reflectivity percentage label emitter.
	Function of TextEmitter is reflectivityText();

	## Returns the initial sphere color.
	Function of Color is initialSphereColor();

	## Updates the 3D rotation speed multiplier to [v].
	Function is setSpeedMult(Float is v);

	## Updates the sphere specularity from percentage slider value [v] (`0..100`).
	Function is setSpecularity(Float is v);

	## Updates the sphere reflectivity from percentage slider value [v] (`0..100`).
	Function is setReflectivity(Float is v);
}
