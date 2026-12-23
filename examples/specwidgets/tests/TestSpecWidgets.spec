#! specunit: suite
#! Headless CIMV unit tests for [WidgetDoc], [WidgetJsonCodec], and [SpecWidgetsCoordinator].

Class of SpecUnitTest is TestSpecWidgets{
	replace [String] is namespace: ['specwidgets', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'fabric', [DrawContext, PixelCanvas, StrokeStyle]],
		['base', 'suit', [FocusNav, InputEvent, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Rect]],
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['specwidgets', 'model', [ItemPlacement, SurfaceFillKind, WidgetDoc, WidgetItem, WidgetJsonCodec]],
		['specwidgets', 'util', WidgetRenderer],
		['specwidgets', 'coordinator', [RunnerControllerCoordinator, SpecWidgetsCoordinator]],
		['specwidgets', 'view', RunnerControllerScrap]
	];

	replace [Str] is testGroup: ['examples', 'specwidgets'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testDefaultDocAndItemCreation(){
		local WidgetDoc is doc: ();
		Assert:areEqualInt(400, doc:widthPt);
		Assert:areEqualInt(300, doc:heightPt);
		Assert:areEqualInt(10, doc:gridSizePt);
		Assert:isTrue(doc:snapEnabled);

		local Int is sIdx: doc:addSurface();
		local Int is lIdx: doc:addLine();
		local Int is tIdx: doc:addText();
		Assert:areEqualInt(0, sIdx);
		Assert:areEqualInt(1, lIdx);
		Assert:areEqualInt(2, tIdx);
		Assert:areEqualInt(3, doc:items:length());
	}

	Function is testJsonRoundTripWithGradientAndPlacements(){
		local WidgetDoc is doc: ();
		doc:widthPt: 480;
		doc:heightPt: 320;
		doc:addSurface();
		local WidgetItem is surf: doc:items:get(index: 0);
		surf:fillKind: SurfaceFillKind:LINEAR;
		surf:gradientAngleDeg: 45.0;
		surf:borderStyle: StrokeStyle:DOUBLE;
		surf:shadowBlur: 8.0;
		surf:shadowOffsetY: 4.0;
		doc:duplicatePlacement(itemIndex: 0);

		doc:addText();
		local WidgetItem is txt: doc:items:get(index: 1);
		txt:controllable: true;
		txt:controlKey: 'status';
		txt:text: 'Ready';
		txt:prefixText: 'State: ';
		txt:prefixBold: true;
		txt:suffixText: '!';
		txt:suffixBold: false;
		txt:textOutlinePt: 1.5;
		txt:textShadowBlur: 2.5;
		doc:widgetName: 'Status Badge';

		local String is encoded: WidgetJsonCodec():encodeDoc(doc: doc);
		local WidgetDoc is decoded: WidgetJsonCodec():decodeDoc(jsonText: encoded);
		Assert:areEqualString('Status Badge', decoded:widgetName);
		Assert:areEqualInt(480, decoded:widthPt);
		Assert:areEqualInt(320, decoded:heightPt);
		Assert:areEqualInt(2, decoded:items:length());
		Assert:areEqualInt(2, decoded:items:get(index: 0):placements:length());
		Assert:isTrue(decoded:items:get(index: 0):fillKind == SurfaceFillKind:LINEAR);
		Assert:isTrue(decoded:items:get(index: 0):borderStyle == StrokeStyle:DOUBLE);
		Assert:areClose(8.0, decoded:items:get(index: 0):shadowBlur, 0.1);
		Assert:areEqualString('status', decoded:items:get(index: 1):controlKey);
		Assert:isTrue(decoded:items:get(index: 1):controllable);
		Assert:areEqualString('State: ', decoded:items:get(index: 1):prefixText);
		Assert:isTrue(decoded:items:get(index: 1):prefixBold);
		Assert:areEqualString('!', decoded:items:get(index: 1):suffixText);
		Assert:isFalse(decoded:items:get(index: 1):suffixBold);
		Assert:areClose(1.5, decoded:items:get(index: 1):textOutlinePt, 0.1);
		Assert:areClose(2.5, decoded:items:get(index: 1):textShadowBlur, 0.1);
	}

	Function is testCoordinatorCopyPasteDuplicateAndRunToggle(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);

		Assert:isTrue(coord:welcome():isWelcomeVisible():current());
		coord:welcome():newWidget();
		Assert:isFalse(coord:welcome():isWelcomeVisible():current());
		Assert:isTrue(coord:isEditorVisible():current());
		Assert:areEqualString('Spectacular Widgets — My Widget', coord:windowTitle():current());
		coord:inspector():setDocWidgetName(v: 'Clock Card');
		Assert:areEqualString('Spectacular Widgets — Clock Card *', coord:windowTitle():current());
		coord:undo();
		Assert:areEqualString('Spectacular Widgets — My Widget *', coord:windowTitle():current());
		coord:redo();
		Assert:areEqualString('Spectacular Widgets — Clock Card *', coord:windowTitle():current());

		coord:itemList():addSurface();
		coord:itemList():addText();
		coord:itemList():reorderRow(fromIdx: 2, toIdx: 3);
		Assert:areEqualString('Text 2', coord:canvas():currentDoc():items:get(index: 0):name);

		local Float is startX: coord:canvas():currentDoc():items:get(index: 1):placements:get(index: 0):x;
		coord:canvas():nudgeSelected(dirX: 1.0, dirY: 0.0);
		Assert:areClose(startX + 10.0, coord:canvas():currentDoc():items:get(index: 1):placements:get(index: 0):x, 0.1);

		coord:itemList():addSurface();
		Assert:areEqualInt(5, coord:itemList():itemLabels():current():length());

		coord:duplicateSelected();
		Assert:areEqualInt(2, coord:canvas():currentDoc():items:get(index: 2):placements:length());

		coord:copySelected();
		coord:pasteItem();
		Assert:areEqualInt(4, coord:canvas():currentDoc():items:length());

		Assert:areEqualString('Run', coord:runButtonLabel():current());
		coord:toggleRun();
		Assert:areEqualString('Close', coord:runButtonLabel():current());
		Assert:isTrue(runner:active);

		coord:toggleRun();
		Assert:areEqualString('Run', coord:runButtonLabel():current());
		Assert:isFalse(runner:active);
	}

	Function is testCanvasResizeHandles(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:welcome():newWidget();
		coord:itemList():addSurface();

		## Default surface is at (40, 40) size 140x80 => SE corner is (180, 120).
		coord:canvas():beginCanvasDrag(wx: 180.0, wy: 120.0, handleTolPt: 8.0);
		coord:canvas():dragCanvasTo(wx: 220.0, wy: 160.0);
		coord:canvas():endCanvasDrag();
		local WidgetItem is surf: coord:canvas():currentDoc():items:get(index: 0);
		Assert:areClose(180.0, surf:width, 0.5);
		Assert:areClose(120.0, surf:height, 0.5);
	}

	Function is testIsIdentityAndRuntimeTypeCheck(){
		local WidgetDoc is d1: ();
		local WidgetDoc is d2: ();
		Assert:isTrue(d1 is d1);
		Assert:isFalse(d1 is d2);
		local Any is boxed: d1;
		Assert:isTrue(boxed is WidgetDoc);
		Assert:isFalse(boxed is String);
	}

	Function is testLegacyJsonAndGradientVisibility(){
		local String is oldJson: '{"widthPt":360,"heightPt":240,"gridSizePt":12,"snapEnabled":true,'
			. '"showGrid":true,"nextItemId":3,"items":[{"id":1,"kind":"surface","name":"Surface 1",'
			. '"placements":[{"x":20,"y":20}],"width":140,"height":80,"cornerRadius":8,"fillKind":"solid",'
			. '"fillColorArgb":-13615272,"borderColorArgb":-9799528,"borderWidth":1},'
			. '{"id":2,"kind":"text","name":"Text 2","placements":[{"x":56,"y":68}],"text":"Hello",'
			. '"fontSize":16,"textColorArgb":-1,"bold":false,"controllable":true,"controlKey":"text_2"}]}';
		local WidgetDoc is decoded: WidgetJsonCodec():decodeDoc(jsonText: oldJson);
		Assert:areEqualInt(360, decoded:widthPt);
		Assert:areEqualInt(2, decoded:items:length());
		Assert:isTrue(decoded:items:get(index: 0):name == 'Surface 1');
		Assert:areClose(decoded:items:get(index: 0):borderWidth, 1.0, 0.01);
		Assert:isTrue(decoded:items:get(index: 1):text == 'Hello');

		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:newWidget();
		coord:addSurface();
		Assert:isFalse(coord:showGradientProps():current());
		coord:setSurfFillKindIdx(idx: 1);
		Assert:isTrue(coord:showGradientProps():current());
		coord:setSurfFillKindIdx(idx: 0);
		Assert:isFalse(coord:showGradientProps():current());
	}

	Function is testRecentListRemove(){
		local MockWidgetStore is store: ();
		store:recent:add(item: '/tmp/a.json');
		store:recent:add(item: '/tmp/b.json');
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		Assert:isFalse(coord:isRecentEmpty():current());
		Assert:isTrue(coord:recentSlotVisible(index: 0):current());
		Assert:isTrue(coord:recentSlotLabel(index: 0):current() == '/tmp/a.json');
		coord:removeRecentAt(index: 0);
		Assert:isTrue(coord:recentSlotLabel(index: 0):current() == '/tmp/b.json');
		coord:removeRecentAt(index: 0);
		Assert:isTrue(coord:isRecentEmpty():current());
		Assert:isFalse(coord:recentSlotVisible(index: 0):current());
	}

	Function is testCopyPasteName(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:newWidget();
		coord:addSurface();
		coord:setItemName(v: 'Card');
		coord:copySelected();
		coord:pasteItem();
		Assert:isTrue(coord:itemName():current() == 'Card Copy');
	}

	Function is testShiftClickMultiSelect(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:newWidget();
		coord:addSurface();
		coord:setPlacementX(v: 20.0);
		coord:setPlacementY(v: 20.0);
		coord:addSurface();
		coord:setPlacementX(v: 200.0);
		coord:setPlacementY(v: 150.0);

		coord:beginCanvasDrag(wx: 40.0, wy: 40.0, handleTolPt: 8.0, shiftHeld: false);
		Assert:areEqualInt(1, coord:selectedItemIndices():length());
		Assert:areEqualInt(0, coord:selectedItemIndex());

		coord:beginCanvasDrag(wx: 220.0, wy: 170.0, handleTolPt: 8.0, shiftHeld: true);
		Assert:areEqualInt(2, coord:selectedItemIndices():length());
		Assert:areEqualInt(1, coord:selectedItemIndex());

		coord:nudgeSelected(dirX: 1.0, dirY: 0.0);
		Assert:areClose(30.0, coord:currentDoc():items:get(index: 0):placements:get(index: 0):x, 0.01);
		Assert:areClose(210.0, coord:currentDoc():items:get(index: 1):placements:get(index: 0):x, 0.01);

		coord:beginCanvasDrag(wx: 210.0, wy: 170.0, handleTolPt: 8.0, shiftHeld: true);
		Assert:areEqualInt(1, coord:selectedItemIndices():length());
		Assert:areEqualInt(0, coord:selectedItemIndex());
	}

	Function is testLineStyleRoundTrip(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:newWidget();
		coord:addLine();
		coord:setLineStyleIdx(idx: 2);
		Assert:areEqualInt(2, coord:lineStyleIdx():current());
		local String is encoded: WidgetJsonCodec():encodeDoc(doc: coord:currentDoc());
		local WidgetDoc is decoded: WidgetJsonCodec():decodeDoc(jsonText: encoded);
		Assert:isTrue(decoded:items:get(index: 0):lineStyle == StrokeStyle:DOTTED);
	}

	Function is testLineEndpointsDragAndRender(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:newWidget();
		coord:addLine();
		local WidgetItem is line: coord:currentDoc():items:get(index: 0);
		Assert:areClose(40.0, line:placements:get(index: 0):x, 0.01);
		Assert:areClose(150.0, line:placements:get(index: 0):y, 0.01);
		Assert:areClose(160.0, line:endX, 0.01);
		Assert:areClose(150.0, line:endY, 0.01);

		coord:beginCanvasDrag(wx: 160.0, wy: 150.0, handleTolPt: 8.0);
		coord:dragCanvasTo(wx: 200.0, wy: 180.0);
		coord:endCanvasDrag();
		Assert:areClose(40.0, line:placements:get(index: 0):x, 0.01);
		Assert:areClose(200.0, line:endX, 0.01);
		Assert:areClose(180.0, line:endY, 0.01);

		coord:beginCanvasDrag(wx: 120.0, wy: 165.0, handleTolPt: 8.0);
		coord:dragCanvasTo(wx: 130.0, wy: 175.0);
		coord:endCanvasDrag();
		Assert:areClose(50.0, line:placements:get(index: 0):x, 0.01);
		Assert:areClose(210.0, line:endX, 0.01);

		local PixelCanvas is cv: (width: 300, height: 300);
		local DrawContext is ctx: (canvas: cv);
		WidgetRenderer():render(
			ctx: ctx,
			doc: coord:currentDoc(),
			originX: 0.0,
			originY: 0.0,
			scale: 1.0,
			textOverrides: Map(),
			showGuides: true,
			selectedItemIdx: -1,
			selectedPlacementIdx: 0
		);
		Assert:areEqualInt(4294967295, cv:getPixel(x: 130, y: 175));
	}

	Function is testWidgetVariablesLifecycleAndControllerKeys(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:welcome():newWidget();

		# Selecting row 1 opens Widget Variables in the inspector.
		coord:itemList():selectRow(idx: 1);
		Assert:isFalse(coord:inspector():showWidgetProps():current());
		Assert:isTrue(coord:inspector():showWidgetVars():current());

		# Add unique variable keys via both button & Enter submit; duplicates & blanks are ignored.
		coord:inspector():setNewVarKey(v: 'unit');
		coord:inspector():addVariable();
		coord:inspector():setNewVarKey(v: 'unit');
		coord:inspector():addVariable();
		coord:inspector():setNewVarKey(v: '  ');
		coord:inspector():addVariable();
		coord:inspector():submitNewVarKey(v: 'currency');
		Assert:areEqualInt(2, coord:canvas():currentDoc():variables:length());
		Assert:isTrue(coord:inspector():showVarDropdowns():current());
		Assert:areEqualInt(3, coord:inspector():varDropdownOptions():current():length());

		# Bind controllable Text item prefix/suffix to variables; controlKey cannot collide with variables.
		coord:itemList():addText();
		coord:inspector():setTextControllable(v: true);
		coord:inspector():setTextControlKey(v: 'currency');
		Assert:areEqualString('text_1', coord:canvas():currentDoc():items:get(index: 0):controlKey);
		Assert:areEqualString('text_1', coord:inspector():textControlKey():current());
		coord:inspector():setTextPrefix(v: '$');
		coord:inspector():setTextPrefixVarIdx(idx: 2);
		coord:inspector():setTextSuffixVarIdx(idx: 1);
		local WidgetItem is txt: coord:canvas():currentDoc():items:get(index: 0);
		Assert:areEqualString('currency', txt:prefixVarKey);
		Assert:areEqualString('unit', txt:suffixVarKey);

		# JSON round-trip preserves variables and item var keys.
		local String is encoded: WidgetJsonCodec():encodeDoc(doc: coord:canvas():currentDoc());
		local WidgetDoc is decoded: WidgetJsonCodec():decodeDoc(jsonText: encoded);
		Assert:areEqualInt(2, decoded:variables:length());
		Assert:areEqualString('currency', decoded:items:get(index: 0):prefixVarKey);
		Assert:areEqualString('unit', decoded:items:get(index: 0):suffixVarKey);

		# Controller presents both controllable text keys and widget variable keys.
		local RunnerControllerCoordinator is ctrl: (doc: decoded);
		Assert:isTrue(ctrl:controlKeys():contains(search: 'text_1'));
		Assert:isTrue(ctrl:controlKeys():contains(search: 'currency'));
		Assert:isTrue(ctrl:controlKeys():contains(search: 'unit'));

		# Renderer uses variable override when non-empty and falls back to default prefixText when cleared.
		local PixelCanvas is cv: (width: 240, height: 120);
		local DrawContext is ctx: (canvas: cv);
		local WidgetRenderer is renderer: ();
		local Map of String is ov: Map();
		ov['currency']: '';
		renderer:render(
			ctx: ctx,
			doc: decoded,
			originX: 0.0,
			originY: 0.0,
			scale: 1.0,
			textOverrides: ov,
			showGuides: false,
			selectedItemIdx: -1,
			selectedPlacementIdx: 0
		);
		ov['currency']: 'EUR ';
		renderer:render(
			ctx: ctx,
			doc: decoded,
			originX: 0.0,
			originY: 0.0,
			scale: 1.0,
			textOverrides: ov,
			showGuides: false,
			selectedItemIdx: -1,
			selectedPlacementIdx: 0
		);
		ov['currency']: '';

		# Removing a variable immediately clears Prefix/Suffix var bindings; undo restores both.
		coord:itemList():selectRow(idx: 1);
		coord:inspector():selectVariableRow(idx: 1);
		coord:inspector():removeSelectedVariable();
		Assert:areEqualInt(1, coord:canvas():currentDoc():variables:length());
		Assert:areEqualString('', coord:canvas():currentDoc():items:get(index: 0):prefixVarKey);
		Assert:areEqualString('unit', coord:canvas():currentDoc():items:get(index: 0):suffixVarKey);
		coord:undo();
		Assert:areEqualInt(2, coord:canvas():currentDoc():variables:length());
		Assert:areEqualString('currency', coord:canvas():currentDoc():items:get(index: 0):prefixVarKey);
	}

	Function is testDuplicateLineCreatesIndependentEndpoints(){
		local MockWidgetStore is store: ();
		local MockRunnerHost is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		coord:welcome():newWidget();
		coord:itemList():addLine();
		local WidgetItem is orig: coord:canvas():currentDoc():items:get(index: 0);
		local Float is origEndX: orig:endX;
		local Float is origEndY: orig:endY;

		coord:duplicateSelected();
		Assert:areEqualInt(1, coord:canvas():currentDoc():items:length());
		Assert:areEqualInt(2, orig:placements:length());
		local ItemPlacement is p0: orig:placements:get(index: 0);
		local ItemPlacement is p1: orig:placements:get(index: 1);
		Assert:isTrue(orig:lineEndXFor(p: p1) > origEndX);
		Assert:isTrue(orig:lineEndYFor(p: p1) > origEndY);
		Assert:areClose(origEndX, orig:lineEndXFor(p: p0), 0.01);
		Assert:areClose(origEndY, orig:lineEndYFor(p: p0), 0.01);

		# Moving duplicated placement 1's start or end does not move placement 0's start or end.
		coord:canvas():nudgeSelected(dirX: 1.0, dirY: 0.0);
		Assert:areClose(origEndX, orig:lineEndXFor(p: p0), 0.01);
		Assert:isTrue(orig:lineEndXFor(p: p1) > origEndX + 12.0);
		local Float is p1EndBeforeX: orig:lineEndXFor(p: p1);
		local Float is p1EndBeforeY: orig:lineEndYFor(p: p1);
		coord:canvas():beginCanvasDrag(wx: p1EndBeforeX, wy: p1EndBeforeY, handleTolPt: 8.0);
		coord:canvas():dragCanvasTo(wx: p1EndBeforeX + 40.0, wy: p1EndBeforeY + 25.0);
		coord:canvas():endCanvasDrag();
		Assert:areClose(origEndX, orig:lineEndXFor(p: p0), 0.01);
		Assert:areClose(origEndY, orig:lineEndYFor(p: p0), 0.01);
		Assert:areClose(p1EndBeforeX + 40.0, orig:lineEndXFor(p: p1), 12.0);
		Assert:areClose(p1EndBeforeY + 25.0, orig:lineEndYFor(p: p1), 12.0);

		# Surface corner-radius dot handle on top-right edge adjusts cornerRadius.
		coord:itemList():addSurface();
		local WidgetItem is surf: coord:canvas():currentDoc():items:get(index: 1);
		local ItemPlacement is sp0: surf:placements:get(index: 0);
		local Float is rHandleX: sp0:x + surf:width;
		local Float is rHandleY: sp0:y + surf:cornerRadius;
		coord:canvas():beginCanvasDrag(wx: rHandleX, wy: rHandleY, handleTolPt: 8.0);
		coord:canvas():dragCanvasTo(wx: rHandleX, wy: sp0:y + 22.0);
		coord:canvas():endCanvasDrag();
		Assert:areClose(22.0, surf:cornerRadius, 0.5);
	}

	Function is testRunnerControllerEditableTextFields(){
		local WidgetDoc is doc: ();
		local Int is t0: doc:addText();
		doc:items:get(index: t0):controllable: true;
		doc:items:get(index: t0):controlKey: 'title';
		doc:items:get(index: t0):text: 'Hi';
		local Int is t1: doc:addText();
		doc:items:get(index: t1):controllable: true;
		doc:items:get(index: t1):controlKey: 'subtitle';
		doc:items:get(index: t1):text: 'Sub';
		doc:variables:add(item: 'unit');

		local Map of String is seen: Map();
		local RunnerControllerCoordinator is ctrl: (
			doc: doc,
			onTextChanged: local Function(String is k, String is v){
				seen:set(key: k, value: v);
			}
		);
		local RunnerControllerScrap is scrap: (coord: ctrl);
		scrap:measure(c: Constraints(minW: 340, maxW: 340, minH: 0, maxH: 400));
		scrap:arrange(bounds: Rect(x: 0, y: 0, width: 340, height: 320));

		local Array of Node is fields: FocusNav:shared:collectSorted(root: scrap);
		Assert:areEqualInt(3, fields:length());

		local Node is f0: fields:get(index: 0);
		local Rect is b0: f0:getBounds();
		Assert:isTrue(b0:width > 40 && b0:height > 10);
		local Int is cx0: b0:x + b0:width - 2;
		local Int is cy0: b0:y + b0:height / 2;
		FocusNav:shared:syncClick(root: scrap, x: cx0, y: cy0);
		scrap:onEvent(ev: InputEvent:PointerButton(button: MouseButton:LEFT:value(), pressed: true, x: cx0, y: cy0));
		scrap:onEvent(ev: InputEvent:PointerButton(button: MouseButton:LEFT:value(), pressed: false, x: cx0, y: cy0));
		Assert:isTrue(f0:isFocused());

		scrap:onEvent(ev: InputEvent:TextChar(codepoint: 33, mods: 0));
		scrap:onEvent(ev: InputEvent:TextChar(codepoint: 63, mods: 0));
		Assert:isTrue(f0:isFocused());
		Assert:areEqualString('Hi!?', ctrl:valueForKey(key: 'title'));
		Assert:areEqualString('Hi!?', seen:get(key: 'title', default: ''));

		local Node is f2: fields:get(index: 2);
		local Rect is b2: f2:getBounds();
		local Int is cx2: b2:x + b2:width / 2;
		local Int is cy2: b2:y + b2:height / 2;
		FocusNav:shared:syncClick(root: scrap, x: cx2, y: cy2);
		scrap:onEvent(ev: InputEvent:PointerButton(button: MouseButton:LEFT:value(), pressed: true, x: cx2, y: cy2));
		scrap:onEvent(ev: InputEvent:PointerButton(button: MouseButton:LEFT:value(), pressed: false, x: cx2, y: cy2));
		scrap:onEvent(ev: InputEvent:TextChar(codepoint: 109, mods: 0));
		Assert:areEqualString('m', ctrl:valueForKey(key: 'unit'));
		Assert:areEqualString('m', seen:get(key: 'unit', default: ''));

		# Syncing doc with unchanged keys preserves existing TextInput focus and values.
		ctrl:syncDoc(nextDoc: doc);
		Assert:isTrue(f2:isFocused());
		Assert:areEqualString('Hi!?', ctrl:valueForKey(key: 'title'));
		scrap:dispose();
	}
}

