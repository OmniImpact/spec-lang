#! specunit: suite
#! Verifies reactive visibility, inline overlays, host-free Dropdown/Tooltip, reactive FocusTarget,
#! and unified ListEmitter binding in `base:theo`.

Class of SpecUnitTest is TestTheoReactive{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'signal', [BoolEmitter, StringListEmitter, TextEmitter]],
		['base', 'theo', '*']
	];

	replace [Str] is testGroup: ['stdlib', 'theo'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testGridAndContainerReactiveVisibility(){
		local BoolEmitter is showBanner: (initial: false);
		local TextLine is top: (value: 'TOP');
		local TextLine is banner: (value: 'BANNER', visible: showBanner);
		local TextLine is body: (value: 'BODY');
		local Grid is grid: (
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(size: 1, child: top),
				Grid:fixed(size: 2, child: banner),
				Grid:weight(weight: 1.0, child: body)
			])
		);
		local TheoBuffer is buf: (width: 12, height: 5);
		local TheoRenderer is r: ();
		grid:layout(x: 0, y: 0, w: 12, h: 5);
		grid:paint(buf: buf, renderer: r);
		Assert:areEqualInt(4, body:boxH);
		Assert:areEqualInt(1, body:boxY);

		showBanner:emit(value: true);
		buf:clear();
		grid:layout(x: 0, y: 0, w: 12, h: 5);
		grid:paint(buf: buf, renderer: r);
		Assert:areEqualInt(2, banner:boxH);
		Assert:areEqualInt(3, body:boxY);
		Assert:areEqualInt(2, body:boxH);
		grid:dispose();
	}

	Function is testInlineReactiveOverlay(){
		local BoolEmitter is modalOpen: (initial: false);
		local Boolean is closedCb: false;
		local Overlay is ov: (
			open: modalOpen,
			closeOnEsc: true,
			onClose: { closedCb: true; },
			content: Center(
				child: Surface(
					child: Panel(
						border: true,
						child: TextLine(value: 'MODAL')
					)
				)
			)
		);
		local Col is root: (
			children: Array([
				TextLine(value: 'BASE'),
				ov
			])
		);
		local TheoBuffer is buf: (width: 20, height: 6);
		local TheoRenderer is r: ();

		Assert:isFalse(root:hasBlockingOverlay());
		root:layout(x: 0, y: 0, w: 20, h: 6);
		root:paint(buf: buf, renderer: r);
		root:paintOverlay(buf: buf, renderer: r, screenW: 20, screenH: 6);
		Assert:areEqualString('BASE', buf:rowText(y: 0):substring(start: 0, end: 4));

		modalOpen:emit(value: true);
		Assert:isTrue(root:hasBlockingOverlay());
		buf:clear();
		root:paint(buf: buf, renderer: r);
		root:paintOverlay(buf: buf, renderer: r, screenW: 20, screenH: 6);
		Assert:isTrue(buf:rowText(y: 2):contains(needle: 'MODAL') || buf:rowText(y: 3):contains(needle: 'MODAL'));

		Assert:isTrue(root:handleOverlayKey(event: KeyEvent(kind: KeyKind:ESC)));
		Assert:isFalse(root:hasBlockingOverlay());
		Assert:isTrue(closedCb);
		root:dispose();
	}

	Function is testHostFreeDropdownTooltipAndReactiveList(){
		local StringListEmitter is opts: (initial: ['Alpha', 'Beta']);
		local String is chosen: '';
		local FocusTarget is ddFocus: (initial: true);
		local Dropdown is dd: (
			options: opts,
			selected: 'Alpha',
			focusTarget: ddFocus,
			onSelect: local Function(String is v){ chosen: v; }
		);
		local TextEmitter is tipText: (initial: 'Pick one');
		local Tooltip is tip: (
			text: tipText,
			side: TooltipSide:BOTTOM,
			child: dd
		);
		local TheoBuffer is buf: (width: 24, height: 8);
		local TheoRenderer is r: ();
		tip:layout(x: 0, y: 0, w: 12, h: 1);

		# Hover shows tooltip during overlay pass
		Assert:isTrue(tip:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 2, y: 0)));
		Assert:isTrue(tip:isShowing());
		tip:paint(buf: buf, renderer: r);
		tip:paintOverlay(buf: buf, renderer: r, screenW: 24, screenH: 8);
		Assert:isTrue(buf:rowText(y: 2):contains(needle: 'Pick one'));

		# Enter opens dropdown popup; Down + Enter selects 'Beta'
		Assert:isTrue(tip:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(tip:hasBlockingOverlay());
		Assert:isTrue(tip:handleOverlayKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(tip:handleOverlayKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isFalse(tip:hasBlockingOverlay());
		Assert:areEqualString('Beta', chosen);

		# Reactive ListEmitter updates options
		opts:emit(value: ['Gamma', 'Delta']);
		dd:selectByName(name: 'Delta');
		Assert:areEqualString('Delta', chosen);
		tip:dispose();
	}

	Function is testReactiveFocusTarget(){
		local BoolEmitter is activeA: (initial: true);
		local BoolEmitter is activeB: (initial: false);
		local FocusTarget is ftA: (active: activeA);
		local FocusTarget is ftB: (active: activeB);
		Assert:isTrue(ftA:focused);
		Assert:isFalse(ftB:focused);

		activeA:emit(value: false);
		activeB:emit(value: true);
		Assert:isFalse(ftA:focused);
		Assert:isTrue(ftB:focused);
		ftA:dispose();
		ftB:dispose();
	}
}
