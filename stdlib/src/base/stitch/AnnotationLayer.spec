#! Package base:stitch
#! Reactive [AnnotationLayer] extending `base:chart:layer:AnnotationLayer` with `StitchBind` bindings.

## Accepts static values or emitters for visibility and annotation list.
Class of AnnotationLayer is AnnotationLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', ChartAnnotation],
		['base', 'chart', 'layer', AnnotationLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
		['base', 'stitch', StitchBind],
		['base', 'struct', Array]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [AnnotationLayer] with optional emitter-backed [visible] and [annotations].
	merge Function is init(
		String is name: 'annotations',
		Boolean | BoolEmitter is visible: true,
		Array of ChartAnnotation | ListEmitter of ChartAnnotation is annotations: Array() as Array of ChartAnnotation
	){
		(
			name: name,
			visible: StitchBind:bool(bag: bag, prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); }),
			annotations: StitchBind:chartAnnotationList(bag: bag, prop: annotations, onUpdate: local Function(Array of ChartAnnotation is v){
				:annotations: v;
				markDirty();
			})
		);
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
