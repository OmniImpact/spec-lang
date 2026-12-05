#! Package base:stitch
#! Reactive [VulkanViewport] extending `base:scrap:VulkanViewport` with [FloatEmitter] speed binding.

Class of VulkanViewport is VulkanViewport{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', VulkanViewport],
		['base', 'signal', FloatEmitter]
	];

	## Initializes a static [VulkanViewport].
	merge Function is init(
		Float is widthPt: 180.0,
		Float is heightPt: 180.0,
		Boolean is sphereInCube: false,
		Color is sphereColor: Color(r: 175, g: 178, b: 184),
		Float is specularity: 0.55,
		Float is reflectivity: 0.25,
		Float is speedMult: 1.0,
		String is tooltip: ''
	){
		(widthPt, heightPt, sphereInCube, sphereColor, specularity, reflectivity, speedMult, tooltip);
	}

	## Initializes a [VulkanViewport] whose [speedMult] stays bound to [speedMult].
	replace Function is init(
		Float is widthPt: 180.0,
		Float is heightPt: 180.0,
		Boolean is sphereInCube: false,
		Color is sphereColor: Color(r: 175, g: 178, b: 184),
		Float is specularity: 0.55,
		Float is reflectivity: 0.25,
		FloatEmitter is speedMult,
		String is tooltip: ''
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		:sphereInCube: sphereInCube;
		:sphereColor: sphereColor;
		:specularity: specularity;
		:reflectivity: reflectivity;
		:speedMult: speedMult:current();
		:tooltip: tooltip;
		speedMult:collect(onEmit: local Function(Float is next){
			:speedMult: next;
			invalidate();
		});
	}

	## Binds [speedMult] to [emitter].
	Function is bindSpeedMult(FloatEmitter is emitter){
		:speedMult: emitter:current();
		emitter:collect(onEmit: local Function(Float is next){
			:speedMult: next;
			invalidate();
		});
	}
}
