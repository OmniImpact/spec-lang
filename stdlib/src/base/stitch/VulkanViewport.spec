#! Package base:stitch
#! Reactive [VulkanViewport] extending `base:scrap:VulkanViewport` with [FloatEmitter] speed binding.

Class of VulkanViewport is VulkanViewport{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', VulkanViewport],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [VulkanViewport] accepting static values or emitters for every property.
	merge Function is init(
		Float | FloatEmitter is widthPt: 180.0,
		Float | FloatEmitter is heightPt: 180.0,
		Boolean | BoolEmitter is sphereInCube: false,
		Color is sphereColor: (r: 175, g: 178, b: 184),
		Float | FloatEmitter is specularity: 0.55,
		Float | FloatEmitter is reflectivity: 0.25,
		Float | FloatEmitter is speedMult: 1.0,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: sphereInCube, onUpdate: local Function(Boolean is v){ :sphereInCube: v; invalidate(); }),
			sphereColor,
			StitchBind:float(bag: signals(), prop: specularity, onUpdate: local Function(Float is v){ :specularity: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: reflectivity, onUpdate: local Function(Float is v){ :reflectivity: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: speedMult, onUpdate: local Function(Float is v){ :speedMult: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
