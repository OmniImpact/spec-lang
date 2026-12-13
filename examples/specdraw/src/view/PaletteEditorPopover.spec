#! Package specdraw:view
#! Floating [Popover] for managing custom color palettes with a standard [TableView] grid of HSL dropdowns.

## [Popover] anchored to [anchor] for editing custom palettes via [IPaletteCoordinator].
Class of Popover is PaletteEditorPopover{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'signal', [BoolEmitter, SignalBag, TextEmitter]],
		['base', 'suit', 'layout', [Column, Node, Row]],
		['base', 'stitch', [Button, ColorSwatchDropdown, Label, SelectDropdown, TextInput]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['specdraw', 'model', DrawShape],
		['specdraw', 'view', ColorSwatchNode],
		['specdraw', 'coordinator', 'interfaces', IPaletteCoordinator]
	];

	IPaletteCoordinator is coord;
	Function is onRefresh: local Function(){};
	local SignalBag is bag: ();
	local Boolean is suppressTableRebuild: false;

	local BoolEmitter is isCustomEm: (initial: false);
	local BoolEmitter is isReadOnlyEm: (initial: true);
	local TextEmitter is nameTextEm: (initial: '');

	local TableView is swatchTable: ();

	## Initializes a [PaletteEditorPopover] wrapping [anchor] and bound to [coord].
	merge Function is init(
		IPaletteCoordinator is coord,
		Node is anchor,
		Function is onRefresh: local Function(){}
	){
		:coord: coord;
		:onRefresh: onRefresh;
		local IPaletteCoordinator is c: coord;
		local Node is editorRoot: buildEditorContent();
		(
			anchor: anchor,
			content: editorRoot,
			open: c:isPaletteEditorOpen(),
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			scrollable: false,
			padPt: 8.0,
			minWidthPt: 280.0,
			minHeightPt: 300.0,
			maxWidthPt: 360.0,
			maxHeightPt: 440.0,
			draggable: true,
			resizable: true,
			showCloseButton: true
		);
		onOpenChange: local Function(Boolean is open){
			if { !open } then { c:closePaletteEditor(); }
		};
		bag:track(slot: 'rev', emitter: coord:paletteRevision(), collector: coord:paletteRevision():collect(
			onEmit: local Function(Int is _rev){
				local Function is rf: onRefresh;
				rf();
				syncEditorState();
				invalidate();
			}
		));
		syncEditorState();
	}

	replace Function is onDispose(){
		bag:clear();
	}

	local Function of Node is buildEditorContent(){
		swatchTable: TableView(
			columns: Array(['', 'Color', '']),
			colWidthsPt: Array([24.0, 180.0, 30.0]),
			rows: Array(),
			sortable: false,
			autoSort: false,
			reorderable: true,
			headerAlign: TextAlign:CENTER,
			flexCol: 1,
			emptyText: 'No swatches',
			rowHeightPt: 26.0,
			minWidthPt: 260.0,
			heightPt: 200.0,
			onSelect: local Function(Int is row){
				coord:selectEditorSwatch(index: row);
			},
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				coord:reorderPaletteSwatch(fromIdx: fromIdx, toIdx: toIdx);
			}
		);
		return Column(
			gapPt: 6.0,
			flexFlags: Array([false, false, false, true, false]),
			children: Array([
				Row(
					gapPt: 4.0,
					flexFlags: Array([true, false, false, false]),
					children: Array([
						SelectDropdown(
							optionsEmitter: coord:paletteNamesEmitter(),
							selectedIndex: coord:selectedPaletteIndex(),
							compact: true,
							onSelect: coord:selectPalette
						),
						Button(
							label: 'New',
							compact: true,
							tooltip: 'Create new 16-color palette',
							onClick: coord:createPalette
						),
						Button(
							label: 'Dup',
							compact: true,
							tooltip: 'Duplicate active palette',
							onClick: coord:duplicateActivePalette
						),
						Button(
							label: 'Del',
							compact: true,
							enabled: isCustomEm,
							tooltip: 'Delete custom palette',
							onClick: coord:deleteActivePalette
						)
					])
				),
				Label(
					text: 'Default palette is read-only. Click New or Dup to customize.',
					muted: true,
					wrap: true,
					visible: isReadOnlyEm
				),
				Row(
					gapPt: 6.0,
					visible: isCustomEm,
					flexFlags: Array([false, true]),
					children: Array([
						Label(text: 'Name'),
						TextInput(
							text: nameTextEm,
							submitOnBlur: true,
							onSubmit: coord:renameActivePalette
						)
					])
				),
				swatchTable,
				Row(
					gapPt: 4.0,
					visible: isCustomEm,
					children: Array([
						Button(
							label: '+ Add Swatch',
							compact: true,
							expand: true,
							tooltip: 'Add swatch to palette',
							onClick: coord:addPaletteSwatch
						)
					])
				)
			])
		);
	}

	local Function is syncEditorState(){
		local Boolean is ro: coord:isActivePaletteReadOnly();
		local Array of Int is cols: coord:activeColors();
		local Int is sel: coord:selectedEditorSwatchIndex();
		isReadOnlyEm:emit(value: ro);
		isCustomEm:emit(value: !ro);
		nameTextEm:emit(value: coord:activePaletteName());
		if { !suppressTableRebuild } then {
			rebuildSwatchTable(colors: cols, selIdx: sel, readOnly: ro);
		}
	}

	local Function is rebuildSwatchTable(Array of Int is colors, Int is selIdx, Boolean is readOnly){
		swatchTable:setReorderable(next: !readOnly);
		local Array of Array of String is rows: Array();
		local Int is i: 0;
		while { i < colors:length() } {
			rows:add(item: Array(['', '', '']));
			i: i + 1;
		}
		swatchTable:setRows(next: rows);
		swatchTable:selectedIndex: if({ selIdx >= 0 && selIdx < colors:length() }, { selIdx }, { -1 });
		i: 0;
		while { i < colors:length() } {
			local Int is idx: i;
			local Int is argb: colors:get(index: i);
			if { readOnly } then {
				swatchTable:setCellWidget(
					row: idx,
					col: 1,
					widget: ColorSwatchNode(color: argb, widthPx: 18, heightPx: 18) as Node
				);
			} else {
				local Node is pickerNode: ColorSwatchDropdown(
					color: DrawShape:argbToColor(argb: argb),
					showPicker: true,
					showHistory: false,
					linearPicker: true,
					compactPicker: true,
					showAlpha: true,
					tooltip: 'Pick HSL/Alpha color',
					onChange: local Function(Color is c){
						suppressTableRebuild: true;
						coord:selectEditorSwatch(index: idx);
						coord:setPaletteSwatchColor(index: idx, argb: DrawShape:colorToArgb(c: c));
						suppressTableRebuild: false;
					}
				);
				local Node is removeBtn: Button(
					label: '×',
					compact: true,
					padXPt: 3.0,
					padYPt: 0.0,
					tooltip: 'Remove swatch',
					onClick: local Function(){
						coord:removePaletteSwatch(index: idx);
					}
				);
				swatchTable:setCellWidget(row: idx, col: 1, widget: pickerNode);
				swatchTable:setCellWidget(row: idx, col: 2, widget: removeBtn);
			}
			i: i + 1;
		}
	}
}
