#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the 3D & Vulkan gallery page state and emitters.

Class of IVulkanCoordinator is VulkanCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', Color],
		['suitshowcase', 'util', ShowcaseNumerics],
		['suitshowcase', 'coordinator', 'interfaces', IVulkanCoordinator]
	];

	local FloatEmitter is speedMultEm: (initial: ShowcaseNumerics:SPEED_DEFAULT_MULT);
	local FloatEmitter is specularityEm: (initial: 0.55);
	local TextEmitter is specTextEm: (initial: '55%');
	local FloatEmitter is reflectivityEm: (initial: 0.25);
	local TextEmitter is reflTextEm: (initial: '25%');
	local Color is initSphereCol: (r: 175, g: 178, b: 184);

	replace Function of FloatEmitter is speedMult(){ return speedMultEm; }
	replace Function of FloatEmitter is specularity(){ return specularityEm; }
	replace Function of TextEmitter is specularityText(){ return specTextEm; }
	replace Function of FloatEmitter is reflectivity(){ return reflectivityEm; }
	replace Function of TextEmitter is reflectivityText(){ return reflTextEm; }
	replace Function of Color is initialSphereColor(){ return initSphereCol; }

	replace Function is setSpeedMult(Float is v){
		speedMultEm:emit(value: v);
	}

	replace Function is setSpecularity(Float is v){
		specularityEm:emit(value: v / 100.0);
		local Int is pct: (v + 0.5) as Int;
		specTextEm:emit(value: "{{pct}}%");
	}

	replace Function is setReflectivity(Float is v){
		reflectivityEm:emit(value: v / 100.0);
		local Int is pct: (v + 0.5) as Int;
		reflTextEm:emit(value: "{{pct}}%");
	}
}
