#! Package base:stitch
#! Reactive [Accordion] extending `base:scrap:Accordion` with [BoolEmitter] and [TextEmitter] bindings.

Class of Accordion is Accordion{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Accordion],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Initializes a static [Accordion].
	merge Function is init(
		String is title: 'Section',
		Boolean is expanded: false,
		Node is child: Node(),
		Float is padPt: -1.0,
		String is collapsedIconSvg: '',
		String is expandedIconSvg: '',
		Function is onToggle: local Function(Boolean is _expanded){},
		String is tooltip: ''
	){
		(title, expanded, child, padPt, collapsedIconSvg, expandedIconSvg, onToggle, tooltip);
	}

	## Initializes an [Accordion] whose expanded state stays bound to [expanded].
	replace Function is init(
		String is title: 'Section',
		BoolEmitter is expanded,
		Node is child: Node(),
		Float is padPt: -1.0,
		String is collapsedIconSvg: '',
		String is expandedIconSvg: '',
		Function is onToggle: local Function(Boolean is _expanded){},
		String is tooltip: ''
	){
		local Boolean is initial: expanded:current();
		:title: title;
		:expanded: initial;
		:padPt: padPt;
		:collapsedIconSvg: collapsedIconSvg;
		:expandedIconSvg: expandedIconSvg;
		:onToggle: onToggle;
		:tooltip: tooltip;
		:addChild(child: child);
		if({ !initial }, { child:visible: false; });
		expanded:collect(onEmit: local Function(Boolean is next){
			:setExpanded(next: next);
			invalidate();
		});
	}

	## Binds [title] to [emitter].
	Function is bindTitle(TextEmitter is emitter){
		:title: emitter:current();
		emitter:collect(onEmit: local Function(String is next){
			:title: next;
			invalidate();
		});
	}

	## Binds [expanded] state to [emitter].
	Function is bindExpanded(BoolEmitter is emitter){
		:setExpanded(next: emitter:current());
		emitter:collect(onEmit: local Function(Boolean is next){
			:setExpanded(next: next);
			invalidate();
		});
	}
}
