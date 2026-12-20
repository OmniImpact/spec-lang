#! Package specdraw:coordinator
#! Self-contained CIMV sub-coordinator for SpecDraw color palettes and the palette editor popover.

## Manages the read-only Default palette, custom palettes, persistence, and palette editor state.
Class of IPaletteCoordinator is PaletteCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'struct', [Array, List]],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]],
		['specdraw', 'model', [ColorPalette, DrawShape, PaletteDef]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', [IPaletteCoordinator, ISettingsStore]]
	];

	local ISettingsStore is settingsStore;
	local Function(String) is onPickColor: local Function(String is _payload){};
	local Function(String) is onDragStartCb: local Function(String is _payload){};
	local Function(String) is onDragEndCb: local Function(String is _payload){};
	local Array of Int is defaultColors: ColorPalette:basicColors();
	local Array of PaletteDef is palettesList: Array();
	local Int is editorSwatchIdx: 0;

	local IntEmitter is paletteIdxEm: (initial: 0);
	local IntEmitter is paletteRevEm: (initial: 0);
	local IntEmitter is editorTableRevEm: (initial: 0);
	local BoolEmitter is paletteEditorOpenEm: (initial: false);
	local BoolEmitter is activeCustomEm: (initial: false);
	local BoolEmitter is activeReadOnlyEm: (initial: true);
	local TextEmitter is activeNameEm: (initial: '');
	local StringListEmitter is paletteNamesEm: ();
	local ListEmitter of Array of String is editorRowsEm: ();
	local IntEmitter is selectedSwatchArgbEm: (initial: 0xFF000000);

	## Initializes [PaletteCoordinator] with [settingsStore] and swatch-click [onPickColor] handler.
	replace Function is init(
		ISettingsStore is settingsStore,
		Function(String) is onPickColor: local Function(String is _payload){}
	){
		:settingsStore: settingsStore;
		:onPickColor: onPickColor;
		loadFromStore();
	}

	replace Function of IntEmitter is selectedPaletteIndex(){ return paletteIdxEm; }
	replace Function of IntEmitter is paletteRevision(){ return paletteRevEm; }
	replace Function of IntEmitter is paletteEditorTableRevision(){ return editorTableRevEm; }
	replace Function of BoolEmitter is isActivePaletteCustom(){ return activeCustomEm; }
	replace Function of BoolEmitter is isActivePaletteReadOnlyEmitter(){ return activeReadOnlyEm; }
	replace Function of TextEmitter is activePaletteNameEmitter(){ return activeNameEm; }
	replace Function of BoolEmitter is isPaletteEditorOpen(){ return paletteEditorOpenEm; }
	replace Function of StringListEmitter is paletteNamesEmitter(){ return paletteNamesEm; }
	replace Function of ListEmitter of Array of String is editorSwatchRows(){ return editorRowsEm; }
	replace Function of IntEmitter is selectedSwatchArgb(){ return selectedSwatchArgbEm; }

	## Binds host drag-cursor callbacks for swatch dragging.
	Function is bindDragCallbacks(Function(String) is onDragStart, Function(String) is onDragEnd){
		onDragStartCb: onDragStart;
		onDragEndCb: onDragEnd;
	}

	## Clears bound callbacks on teardown to break retain cycles.
	Function is clearCallbacks(){
		onPickColor: local Function(String is _payload){};
		onDragStartCb: local Function(String is _payload){};
		onDragEndCb: local Function(String is _payload){};
	}

	local Function is loadFromStore(){
		palettesList:clear();
		palettesList:add(item: PaletteDef(name: SpecDrawStrings:PALETTE_BASIC, colors: defaultColors, readOnly: true));
		local String is raw: settingsStore:loadPalettesJson();
		local Array of PaletteDef is custom: ColorPalette:decodePalettesJson(jsonText: raw);
		local Int is i: 0;
		while { i < custom:length() } {
			local PaletteDef is p: custom:get(index: i);
			if { p:name != SpecDrawStrings:PALETTE_BASIC } then {
				palettesList:add(item: p);
			}
			i: i + 1;
		}
		local String is activeName: ColorPalette:decodeActivePaletteName(jsonText: raw);
		local Int is targetIdx: 0;
		if { activeName:length() > 0 } then {
			local Int is k: 0;
			while { k < palettesList:length() } {
				if { palettesList:get(index: k):name == activeName } then { targetIdx: k; }
				k: k + 1;
			}
		}
		paletteIdxEm:emit(value: targetIdx);
		editorSwatchIdx: 0;
		bumpRev();
	}

	local Function is saveToStore(){
		local PaletteDef is cur: activePaletteDef();
		settingsStore:savePalettesJson(
			palettesJson: ColorPalette:encodePalettesJson(palettes: palettesList, activeName: cur:name)
		);
	}

	local Function is syncEditorMeta(){
		local PaletteDef is cur: activePaletteDef();
		activeReadOnlyEm:emit(value: cur:readOnly);
		activeCustomEm:emit(value: !cur:readOnly);
		activeNameEm:emit(value: cur:name);
		local Int is sel: selectedEditorSwatchIndex();
		if { sel >= 0 && sel < cur:colors:length() } then {
			selectedSwatchArgbEm:emit(value: cur:colors:get(index: sel));
		} else {
			selectedSwatchArgbEm:emit(value: 0);
		}
		local [Array of String] is rows: [];
		times cur:colors:length() { (Int is idx)
			local Int is argb: cur:colors:get(index: idx);
			local String is label: if({ argb == 0 }, { 'Transparent' }, { DrawShape:argbToColor(argb: argb):toHexAlpha() });
			rows:push(item: Array(["{{idx + 1}}", label]));
		}
		editorRowsEm:emit(value: rows);
	}

	local Function is bumpRev(Boolean is rebuildTable: true){
		local Array of String is arr: paletteNames();
		local List of String is lst: List();
		times arr:length() { (Int is i)
			lst:push(item: arr:get(index: i));
		}
		paletteNamesEm:emit(value: lst);
		syncEditorMeta();
		paletteRevEm:emit(value: paletteRevEm:current() + 1);
		if { rebuildTable } then {
			editorTableRevEm:emit(value: editorTableRevEm:current() + 1);
		}
	}

	local Function of PaletteDef is activePaletteDef(){
		local Int is idx: paletteIdxEm:current();
		if { idx < 0 || idx >= palettesList:length() } then { idx: 0; }
		if { palettesList:length() == 0 } then {
			return PaletteDef(name: SpecDrawStrings:PALETTE_BASIC, colors: defaultColors, readOnly: true);
		}
		return palettesList:get(index: idx);
	}

	local Function of String is uniqueName(String is baseName){
		local String is candidate: baseName;
		local Int is suffix: 1;
		local Boolean is found: false;
		while { !found } {
			local Boolean is taken: false;
			local Int is i: 0;
			while { i < palettesList:length() } {
				if { palettesList:get(index: i):name == candidate } then { taken: true; }
				i: i + 1;
			}
			if { !taken } then {
				found: true;
			} else {
				suffix: suffix + 1;
				candidate: "{{baseName}} {{suffix}}";
			}
		}
		return candidate;
	}

	replace Function of Array of String is paletteNames(){
		local Array of String is names: Array();
		local Int is i: 0;
		while { i < palettesList:length() } {
			names:add(item: palettesList:get(index: i):name);
			i: i + 1;
		}
		if { names:length() == 0 } then { names:add(item: SpecDrawStrings:PALETTE_BASIC); }
		return names;
	}

	replace Function of Boolean is isActivePaletteReadOnly(){ return activePaletteDef():readOnly; }
	replace Function of String is activePaletteName(){ return activePaletteDef():name; }
	replace Function of Array of Int is activeColors(){ return activePaletteDef():colors; }

	replace Function of Array of String is activeSwatchPayloads(){
		local Array of Int is cols: activePaletteDef():colors;
		local Array of String is out: Array();
		times cols:length() { (Int is i)
			out:add(item: ColorPalette:encodePayload(argb: cols:get(index: i)));
		}
		return out;
	}

	replace Function of Array of String is activeSwatchTooltips(){
		local Array of Int is cols: activePaletteDef():colors;
		local Array of String is out: Array();
		times cols:length() { (Int is i)
			local Int is col: cols:get(index: i);
			out:add(item: if({ col == 0 }, { 'Transparent' }, { 'Color swatch (drag to property)' }));
		}
		return out;
	}

	replace Function of Array of Color is activeColorValues(){
		local Array of Int is cols: activePaletteDef():colors;
		local Array of Color is out: Array();
		times cols:length() { (Int is i)
			out:add(item: DrawShape:argbToColor(argb: cols:get(index: i)));
		}
		return out;
	}

	replace Function of Int is selectedEditorSwatchIndex(){
		local PaletteDef is p: activePaletteDef();
		if { p:colors:length() == 0 } then { return -1; }
		if { editorSwatchIdx < 0 } then { return 0; }
		if { editorSwatchIdx >= p:colors:length() } then { return p:colors:length() - 1; }
		return editorSwatchIdx;
	}

	replace Function is selectPalette(Int is index){
		if { index < 0 || index >= palettesList:length() } then { return; }
		if { paletteIdxEm:current() == index } then { return; }
		paletteIdxEm:emit(value: index);
		editorSwatchIdx: 0;
		saveToStore();
		bumpRev();
	}

	replace Function is editPalette(){
		editorSwatchIdx: 0;
		paletteEditorOpenEm:emit(value: true);
		bumpRev();
	}

	replace Function is closePaletteEditor(){
		paletteEditorOpenEm:emit(value: false);
	}

	replace Function is setPaletteEditorOpen(Boolean is open){
		paletteEditorOpenEm:emit(value: open);
	}

	replace Function is createPalette(){
		local String is name: uniqueName(baseName: 'Custom');
		local PaletteDef is next: (name: name, colors: ColorPalette:classic16Colors(), readOnly: false);
		palettesList:add(item: next);
		paletteIdxEm:emit(value: palettesList:length() - 1);
		editorSwatchIdx: 0;
		saveToStore();
		bumpRev();
	}

	replace Function is duplicateActivePalette(){
		local PaletteDef is cur: activePaletteDef();
		local String is name: uniqueName(baseName: "{{cur:name}} Copy");
		local Array of Int is copyCols: Array();
		local Int is i: 0;
		while { i < cur:colors:length() } {
			copyCols:add(item: cur:colors:get(index: i));
			i: i + 1;
		}
		palettesList:add(item: PaletteDef(name: name, colors: copyCols, readOnly: false));
		paletteIdxEm:emit(value: palettesList:length() - 1);
		editorSwatchIdx: 0;
		saveToStore();
		bumpRev();
	}

	replace Function is renameActivePalette(String is name){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local String is trimmed: name:trim();
		if { trimmed:length() == 0 || trimmed == SpecDrawStrings:PALETTE_BASIC } then { return; }
		if { cur:name == trimmed } then { return; }
		cur:name: trimmed;
		saveToStore();
		bumpRev();
	}

	replace Function is deleteActivePalette(){
		local Int is idx: paletteIdxEm:current();
		if { idx <= 0 || idx >= palettesList:length() } then { return; }
		if { palettesList:get(index: idx):readOnly } then { return; }
		palettesList:removeAt(index: idx);
		local Int is nextIdx: if({ idx >= palettesList:length() }, { palettesList:length() - 1 }, { idx });
		if { nextIdx < 0 } then { nextIdx: 0; }
		paletteIdxEm:emit(value: nextIdx);
		editorSwatchIdx: 0;
		saveToStore();
		bumpRev();
	}

	replace Function is selectEditorSwatch(Int is index){
		local PaletteDef is cur: activePaletteDef();
		if { index < 0 || index >= cur:colors:length() } then { return; }
		editorSwatchIdx: index;
		bumpRev();
	}

	replace Function is addPaletteSwatch(){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local Int is sel: selectedEditorSwatchIndex();
		local Int is newCol: if({ sel >= 0 && sel < cur:colors:length() }, { cur:colors:get(index: sel) }, { 0xFF4C8BF5 });
		cur:colors:add(item: newCol);
		editorSwatchIdx: cur:colors:length() - 1;
		saveToStore();
		bumpRev();
	}

	replace Function is removePaletteSwatch(Int is index){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		if { index < 0 || index >= cur:colors:length() } then { return; }
		cur:colors:removeAt(index: index);
		if { editorSwatchIdx >= cur:colors:length() } then {
			editorSwatchIdx: cur:colors:length() - 1;
		}
		if { editorSwatchIdx < 0 } then { editorSwatchIdx: 0; }
		saveToStore();
		bumpRev();
	}

	replace Function is reorderPaletteSwatch(Int is fromIdx, Int is toIdx){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local Int is n: cur:colors:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local Int is moved: cur:colors:get(index: fromIdx);
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				cur:colors:set(index: k, item: cur:colors:get(index: k + 1));
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				cur:colors:set(index: k, item: cur:colors:get(index: k - 1));
				k: k - 1;
			}
		}
		cur:colors:set(index: toIdx, item: moved);
		editorSwatchIdx: toIdx;
		saveToStore();
		bumpRev();
	}

	replace Function is setPaletteSwatchColor(Int is index, Int is argb){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		if { index < 0 || index >= cur:colors:length() } then { return; }
		if { cur:colors:get(index: index) == argb } then { return; }
		cur:colors:set(index: index, item: argb);
		saveToStore();
		bumpRev();
	}

	replace Function is setPaletteSwatchColorFromPicker(Int is index, Color is color){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		if { index < 0 || index >= cur:colors:length() } then { return; }
		local Int is argb: DrawShape:colorToArgb(c: color);
		editorSwatchIdx: index;
		if { cur:colors:get(index: index) == argb } then { return; }
		cur:colors:set(index: index, item: argb);
		saveToStore();
		bumpRev(rebuildTable: false);
	}

	replace Function is pickPaletteColor(String is payload){
		local Function(String) is cb: onPickColor;
		cb(payload);
	}

	replace Function is setSelectedSwatchColorFromPicker(Color is color){
		local Int is idx: selectedEditorSwatchIndex();
		if { idx < 0 } then { return; }
		setPaletteSwatchColorFromPicker(index: idx, color: color);
	}

	replace Function is removeSelectedPaletteSwatch(){
		local Int is idx: selectedEditorSwatchIndex();
		if { idx < 0 } then { return; }
		removePaletteSwatch(index: idx);
	}

	replace Function is beginSwatchDrag(String is payload){
		local Function(String) is cb: onDragStartCb;
		cb(payload);
	}

	replace Function is endSwatchDrag(String is payload){
		local Function(String) is cb: onDragEndCb;
		cb(payload);
	}
}
