#! Package specdraw:view
#! Floating [Popover] for managing custom color palettes with a reactive [TableView] and HSL picker.

## [Popover] anchored to [anchor] for editing custom palettes via [IPaletteCoordinator].
Class of Popover is PaletteEditorPopover{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Column, Node, Row]],
		['base', 'stitch', [Button, ColorSwatchDropdown, Label, SelectDropdown, TextInput]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['specdraw', 'coordinator', 'interfaces', IPaletteCoordinator]
	];

	IPaletteCoordinator is coord;
	Button is removeBtn: ();

	## Initializes a [PaletteEditorPopover] wrapping [anchor] and bound to [coord].
	merge Function is init(IPaletteCoordinator is coord, Node is anchor){
		:coord: coord;
		(
			anchor: anchor,
			content: buildEditorContent(),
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
	}

	local Function of Node is buildEditorContent(){
		removeBtn: Button(
			label: 'Remove',
			compact: true,
			tooltip: 'Remove selected swatch',
			onClick: coord:removeSelectedPaletteSwatch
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
				TableView(
					columns: Array(['#', 'Color']),
					colWidthsPt: Array([36.0, 200.0]),
					rowsEmitter: coord:editorSwatchRows(),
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
				),
				Row(
					gapPt: 4.0,
					visible: coord:isActivePaletteCustom(),
					flexFlags: Array([false, false, true]),
					children: Array([
						ColorSwatchDropdown(
							color: coord:selectedSwatchArgb(),
							showPicker: true,
							showHistory: false,
							linearPicker: true,
							compactPicker: true,
							showAlpha: true,
							tooltip: 'Pick HSL/Alpha color for selected swatch',
							onChange: coord:setSelectedSwatchColorFromPicker
						),
						removeBtn,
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
}
