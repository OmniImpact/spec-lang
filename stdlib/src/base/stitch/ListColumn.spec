#! Package base:stitch
#! Reactive [Column] rebuilding child widgets automatically from a [ListEmitter].

## Declaratively renders a vertical list of widgets from a reactive [ListEmitter].
Class of Column is ListColumn of T{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'signal', ListEmitter],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node]]
	];

	local Function of Node(T) is itemBuilder;

	## Initializes a reactive [ListColumn] bound to [items] and [itemBuilder].
	merge Function is init(
		ListEmitter of T is items,
		Function of Node(T) is itemBuilder,
		Float is gapPt: 0.0,
		Align is crossAlign: Align:STRETCH
	){
		:itemBuilder: itemBuilder;
		(gapPt: gapPt, crossAlign: crossAlign);
		rebuild(rows: items:current());
		local ListColumn of T is selfRef: :;
		selfRef:trackSignal(slot: 'listColumnItems', emitter: items, collector: items:collect(
			onEmit: local Function([T] is nextRows){
				selfRef:rebuild(rows: nextRows);
			}
		));
	}

	local Function is rebuild([T] is rows){
		local Int is prevN: children:length();
		times prevN { (Int is i)
			children:get(index: i):dispose();
		}
		local Array of Node is built: Array();
		local Function of Node(T) is fn: itemBuilder;
		times rows:length() { (Int is i)
			built:add(item: fn(rows:get(index: i)));
		}
		setChildren(children: built);
		markLayoutDirty();
		invalidate();
	}
}
