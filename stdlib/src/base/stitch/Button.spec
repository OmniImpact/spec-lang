#! Package base:stitch
#! Reactive [Button] extending `base:scrap:Button` with [TextEmitter] auto-binding.

Class of Button is Button{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Button],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Button] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is label: '',
		Boolean | BoolEmitter is enabled: true,
		Boolean | BoolEmitter is selected: false,
		Boolean | BoolEmitter is compact: false,
		Boolean | BoolEmitter is expand: false,
		Boolean | BoolEmitter is closable: false,
		String | TextEmitter is dragPayload: '',
		Float | FloatEmitter is padXPt: -1.0,
		Float | FloatEmitter is padYPt: -1.0,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: '',
		Function is onClick: local Function(){},
		Function is onClose: local Function(){}
	){
		(
			StitchBind:text(prop: label, onUpdate: local Function(String is v){ :label: v; invalidate(); }),
			StitchBind:bool(prop: enabled, onUpdate: local Function(Boolean is v){
				:enabled: v;
				if { !v } then {
					hovered: false;
					pressed: false;
				}
				invalidate();
			}),
			StitchBind:bool(prop: selected, onUpdate: local Function(Boolean is v){ :selected: v; invalidate(); }),
			StitchBind:bool(prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			StitchBind:bool(prop: expand, onUpdate: local Function(Boolean is v){ :expand: v; invalidate(); }),
			StitchBind:bool(prop: closable, onUpdate: local Function(Boolean is v){ :closable: v; invalidate(); }),
			StitchBind:text(prop: dragPayload, onUpdate: local Function(String is v){ :dragPayload: v; invalidate(); }),
			StitchBind:float(prop: padXPt, onUpdate: local Function(Float is v){ :padXPt: v; invalidate(); }),
			StitchBind:float(prop: padYPt, onUpdate: local Function(Float is v){ :padYPt: v; invalidate(); }),
			onClick,
			onClose
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