Class of IWidgetFileStore, IRecentStore is MockWidgetStore{
	replace [String] is namespace: ['specwidgets', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['specwidgets', 'model', WidgetDoc],
		['specwidgets', 'coordinator', 'interfaces', [IRecentStore, IWidgetFileStore]]
	];

	Map of WidgetDoc is savedDocs: ();
	Array of String is recent: Array();

	replace Function of WidgetDoc is readDoc(String is path){
		return savedDocs:get(key: path, default: WidgetDoc());
	}

	replace Function of Boolean is writeDoc(String is path, WidgetDoc is doc){
		savedDocs:set(key: path, value: doc);
		return true;
	}

	replace Function of Array of String is loadRecent(){
		return recent;
	}

	replace Function is saveRecent(Array of String is paths){
		recent: paths;
	}
}

Class of IRunnerHost is MockRunnerHost{
	replace [String] is namespace: ['specwidgets', 'tests'];

	merge [[String]] is using: [
		['specwidgets', 'model', WidgetDoc],
		['specwidgets', 'coordinator', 'interfaces', IRunnerHost]
	];

	Boolean is active: false;
	Int is syncCount: 0;

	replace Function of Boolean is startRun(WidgetDoc is doc){
		active: true;
		return true;
	}

	replace Function is syncDoc(WidgetDoc is doc){
		syncCount: syncCount + 1;
	}

	replace Function is stopRun(){
		active: false;
	}

	replace Function of Boolean is isRunActive(){
		return active;
	}
}
