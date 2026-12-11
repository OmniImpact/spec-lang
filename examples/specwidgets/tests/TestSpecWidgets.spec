#! specunit: suite
#! Headless CIMV unit tests for [WidgetDoc], [WidgetJsonCodec], and [SpecWidgetsCoordinator].

Class of SpecUnitTest is TestSpecWidgets{
	replace [String] is namespace: ['specwidgets', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'fabric', [DrawContext, PixelCanvas, StrokeStyle]],
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['specwidgets', 'model', [SurfaceFillKind, WidgetDoc, WidgetItem, WidgetJsonCodec]],
		['specwidgets', 'util', WidgetRenderer],
		['specwidgets', 'coordinator', SpecWidgetsCoordinator]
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
		coord:itemList():reorderRow(fromIdx: 1, toIdx: 2);
		Assert:areEqualString('Text 2', coord:canvas():currentDoc():items:get(index: 0):name);

		local Float is startX: coord:canvas():currentDoc():items:get(index: 0):placements:get(index: 0):x;
		coord:canvas():nudgeSelected(dirX: 1.0, dirY: 0.0);
		Assert:areClose(startX + 10.0, coord:canvas():currentDoc():items:get(index: 0):placements:get(index: 0):x, 0.1);

		coord:itemList():addSurface();
		Assert:areEqualInt(2, coord:itemList():itemLabels():current():length());

		coord:duplicateSelected();
		Assert:areEqualInt(2, coord:canvas():currentDoc():items:get(index: 0):placements:length());

		coord:copySelected();
		coord:pasteItem();
		Assert:areEqualInt(2, coord:canvas():currentDoc():items:length());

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

	Function is testIsIdentityAndRejectsTypeOperand(){
		local WidgetDoc is d1: ();
		local WidgetDoc is d2: ();
		Assert:isTrue(d1 is d1);
		Assert:isFalse(d1 is d2);
		Assert:compilerRejects(
			source: "Class is BadIsCheck {\n\tFunction is run() {\n\t\tlocal Any is x: 'hi';\n\t\tlocal Boolean is b: x is String;\n\t}\n}",
			expect: "Operator 'is' requires two value operands"
		);
	}

	Function is testLegacyJsonAndGradientVisibility(){
		local String is oldJson: '{"widthPt":360,"heightPt":240,"gridSizePt":12,"snapEnabled":true,"showGrid":true,"nextItemId":3,"items":[{"id":1,"kind":"surface","name":"Surface 1","placements":[{"x":20,"y":20}],"width":140,"height":80,"cornerRadius":8,"fillKind":"solid","fillColorArgb":-13615272,"borderColorArgb":-9799528,"borderWidth":1},{"id":2,"kind":"text","name":"Text 2","placements":[{"x":56,"y":68}],"text":"Hello","fontSize":16,"textColorArgb":-1,"bold":false,"controllable":true,"controlKey":"text_2"}]}';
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
		Assert:areEqualInt(-1, cv:getPixel(x: 130, y: 175));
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
