#! Package base:stitch
#! Reactive [DropTarget] extending `base:scrap:DropTarget` with [BoolEmitter] visibility binding.

Class of DropTarget is DropTarget{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', DropTarget],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [DropTarget] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		Function is onDrop: local Function(String is _payload){},
		String | TextEmitter is tooltip: '',
		Function is onClick: local Function(){},
		Boolean | BoolEmitter is armed: false,
		Boolean | BoolEmitter is visible: true
	){
		(
			child,
			onDrop,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onClick,
			StitchBind:bool(bag: signals(), prop: armed, onUpdate: local Function(Boolean is v){ :armed: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
