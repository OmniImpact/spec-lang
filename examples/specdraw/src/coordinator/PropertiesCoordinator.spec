#! Package specdraw:coordinator
#! Self-contained CIMV sub-coordinator for SpecDraw page, shape, and gradient properties.

## Manages page/shape property emitters, gradient stop editing, and armed palette swatch targets.
Class of IPropertiesCoordinator is PropertiesCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', [Color, GradientStop]],
		['specdraw', 'model', [ColorPalette, DocUnit, DrawDoc, DrawShape, DrawTextAlign, FillKind, ShapeKind, SwatchTarget]],
		['specdraw', 'util', SpecDrawConsts],
		['specdraw', 'coordinator', 'interfaces', [IDocHost, IPropertiesCoordinator, NoOpDocHost]]
	];

	local IDocHost is host;

	local BoolEmitter is pagePropVisibleEm: (initial: false);
	local BoolEmitter is shapePropVisibleEm: (initial: false);
	local BoolEmitter is rectCornerVisibleEm: (initial: false);
	local BoolEmitter is textPropVisibleEm: (initial: false);
	local BoolEmitter is gradPropVisibleEm: (initial: false);
	local BoolEmitter is solidFillVisibleEm: (initial: true);
	local BoolEmitter is linearGradVisibleEm: (initial: false);
	local IntEmitter is gradStopRevEm: (initial: 0);
	local IntEmitter is selectedGradStopIdxEm: (initial: 0);
	local FloatEmitter is selectedGradStopOffsetPctEm: (initial: 0.0);
	local IntEmitter is selectedGradStopColorEm: (initial: 0xFF4C8BF5);
	local FloatEmitter is selectedGradStopAlphaPctEm: (initial: 100.0);
	local BoolEmitter is canRemoveGradStopEm: (initial: false);
	local Int is selectedGradStopIdx: 0;
	local BoolEmitter is propEmptyVisibleEm: (initial: true);
	local FloatEmitter is pageWidthEm: (initial: 800.0);
	local FloatEmitter is pageHeightEm: (initial: 600.0);
	local IntEmitter is pageUnitIdxEm: (initial: 0);
	local IntEmitter is pageBgColorEm: (initial: 0xFFFFFFFF);
	local BoolEmitter is pageGridEnabledEm: (initial: false);
	local BoolEmitter is pageSnapToGridEm: (initial: false);
	local FloatEmitter is pageGridSpacingEm: (initial: 20.0);
	local FloatEmitter is shapeBorderWidthEm: (initial: 2.0);
	local FloatEmitter is shapeCornerRadiusEm: (initial: 0.0);
	local IntEmitter is shapeFillKindIdxEm: (initial: 0);
	local IntEmitter is shapeBorderColorEm: (initial: 0xFF1B3A70);
	local IntEmitter is shapeFillColorEm: (initial: 0xFF4C8BF5);
	local IntEmitter is shapeFillColor2Em: (initial: 0xFF1E3A8A);
	local FloatEmitter is shapeGradAngleEm: (initial: 0.0);
	local TextEmitter is shapeTextContentEm: (initial: '');
	local FloatEmitter is shapeFontSizeEm: (initial: 24.0);
	local BoolEmitter is shapeTextBoldEm: (initial: false);
	local BoolEmitter is shapeTextItalicEm: (initial: false);
	local BoolEmitter is shapeTextMonoEm: (initial: false);
	local IntEmitter is shapeTextAlignIdxEm: (initial: 0);

	local SwatchTarget is armedSwatchTarget: SwatchTarget:NONE;
	local BoolEmitter is armPageBgEm: (initial: false);
	local BoolEmitter is armBorderColEm: (initial: false);
	local BoolEmitter is armFillColEm: (initial: false);
	local BoolEmitter is armFillCol2Em: (initial: false);
	local BoolEmitter is armGradStopEm: (initial: false);
	local BoolEmitter is armNoneEm: (initial: false);

	## Initializes [PropertiesCoordinator] backed by [host].
	replace Function is init(IDocHost is host){
		:host: host;
	}

	## Clears the host reference on teardown to break retain cycles.
	Function is clearHost(){
		host: NoOpDocHost() as IDocHost;
	}

	local Function is withActiveDoc(Function(DrawDoc) is action){
		if { !host:hasActiveDoc() } then { return; }
		action(host:currentDoc());
	}

	local Function is withSelectedShape(Function(DrawDoc, DrawShape) is action){
		local Int is sid: host:primarySelectedShapeId();
		if { !host:hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: host:currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		action(doc, s);
	}

	replace Function of BoolEmitter is isPageVisible(){ return pagePropVisibleEm; }
	replace Function of BoolEmitter is isShapeVisible(){ return shapePropVisibleEm; }
	replace Function of BoolEmitter is isRectCornerVisible(){ return rectCornerVisibleEm; }
	replace Function of BoolEmitter is isTextVisible(){ return textPropVisibleEm; }
	replace Function of BoolEmitter is isGradientVisible(){ return gradPropVisibleEm; }
	replace Function of BoolEmitter is isSolidFillVisible(){ return solidFillVisibleEm; }
	replace Function of BoolEmitter is isLinearGradVisible(){ return linearGradVisibleEm; }
	replace Function of IntEmitter is gradStopRev(){ return gradStopRevEm; }
	replace Function of IntEmitter is selectedGradStopIndex(){ return selectedGradStopIdxEm; }
	replace Function of FloatEmitter is selectedGradStopOffsetPct(){ return selectedGradStopOffsetPctEm; }
	replace Function of IntEmitter is selectedGradStopColor(){ return selectedGradStopColorEm; }
	replace Function of FloatEmitter is selectedGradStopAlphaPct(){ return selectedGradStopAlphaPctEm; }
	replace Function of BoolEmitter is canRemoveGradStop(){ return canRemoveGradStopEm; }
	replace Function of BoolEmitter is isEmptyVisible(){ return propEmptyVisibleEm; }
	replace Function of FloatEmitter is pageWidth(){ return pageWidthEm; }
	replace Function of FloatEmitter is pageHeight(){ return pageHeightEm; }
	replace Function of IntEmitter is pageUnitIndex(){ return pageUnitIdxEm; }
	replace Function of IntEmitter is pageBackgroundColor(){ return pageBgColorEm; }
	replace Function of BoolEmitter is pageGridEnabled(){ return pageGridEnabledEm; }
	replace Function of BoolEmitter is pageSnapToGrid(){ return pageSnapToGridEm; }
	replace Function of FloatEmitter is pageGridSpacing(){ return pageGridSpacingEm; }
	replace Function of FloatEmitter is shapeBorderWidth(){ return shapeBorderWidthEm; }
	replace Function of FloatEmitter is shapeCornerRadius(){ return shapeCornerRadiusEm; }
	replace Function of IntEmitter is shapeFillKindIndex(){ return shapeFillKindIdxEm; }
	replace Function of IntEmitter is shapeBorderColor(){ return shapeBorderColorEm; }
	replace Function of IntEmitter is shapeFillColor(){ return shapeFillColorEm; }
	replace Function of IntEmitter is shapeFillColor2(){ return shapeFillColor2Em; }
	replace Function of TextEmitter is shapeTextContent(){ return shapeTextContentEm; }
	replace Function of FloatEmitter is shapeFontSize(){ return shapeFontSizeEm; }
	replace Function of BoolEmitter is shapeTextBold(){ return shapeTextBoldEm; }
	replace Function of BoolEmitter is shapeTextItalic(){ return shapeTextItalicEm; }
	replace Function of BoolEmitter is shapeTextMono(){ return shapeTextMonoEm; }
	replace Function of IntEmitter is shapeTextAlignIndex(){ return shapeTextAlignIdxEm; }
	replace Function of FloatEmitter is shapeGradAngle(){ return shapeGradAngleEm; }

	## Returns the currently selected gradient stop index.
	Function of Int is currentGradStopIndex(){ return selectedGradStopIdx; }

	## Selects gradient stop [index] during canvas handle dragging without arming a swatch target.
	Function is setActiveGradStopIndex(Int is index){
		selectedGradStopIdx: index;
		sync();
	}

	## Updates the corner-radius emitter during interactive manipulate drags.
	Function is emitCornerRadius(Int is radius){
		shapeCornerRadiusEm:emit(value: radius as Float);
	}

	replace Function of Array of GradientStop is activeGradStops(){
		local Array of GradientStop is out: Array();
		withSelectedShape(action: local Function(DrawDoc is _doc, DrawShape is s){
			s:ensureGradStops();
			out: s:gradStops;
		});
		return out;
	}

	replace Function is setPageWidth(Float is width){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is nextW: (width + 0.5) as Int;
			if { nextW < 1 } then { nextW: 1; }
			if { nextW > SpecDrawConsts:MAX_DOC_DIM } then { nextW: SpecDrawConsts:MAX_DOC_DIM; }
			if { doc:width == nextW } then { return; }
			doc:width: nextW;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setPageHeight(Float is height){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is nextH: (height + 0.5) as Int;
			if { nextH < 1 } then { nextH: 1; }
			if { nextH > SpecDrawConsts:MAX_DOC_DIM } then { nextH: SpecDrawConsts:MAX_DOC_DIM; }
			if { doc:height == nextH } then { return; }
			doc:height: nextH;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setPageUnitIndex(Int is index){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local DocUnit is nextU: if({ index == 1 }, { DocUnit:POINTS }, { DocUnit:PIXELS });
			if { doc:unit == nextU } then { return; }
			doc:unit: nextU;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setPageGridEnabled(Boolean is enabled){
		withActiveDoc(action: local Function(DrawDoc is doc){
			if { doc:gridEnabled == enabled } then { return; }
			doc:gridEnabled: enabled;
			doc:dirty: true;
			pageGridEnabledEm:emit(value: enabled);
			host:bumpCanvasRevision();
		});
	}

	replace Function is setPageSnapToGrid(Boolean is enabled){
		withActiveDoc(action: local Function(DrawDoc is doc){
			if { doc:snapToGrid == enabled } then { return; }
			doc:snapToGrid: enabled;
			doc:dirty: true;
			pageSnapToGridEm:emit(value: enabled);
		});
	}

	replace Function is setPageGridSpacing(Float is spacing){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is nextSp: (spacing + 0.5) as Int;
			if { nextSp < SpecDrawConsts:MIN_GRID_SPACING } then { nextSp: SpecDrawConsts:MIN_GRID_SPACING; }
			if { nextSp > SpecDrawConsts:MAX_GRID_SPACING } then { nextSp: SpecDrawConsts:MAX_GRID_SPACING; }
			if { doc:gridSpacing == nextSp } then { return; }
			doc:gridSpacing: nextSp;
			doc:dirty: true;
			pageGridSpacingEm:emit(value: nextSp as Float);
			if { doc:gridEnabled } then { host:bumpCanvasRevision(); }
		});
	}

	replace Function of BoolEmitter is isSwatchTargetArmed(SwatchTarget is target){
		return match target when [
			SwatchTarget:PAGE_BG: { armPageBgEm },
			SwatchTarget:BORDER: { armBorderColEm },
			SwatchTarget:FILL1: { armFillColEm },
			SwatchTarget:FILL2: { armFillCol2Em },
			SwatchTarget:GRAD_STOP: { armGradStopEm },
			else: { armNoneEm }
		];
	}

	replace Function of BoolEmitter is isPageBgTargetArmed(){ return armPageBgEm; }
	replace Function of BoolEmitter is isBorderTargetArmed(){ return armBorderColEm; }
	replace Function of BoolEmitter is isFill1TargetArmed(){ return armFillColEm; }

	local Function is toggleSwatchTarget(SwatchTarget is target){
		if { armedSwatchTarget == target } then {
			armedSwatchTarget: SwatchTarget:NONE;
		} else {
			armedSwatchTarget: target;
			host:emitStatus(text: 'Click a palette swatch to assign color');
		}
		syncArmedSwatchEmitters();
	}

	replace Function is armSwatchTarget(SwatchTarget is target){
		toggleSwatchTarget(target: target);
	}

	replace Function is armPageBgTarget(){ toggleSwatchTarget(target: SwatchTarget:PAGE_BG); }
	replace Function is armBorderTarget(){ toggleSwatchTarget(target: SwatchTarget:BORDER); }
	replace Function is armFill1Target(){ toggleSwatchTarget(target: SwatchTarget:FILL1); }

	## Assigns a clicked palette [payload] to the currently armed swatch target, if any.
	Function is pickPaletteColor(String is payload){
		if { armedSwatchTarget == SwatchTarget:NONE } then { return; }
		local SwatchTarget is target: armedSwatchTarget;
		armedSwatchTarget: SwatchTarget:NONE;
		syncArmedSwatchEmitters();
		match target when [
			SwatchTarget:PAGE_BG: { dropPageBackgroundColor(payload: payload); },
			SwatchTarget:BORDER: { dropShapeBorderColor(payload: payload); },
			SwatchTarget:FILL1: { dropShapeFillColor(payload: payload); },
			SwatchTarget:FILL2: { dropShapeFillColor2(payload: payload); },
			SwatchTarget:GRAD_STOP: { dropSelectedGradStopColor(payload: payload); },
			else: {}
		]
	}

	local Function is syncArmedSwatchEmitters(){
		armPageBgEm:emit(value: armedSwatchTarget == SwatchTarget:PAGE_BG);
		armBorderColEm:emit(value: armedSwatchTarget == SwatchTarget:BORDER);
		armFillColEm:emit(value: armedSwatchTarget == SwatchTarget:FILL1);
		armFillCol2Em:emit(value: armedSwatchTarget == SwatchTarget:FILL2);
		armGradStopEm:emit(value: armedSwatchTarget == SwatchTarget:GRAD_STOP);
	}

	replace Function is dropPageBackgroundColor(String is payload){
		withActiveDoc(action: local Function(DrawDoc is doc){
			doc:backgroundColor: ColorPalette:decodePayload(payload: payload, fallback: doc:backgroundColor);
			doc:dirty: true;
			host:emitStatus(text: 'Updated page background');
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeBorderWidth(Float is width){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			local Int is nextW: (width + 0.5) as Int;
			if { nextW < 0 } then { nextW: 0; }
			if { nextW > SpecDrawConsts:MAX_BORDER_WIDTH } then { nextW: SpecDrawConsts:MAX_BORDER_WIDTH; }
			if { s:strokeWidth == nextW } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:strokeWidth: nextW;
			doc:dirty: true;
			host:emitStatus(text: "Shape #{{s:id}} border thickness: {{nextW}}");
			host:syncAllEmitters();
		});
	}

	replace Function is dropShapeBorderColor(String is payload){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:strokeColor: ColorPalette:decodePayload(payload: payload, fallback: s:strokeColor);
			doc:dirty: true;
			host:emitStatus(text: "Updated shape #{{s:id}} border color");
			host:syncAllEmitters();
		});
	}

	replace Function is dropShapeFillColor(String is payload){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:fillColor: ColorPalette:decodePayload(payload: payload, fallback: s:fillColor);
			doc:dirty: true;
			host:emitStatus(text: "Updated shape #{{s:id}} fill color");
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeCornerRadius(Float is radius){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			local Int is nextR: (radius + 0.5) as Int;
			if { nextR < 0 } then { nextR: 0; }
			if { nextR > SpecDrawConsts:MAX_CORNER_RADIUS } then { nextR: SpecDrawConsts:MAX_CORNER_RADIUS; }
			if { s:cornerRadius == nextR } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:cornerRadius: nextR;
			doc:dirty: true;
			host:emitStatus(text: "Shape #{{s:id}} corner radius: {{nextR}}");
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeFillKindIndex(Int is index){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			local FillKind is nextFk: match [
				{ index == 1 }: { FillKind:LINEAR_GRADIENT },
				{ index == 2 }: { FillKind:RADIAL_GRADIENT },
				{ index == 3 }: { FillKind:CONICAL_GRADIENT },
				else: { FillKind:SOLID }
			];
			if { s:fillKind == nextFk } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:fillKind: nextFk;
			s:ensureGradStops();
			s:hasCustomGradCoords: false;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is dropShapeFillColor2(String is payload){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:fillColor2: ColorPalette:decodePayload(payload: payload, fallback: s:fillColor2);
			doc:dirty: true;
			host:emitStatus(text: "Updated shape #{{s:id}} gradient color");
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeGradAngle(Float is angle){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:gradAngleDeg: angle;
			s:hasCustomGradCoords: false;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is selectGradStop(Int is index){
		withSelectedShape(action: local Function(DrawDoc is _doc, DrawShape is s){
			s:ensureGradStops();
			local Int is n: s:gradStops:length();
			if { n == 0 } then { return; }
			selectedGradStopIdx: if({ index < 0 }, { 0 }, { if({ index >= n }, { n - 1 }, { index }) });
			armedSwatchTarget: SwatchTarget:GRAD_STOP;
			syncArmedSwatchEmitters();
			sync();
		});
	}

	replace Function is addDefaultGradStop(){ addGradStop(offset: -1.0); }

	replace Function is addGradStop(Float is offset: -1.0){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:ensureGradStops();
			local Float is newOff: offset;
			if { newOff < 0.0 } then {
				local Int is n: s:gradStops:length();
				if { selectedGradStopIdx >= 0 && selectedGradStopIdx + 1 < n } then {
					newOff: (s:gradStops:get(index: selectedGradStopIdx):offset + s:gradStops:get(index: selectedGradStopIdx + 1):offset) * 0.5;
				} else if { n >= 2 } then {
					newOff: (s:gradStops:get(index: n - 2):offset + s:gradStops:get(index: n - 1):offset) * 0.5;
				} else {
					newOff: 0.5;
				}
			}
			if { newOff < 0.0 } then { newOff: 0.0; }
			if { newOff > 1.0 } then { newOff: 1.0; }
			local Int is baseArgb: if({ selectedGradStopIdx >= 0 && selectedGradStopIdx < s:gradStops:length() }, {
				DrawShape:colorToArgb(c: s:gradStops:get(index: selectedGradStopIdx):color)
			}, {
				s:fillColor
			});
			local GradientStop is inserted: (offset: newOff, color: DrawShape:argbToColor(argb: baseArgb));
			s:gradStops:add(item: inserted);
			local Int is insIdx: s:gradStops:length() - 1;
			while { insIdx > 0 && s:gradStops:get(index: insIdx - 1):offset > newOff } {
				local GradientStop is prev: s:gradStops:get(index: insIdx - 1);
				s:gradStops:set(index: insIdx - 1, item: inserted);
				s:gradStops:set(index: insIdx, item: prev);
				insIdx: insIdx - 1;
			}
			selectedGradStopIdx: insIdx;
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is removeSelectedGradStop(){
		removeGradStop(index: selectedGradStopIdx);
	}

	replace Function is removeGradStop(Int is index){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			s:ensureGradStops();
			if { s:gradStops:length() <= 2 || index < 0 || index >= s:gradStops:length() } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:gradStops:removeAt(index: index);
			if { selectedGradStopIdx >= s:gradStops:length() } then {
				selectedGradStopIdx: s:gradStops:length() - 1;
			}
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setGradStopOffset(Int is index, Float is offset01, Boolean is commitUndo: true){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			s:ensureGradStops();
			if { index < 0 || index >= s:gradStops:length() } then { return; }
			if { commitUndo } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			}
			local Float is cl: if({ offset01 < 0.0 }, { 0.0 }, { if({ offset01 > 1.0 }, { 1.0 }, { offset01 }) });
			local GradientStop is target: s:gradStops:get(index: index);
			target:offset: cl;
			local Int is curIdx: index;
			while { curIdx > 0 && s:gradStops:get(index: curIdx - 1):offset > s:gradStops:get(index: curIdx):offset } {
				local GradientStop is prev: s:gradStops:get(index: curIdx - 1);
				s:gradStops:set(index: curIdx - 1, item: target);
				s:gradStops:set(index: curIdx, item: prev);
				curIdx: curIdx - 1;
			}
			while { curIdx + 1 < s:gradStops:length() && s:gradStops:get(index: curIdx + 1):offset < s:gradStops:get(index: curIdx):offset } {
				local GradientStop is nxt: s:gradStops:get(index: curIdx + 1);
				s:gradStops:set(index: curIdx + 1, item: target);
				s:gradStops:set(index: curIdx, item: nxt);
				curIdx: curIdx + 1;
			}
			selectedGradStopIdx: curIdx;
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			if { commitUndo } then {
				host:syncAllEmitters();
			} else {
				sync();
				host:bumpCanvasRevision();
			}
		});
	}

	replace Function is setSelectedGradStopOffsetPct(Float is pct){
		setGradStopOffset(index: selectedGradStopIdx, offset01: pct / 100.0, commitUndo: true);
	}

	replace Function is setSelectedGradStopAlphaPct(Float is pct){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			s:ensureGradStops();
			if { selectedGradStopIdx < 0 || selectedGradStopIdx >= s:gradStops:length() } then { return; }
			local Float is clampedPct: if({ pct < 0.0 }, { 0.0 }, { if({ pct > 100.0 }, { 100.0 }, { pct }) });
			local Int is a: ((clampedPct * 255.0 / 100.0) + 0.5) as Int;
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local GradientStop is st: s:gradStops:get(index: selectedGradStopIdx);
			local Int is curArgb: st:color:toArgb();
			st:color: DrawShape:argbToColor(argb: (curArgb & 0x00FFFFFF) | (a << 24));
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is dropSelectedGradStopColor(String is payload){
		dropGradStopColor(index: selectedGradStopIdx, payload: payload);
	}

	replace Function is dropGradStopColor(Int is index, String is payload){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			s:ensureGradStops();
			if { index < 0 || index >= s:gradStops:length() } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local GradientStop is st: s:gradStops:get(index: index);
			local Int is col: ColorPalette:decodePayload(payload: payload, fallback: DrawShape:colorToArgb(c: st:color));
			st:color: DrawShape:argbToColor(argb: col);
			selectedGradStopIdx: index;
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			host:emitStatus(text: "Updated gradient stop #{{index + 1}} color");
			host:syncAllEmitters();
		});
	}

	replace Function is swapGradStopColors(Int is fromIdx, Int is toIdx){
		if { fromIdx == toIdx } then { return; }
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			s:ensureGradStops();
			local Int is n: s:gradStops:length();
			if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local GradientStop is a: s:gradStops:get(index: fromIdx);
			local GradientStop is b: s:gradStops:get(index: toIdx);
			local Color is tmp: a:color;
			a:color: b:color;
			b:color: tmp;
			selectedGradStopIdx: toIdx;
			s:syncLegacyFillColorsFromStops();
			doc:dirty: true;
			host:emitStatus(text: 'Reordered gradient stop colors');
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeTextContent(String is text){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			if { s:textContent == text } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:textContent: text;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeFontSize(Float is size){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			local Int is nextFs: (size + 0.5) as Int;
			if { nextFs < 6 } then { nextFs: 6; }
			if { nextFs > 256 } then { nextFs: 256; }
			if { s:fontSize == nextFs } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:fontSize: nextFs;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeTextBold(Boolean is bold){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			if { s:textBold == bold } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:textBold: bold;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeTextItalic(Boolean is italic){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			if { s:textItalic == italic } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:textItalic: italic;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeTextMono(Boolean is mono){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			if { s:textMono == mono } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:textMono: mono;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	replace Function is setShapeTextAlignIndex(Int is index){
		withSelectedShape(action: local Function(DrawDoc is doc, DrawShape is s){
			local DrawTextAlign is nextAl: match [
				{ index == 1 }: { DrawTextAlign:CENTER },
				{ index == 2 }: { DrawTextAlign:RIGHT },
				else: { DrawTextAlign:LEFT }
			];
			if { s:textAlign == nextAl } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			s:textAlign: nextAl;
			doc:dirty: true;
			host:syncAllEmitters();
		});
	}

	## Synchronizes all page, shape, and gradient property emitters from the active document and selection.
	Function is sync(){
		local Boolean is hasDoc: host:hasActiveDoc();
		local Int is sid: host:primarySelectedShapeId();
		local DrawShape is selShape: if({ hasDoc && sid > 0 }, { host:currentDoc():findShapeById(shapeId: sid) }, { DrawShape() });
		local Boolean is showShape: hasDoc && selShape:id > 0 && !host:isPagePropSelected();
		local Boolean is showPage: hasDoc && !showShape;
		shapePropVisibleEm:emit(value: showShape);
		pagePropVisibleEm:emit(value: showPage);
		propEmptyVisibleEm:emit(value: !showPage && !showShape);
		if { !hasDoc } then { return; }
		local DrawDoc is active: host:currentDoc();
		pageWidthEm:emit(value: active:width as Float);
		pageHeightEm:emit(value: active:height as Float);
		pageUnitIdxEm:emit(value: if({ active:unit == DocUnit:POINTS }, { 1 }, { 0 }));
		pageBgColorEm:emit(value: active:backgroundColor);
		pageGridEnabledEm:emit(value: active:gridEnabled);
		pageSnapToGridEm:emit(value: active:snapToGrid);
		pageGridSpacingEm:emit(value: active:gridSpacing as Float);
		if { showShape } then {
			syncShapeProps(selShape: selShape);
		} else {
			rectCornerVisibleEm:emit(value: false);
			textPropVisibleEm:emit(value: false);
			gradPropVisibleEm:emit(value: false);
			solidFillVisibleEm:emit(value: false);
			linearGradVisibleEm:emit(value: false);
		}
	}

	local Function is syncShapeProps(DrawShape is selShape){
		local Int is fkIdx: match selShape:fillKind when [
			FillKind:LINEAR_GRADIENT: { 1 },
			FillKind:RADIAL_GRADIENT: { 2 },
			FillKind:CONICAL_GRADIENT: { 3 },
			else: { 0 }
		];
		rectCornerVisibleEm:emit(value: selShape:kind == ShapeKind:RECTANGLE);
		local Boolean is isTxt: selShape:isTextKind();
		textPropVisibleEm:emit(value: isTxt);
		if { isTxt } then {
			shapeTextContentEm:emit(value: selShape:textContent);
			shapeFontSizeEm:emit(value: selShape:fontSize as Float);
			shapeTextBoldEm:emit(value: selShape:textBold);
			shapeTextItalicEm:emit(value: selShape:textItalic);
			shapeTextMonoEm:emit(value: selShape:textMono);
			local Int is alIdx: match selShape:textAlign when [
				DrawTextAlign:CENTER: { 1 },
				DrawTextAlign:RIGHT: { 2 },
				else: { 0 }
			];
			shapeTextAlignIdxEm:emit(value: alIdx);
		}
		local Boolean is isGrad: selShape:fillKind != FillKind:SOLID;
		gradPropVisibleEm:emit(value: isGrad);
		solidFillVisibleEm:emit(value: !isGrad);
		linearGradVisibleEm:emit(value: selShape:fillKind == FillKind:LINEAR_GRADIENT || selShape:fillKind == FillKind:CONICAL_GRADIENT);
		shapeBorderWidthEm:emit(value: selShape:strokeWidth as Float);
		shapeCornerRadiusEm:emit(value: selShape:cornerRadius as Float);
		shapeFillKindIdxEm:emit(value: fkIdx);
		shapeBorderColorEm:emit(value: selShape:strokeColor);
		shapeFillColorEm:emit(value: selShape:fillColor);
		shapeFillColor2Em:emit(value: selShape:fillColor2);
		shapeGradAngleEm:emit(value: selShape:gradAngleDeg);
		if { isGrad } then {
			selShape:ensureGradStops();
			local Int is nStops: selShape:gradStops:length();
			if { selectedGradStopIdx < 0 } then { selectedGradStopIdx: 0; }
			if { selectedGradStopIdx >= nStops && nStops > 0 } then { selectedGradStopIdx: nStops - 1; }
			selectedGradStopIdxEm:emit(value: selectedGradStopIdx);
			canRemoveGradStopEm:emit(value: nStops > 2);
			if { selectedGradStopIdx >= 0 && selectedGradStopIdx < nStops } then {
				local GradientStop is activeSt: selShape:gradStops:get(index: selectedGradStopIdx);
				selectedGradStopOffsetPctEm:emit(value: activeSt:offset * 100.0);
				selectedGradStopColorEm:emit(value: DrawShape:colorToArgb(c: activeSt:color));
				local Int is stA: (activeSt:color:toArgb() >> 24) & 255;
				selectedGradStopAlphaPctEm:emit(value: (stA as Float) * 100.0 / 255.0);
			}
			gradStopRevEm:emit(value: gradStopRevEm:current() + 1);
		}
	}
}
