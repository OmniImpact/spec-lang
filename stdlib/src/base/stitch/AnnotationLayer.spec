#! Package base:stitch
#! Reactive [AnnotationLayer] extending `base:chart:layer:AnnotationLayer` with tracked emitter bindings.

## Accepts static values or emitters for visibility and annotation list.
Class of AnnotationLayer is AnnotationLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', ChartAnnotation],
		['base', 'chart', 'layer', AnnotationLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
		['base', 'struct', Array]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [AnnotationLayer] with optional emitter-backed [visible] and [annotations].
	merge Function is init(
		String is name: 'annotations',
		Boolean | BoolEmitter is visible: true,
		Array of ChartAnnotation | ListEmitter of ChartAnnotation is annotations: Array() as Array of ChartAnnotation
	){
		local AnnotationLayer is selfRef: :;
		local Boolean is initVis: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		local Array of ChartAnnotation is initAnn: match(on: annotations, when: [
			Array: local Function of Array of ChartAnnotation(Array of ChartAnnotation is v){ return v; },
			ListEmitter: local Function of Array of ChartAnnotation(ListEmitter of ChartAnnotation is em){
				return Array(em:current());
			}
		]);
		(name: name, visible: initVis, annotations: initAnn);
		match visible when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				bag:track(slot: 'visible', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:setVisible(next: next);
				}));
			}
		];
		match annotations when [
			Array: local Function(Array of ChartAnnotation is _v){},
			ListEmitter: local Function(ListEmitter of ChartAnnotation is em){
				bag:track(slot: 'annotations', emitter: em, collector: em:collect(onEmit: local Function([ChartAnnotation] is next){
					selfRef:annotations: Array(next);
					selfRef:markDirty();
				}));
			}
		];
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
