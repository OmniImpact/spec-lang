#! Package specifide:view:shared
#! Reactive wrapper binding a [BoolEmitter] to an [IconButton]'s SVG icon and tooltip text.

## Builds an [IconButton] that swaps between ON/OFF SVGs and tooltips reactively.
Class is ToggleIconButton{
	replace [String] is namespace: ['specifide', 'view', 'shared'];

	merge [[String]] is using: [
		['base', 'scrap', IconButton],
		['base', 'signal', [BoolEmitter, SignalBag]]
	];

	## Creates a toggle [IconButton] bound to [state] via [bag].
	held Function of IconButton is create(
		SignalBag is bag,
		String is slot,
		BoolEmitter is state,
		String is onSvg,
		String is offSvg,
		String is onTooltip,
		String is offTooltip,
		Function() is onClick
	){
		local Boolean is initOn: state:current();
		local IconButton is btn: (
			svg: if({ initOn }, { onSvg }, { offSvg }),
			selected: state,
			tooltip: if({ initOn }, { onTooltip }, { offTooltip }),
			onClick: onClick
		);
		bag:track(
			slot: slot,
			emitter: state,
			collector: state:collect(onEmit: local Function(Boolean is active){
				btn:svg: if({ active }, { onSvg }, { offSvg });
				btn:setTooltip(text: if({ active }, { onTooltip }, { offTooltip }));
				btn:invalidate();
			})
		);
		return btn;
	}
}
