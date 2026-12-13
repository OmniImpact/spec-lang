#! Package specdraw:view
#! Floating [Popover] for managing custom color palettes with a standard [TableView] grid of HSL dropdowns.

## [Popover] anchored to [anchor] for editing custom palettes via [IPaletteCoordinator].
Class of Popover is PaletteEditorPopover{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, Node, Row]],
		['base', 'stitch', [Button, ColorSwatchDropdown, Label, SelectDropdown, TextInput]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['base', 'scrap', ColorSwatch],
		['specdraw', 'coordinator', 'interfaces', IPaletteCoordinator]
	];

	IPaletteCoordinator is coord;
	Function is onRefresh: local Function(){};
	local SignalBag is bag: ();
	local TableView is swatchTable: ();

	## Initializes a [PaletteEditorPopover] wrapping [anchor] and bound to [coord].
	merge Function is init(
		IPaletteCoordinator is coord,
		Node is anchor,
		Function is onRefresh: local Function(){}
	){
		:coord: coord;
		:onRefresh: onRefresh;
		local Node is editorRoot: buildEditorContent();
		(
			anchor: anchor,
			content: editorRoot,
			open: coord:isPaletteEditorOpen(),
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
		onOpenChange: coord:setPaletteEditorOpen;
		bag:track(slot: 'rev', emitter: coord:paletteRevision(), collector: coord:paletteRevision():collect(
			onEmit: local Function(Int is _rev){
				local Function is rf: onRefresh;
				rf();
			}
		));
		bag:track(slot: 'tableRev', emitter: coord:paletteEditorTableRevision(), collector: coord:paletteEditorTableRevision():collect(
			onEmit: local Function(Int is _rev){
				rebuildSwatchTable();
				invalidate();
			}
		));
		rebuildSwatchTable();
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
			onSelect: coord:selectEditorSwatch,
			onReorder: coord:reorderPaletteSwatch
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
							enabled: coord:isActivePaletteCustom(),
							tooltip: 'Delete custom palette',
							onClick: coord:deleteActivePalette
						)
					])
				),
				Label(
					text: 'Default palette is read-only. Click New or Dup to customize.',
					muted: true,
					wrap: true,
					visible: coord:isActivePaletteReadOnlyEmitter()
				),
				Row(
					gapPt: 6.0,
					visible: coord:isActivePaletteCustom(),
					flexFlags: Array([false, true]),
					children: Array([
						Label(text: 'Name'),
						TextInput(
							text: coord:activePaletteNameEmitter(),
							submitOnBlur: true,
							onSubmit: coord:renameActivePalette
						)
					])
				),
				swatchTable,
				Row(
					gapPt: 4.0,
					visible: coord:isActivePaletteCustom(),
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

	local Function is rebuildSwatchTable(){
		local Boolean is readOnly: coord:isActivePaletteReadOnly();
		local Array of Int is colors: coord:activeColors();
		local Array of Color is colorVals: coord:activeColorValues();
		local Int is selIdx: coord:selectedEditorSwatchIndex();
		swatchTable:setReorderable(next: !readOnly);
		local Array of Array of String is rows: Array();
		times colors:length() { (Int is _i)
			rows:add(item: Array(['', '', '']));
		}
		swatchTable:setRows(next: rows);
		swatchTable:selectedIndex: if({ selIdx >= 0 && selIdx < colors:length() }, { selIdx }, { -1 });
		times colors:length() { (Int is idx)
			if { readOnly } then {
				swatchTable:setCellWidget(
					row: idx,
					col: 1,
					widget: ColorSwatch(color: colors:get(index: idx), widthPx: 18, heightPx: 18) as Node
				);
			} else {
				local Node is pickerNode: ColorSwatchDropdown(
					color: colorVals:get(index: idx),
					showPicker: true,
					showHistory: false,
					linearPicker: true,
					compactPicker: true,
					showAlpha: true,
					tooltip: 'Pick HSL/Alpha color',
					onChange: local Function(Color is c){
						coord:setPaletteSwatchColorFromPicker(index: idx, color: c);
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
		}
	}
}
