#! Package base:stitch
#! Reactive [Accordion] extending `base:scrap:Accordion` with [BoolEmitter] and [TextEmitter] bindings.

Class of Accordion is Accordion{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Accordion],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Accordion] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is title: 'Section',
		Boolean | BoolEmitter is expanded: false,
		Node is child: (),
		Float | FloatEmitter is padPt: -1.0,
		String | TextEmitter is collapsedIconSvg: '',
		String | TextEmitter is expandedIconSvg: '',
		Function is onToggle: local Function(Boolean is _expanded){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: title, onUpdate: local Function(String is v){ :title: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: expanded, onUpdate: local Function(Boolean is v){ setExpanded(next: v); invalidate(); }),
			child,
			StitchBind:float(bag: signals(), prop: padPt, onUpdate: local Function(Float is v){ :padPt: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: collapsedIconSvg, onUpdate: local Function(String is v){ :collapsedIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: expandedIconSvg, onUpdate: local Function(String is v){ :expandedIconSvg: v; invalidate(); }),
			onToggle,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
