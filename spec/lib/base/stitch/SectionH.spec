#! Package base:stitch
#! Reactive [SectionH] extending `base:scrap:SectionH` with [TextEmitter] and [IntEmitter] bindings.

Class of SectionH is SectionH{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Axis]],
		['base', 'scrap', SectionH],
		['base', 'signal', [IntEmitter, TextEmitter]]
	];

	## Initializes a static [SectionH].
	merge Function is init(
		String is title: '',
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float is gapPt: 0.0,
		Boolean is segmented: false,
		Boolean is draggable: false,
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){}
	){
		(title, children, flexFlags, gapPt, segmented, draggable, options, selectedIndex, onSelect, onReorder);
	}

	## Initializes a [SectionH] whose title stays bound to [title].
	replace Function is init(
		TextEmitter is title,
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float is gapPt: 0.0,
		Boolean is segmented: false,
		Boolean is draggable: false,
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){}
	){
		:initSection(
			axis: Axis:HORIZONTAL,
			title: title:current(),
			children: children,
			flexFlags: flexFlags,
			gapPt: gapPt,
			segmented: segmented,
			draggable: draggable,
			options: options,
			selectedIndex: selectedIndex,
			onSelect: onSelect,
			onReorder: onReorder
		);
		title:collect(onEmit: local Function(String is next){
			:title: next;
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

	## Binds [selectedIndex] to [emitter].
	Function is bindSelectedIndex(IntEmitter is emitter){
		:setSelectedIndex(index: emitter:current());
		emitter:collect(onEmit: local Function(Int is next){
			:setSelectedIndex(index: next);
			invalidate();
		});
	}
}
