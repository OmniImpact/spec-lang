#! Package base:stitch
#! Reactive [Clickable] extending `base:scrap:Clickable` with emitter bindings.

## Reactive wrapper around `base:scrap:Clickable` accepting static values or emitters.
Class of Clickable is Clickable{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Clickable],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Clickable] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		Boolean | BoolEmitter is enabled: true,
		Boolean | BoolEmitter is selected: false,
		Boolean | BoolEmitter is compact: false,
		Boolean | BoolEmitter is expand: false,
		Boolean | BoolEmitter is showChrome: true,
		Boolean | BoolEmitter is circular: false,
		Float | FloatEmitter is diameterPt: -1.0,
		Float | FloatEmitter is padXPt: -1.0,
		Float | FloatEmitter is padYPt: -1.0,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: '',
		Function() is onClick: local Function(){}
	){
		(
			child: child,
			enabled: StitchBind:bool(bag: signals(), prop: enabled, onUpdate: local Function(Boolean is v){
				:enabled: v;
				if { !v } then {
					hovered: false;
					pressed: false;
					focused: false;
				}
				invalidate();
			}),
			selected: StitchBind:bool(bag: signals(), prop: selected, onUpdate: local Function(Boolean is v){ :selected: v; invalidate(); }),
			compact: StitchBind:bool(bag: signals(), prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			expand: StitchBind:bool(bag: signals(), prop: expand, onUpdate: local Function(Boolean is v){ :expand: v; invalidate(); }),
			showChrome: StitchBind:bool(bag: signals(), prop: showChrome, onUpdate: local Function(Boolean is v){ :showChrome: v; invalidate(); }),
			circular: StitchBind:bool(bag: signals(), prop: circular, onUpdate: local Function(Boolean is v){ :circular: v; markLayoutDirty(); invalidate(); }),
			diameterPt: StitchBind:float(bag: signals(), prop: diameterPt, onUpdate: local Function(Float is v){ :diameterPt: v; markLayoutDirty(); invalidate(); }),
			padXPt: StitchBind:float(bag: signals(), prop: padXPt, onUpdate: local Function(Float is v){ :padXPt: v; markLayoutDirty(); invalidate(); }),
			padYPt: StitchBind:float(bag: signals(), prop: padYPt, onUpdate: local Function(Float is v){ :padYPt: v; markLayoutDirty(); invalidate(); }),
			onClick: onClick
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
