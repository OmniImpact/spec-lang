#! Package base:stitch
#! Reactive [Draggable] extending `base:scrap:Draggable` with [BoolEmitter] visibility binding.

Class of Draggable is Draggable{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Draggable],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Draggable] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		String | TextEmitter is payload: '',
		String | TextEmitter is dragLabel: '',
		Boolean | BoolEmitter is showGrip: true,
		Function is onDragStart: local Function(String is _payload){},
		Function is onDragEnd: local Function(String is _payload){},
		String | TextEmitter is tooltip: '',
		Function is onClick: local Function(String is _payload){},
		Boolean | BoolEmitter is visible: true
	){
		(
			child,
			StitchBind:text(bag: signals(), prop: payload, onUpdate: local Function(String is v){ :payload: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: dragLabel, onUpdate: local Function(String is v){ :dragLabel: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showGrip, onUpdate: local Function(Boolean is v){ :showGrip: v; invalidate(); }),
			onDragStart,
			onDragEnd,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onClick
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
