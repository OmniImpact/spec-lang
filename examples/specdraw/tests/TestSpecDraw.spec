#! specunit: suite
#! Unit tests for SpecDraw CIMV coordinator, recent-file invalidation/removal, tab management, and JSON codec.

Class of SpecUnitTest is TestSpecDraw{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', SpecError],
		['base', 'signal', SignalBag],
		['base', 'sys', [as File(), as Mem(), as Time(), as Uri()]],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['base', 'struct', Array],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [Color, DrawContext, GradientFill, GradientKind, GradientSpread, GradientStop, PixelCanvas, ThemePreset]],
		['base', 'fabric', 'svg', [SvgBitmap, SvgRenderer]],
		['base', 'media', MediaImageCache],
		['base', 'suit', [InputEvent, SuitCanvas]],
		['base', 'suit', 'layout', [Constraints, Rect, Size]],
		['specdraw', 'model', [
			CanvasKey, ColorPalette, DocUnit, DrawDoc, DrawJsonCodec, DrawLayer, DrawMenuItem,
			DrawMenuItemKind, DrawShape, DrawSvgCodec, FillKind, LayerTreeItem,
			ShapeKind, ShapeNode, SwatchTarget
		]],
		['specdraw', 'view', [DrawCanvasScrap, PaletteEditorPopover, PaletteView]],
		['specdraw', 'coordinator', SpecDrawCoordinator],
		['specdraw', 'tests', FakeDrawStore]
	];

	replace [Str] is testGroup: ['examples', 'specdraw'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testWelcomeStartupAndNewDrawingTabs(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);

		# Welcome dialog starts open over the main window
		Assert:isTrue(coord:welcome():isOpen():current());
		Assert:isTrue(coord:welcome():isRecentEmpty():current());
		Assert:areEqualInt(0, coord:tabTitles():current():length());

		# New Drawing creates a tab and closes the Welcome dialog
		coord:newDrawing();
		Assert:isFalse(coord:welcome():isOpen():current());
		Assert:areEqualInt(1, coord:tabTitles():current():length());
		Assert:areEqualString('Untitled 1', coord:tabTitles():current()[0]);
		Assert:areEqualString('Untitled 1', coord:activeDocTitle():current());

		# Second tab + selectTab + closeTab
		coord:newDrawing();
		Assert:areEqualInt(2, coord:tabTitles():current():length());
		Assert:areEqualInt(1, coord:activeTabIndex():current());
		coord:selectTab(index: 0);
		Assert:areEqualInt(0, coord:activeTabIndex():current());
		Assert:areEqualString('Untitled 1', coord:activeDocTitle():current());

		coord:closeTab(index: 0);
		Assert:areEqualInt(1, coord:tabTitles():current():length());
		Assert:areEqualString('Untitled 2', coord:activeDocTitle():current());
	}

	Function is testRecentFileInvalidationAndRemoval(){
		local FakeDrawStore is store: ();
		store:files:set(key: '/tmp/a.sdraw', value: DrawDoc(title: 'Alpha', filePath: '/tmp/a.sdraw'));
		store:files:set(key: '/tmp/b.sdraw', value: DrawDoc(title: 'Beta', filePath: '/tmp/b.sdraw'));
		store:recent:add(item: '/tmp/a.sdraw');
		store:recent:add(item: '/tmp/missing.sdraw');
		store:recent:add(item: '/tmp/b.sdraw');

		# Startup loadRecent prunes missing file immediately
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		Assert:isFalse(coord:welcome():isRecentEmpty():current());
		Assert:isTrue(coord:welcome():recentSlotVisible(index: 0):current());
		Assert:areEqualString('/tmp/a.sdraw', coord:welcome():recentSlotLabel(index: 0):current());
		Assert:isTrue(coord:welcome():recentSlotVisible(index: 1):current());
		Assert:areEqualString('/tmp/b.sdraw', coord:welcome():recentSlotLabel(index: 1):current());
		Assert:isFalse(coord:welcome():recentSlotVisible(index: 2):current());

		# Explicit removal via X button
		coord:welcome():removeRecentAt(index: 0);
		Assert:areEqualString('/tmp/b.sdraw', coord:welcome():recentSlotLabel(index: 0):current());
		Assert:isFalse(coord:welcome():recentSlotVisible(index: 1):current());

		# File deleted after startup is invalidated and pruned on click
		store:files:remove(key: '/tmp/b.sdraw');
		coord:welcome():openRecentAt(index: 0);
		Assert:isTrue(coord:welcome():isRecentEmpty():current());
		Assert:isTrue(coord:welcome():isOpen():current());
		Assert:areEqualInt(0, coord:tabTitles():current():length());
	}

	Function is testJsonCodecRoundtrip(){
		local DrawJsonCodec is codec: ();
		local DrawDoc is orig: (title: 'Logo', width: 1024, height: 768);
		orig:addShape(kind: ShapeKind:RECTANGLE, x: 10, y: 20, w: 100, h: 50);
		orig:addShape(kind: ShapeKind:CIRCLE, x: 200, y: 120, w: 60, h: 60);
		local String is raw: codec:encodeDoc(doc: orig);
		local DrawDoc is decoded: codec:decodeDoc(jsonText: raw, fallbackTitle: 'Fallback', filePath: '/tmp/logo.sdraw');
		Assert:areEqualString('Logo', decoded:title);
		Assert:areEqualInt(1024, decoded:width);
		Assert:areEqualInt(768, decoded:height);
		Assert:areEqualString('/tmp/logo.sdraw', decoded:filePath);
		Assert:areEqualInt(2, decoded:activeLayer():shapes:length());
		Assert:isTrue(decoded:activeLayer():shapes:get(index: 0):kind == ShapeKind:RECTANGLE);
		Assert:isTrue(decoded:activeLayer():shapes:get(index: 1):kind == ShapeKind:CIRCLE);
		Assert:areEqualInt(200, decoded:activeLayer():shapes:get(index: 1):x);

		local String is recJson: codec:encodeRecent(paths: Array(['/tmp/1.sdraw', '/tmp/2.sdraw']));
		local Array of String is rec: codec:decodeRecent(jsonText: recJson);
		Assert:areEqualInt(2, rec:length());
		Assert:areEqualString('/tmp/1.sdraw', rec:get(index: 0));
		Assert:areEqualString('/tmp/2.sdraw', rec:get(index: 1));
	}

	Function is testToolboxDrawMoveResizeAndDelete(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();

		# Default tool is Select
		Assert:isTrue(coord:toolbox():isSelectActive():current());
		Assert:isFalse(coord:toolbox():isRectangleActive():current());
		Assert:isFalse(coord:toolbox():isCircleActive():current());

		# Draw a rectangle via reverse drag (150,120 -> 50,40)
		coord:toolbox():chooseRectangle();
		Assert:isTrue(coord:toolbox():isRectangleActive():current());
		coord:canvas():onPointerDown(docX: 150, docY: 120);
		Assert:isTrue(coord:canvas():hasDraftShape());
		coord:canvas():onPointerMove(docX: 50, docY: 40);
		Assert:areEqualInt(50, coord:canvas():draftShape():x);
		Assert:areEqualInt(40, coord:canvas():draftShape():y);
		Assert:areEqualInt(100, coord:canvas():draftShape():w);
		Assert:areEqualInt(80, coord:canvas():draftShape():h);
		coord:canvas():onPointerUp(docX: 50, docY: 40);
		Assert:isFalse(coord:canvas():hasDraftShape());
		Assert:areEqualInt(1, coord:canvas():currentDoc():activeLayer():shapes:length());
		local Int is rectId: coord:canvas():selectedShapeId();
		Assert:isTrue(rectId > 0);

		# Draw a circle
		coord:toolbox():chooseCircle();
		Assert:isTrue(coord:toolbox():isCircleActive():current());
		coord:canvas():onPointerDown(docX: 200, docY: 200);
		coord:canvas():onPointerMove(docX: 280, docY: 260);
		coord:canvas():onPointerUp(docX: 280, docY: 260);
		Assert:areEqualInt(2, coord:canvas():currentDoc():activeLayer():shapes:length());
		local Int is circleId: coord:canvas():selectedShapeId();
		Assert:isTrue(circleId != rectId);

		# Switch to Select, move circle by (+20, +10)
		coord:toolbox():chooseSelect();
		coord:canvas():onPointerDown(docX: 240, docY: 230);
		Assert:areEqualInt(circleId, coord:canvas():selectedShapeId());
		coord:canvas():onPointerMove(docX: 260, docY: 240);
		coord:canvas():onPointerUp(docX: 260, docY: 240);
		local DrawShape is moved: coord:canvas():currentDoc():findShapeById(shapeId: circleId);
		Assert:areEqualInt(220, moved:x);
		Assert:areEqualInt(210, moved:y);

		# Resize circle via SE corner handle (220+80=300, 210+60=270) by (+30, +40)
		coord:canvas():onPointerDown(docX: 300, docY: 270);
		coord:canvas():onPointerMove(docX: 330, docY: 310);
		coord:canvas():onPointerUp(docX: 330, docY: 310);
		Assert:areEqualInt(110, moved:w);
		Assert:areEqualInt(100, moved:h);

		# Draw a triangle polygon (100,100)-(200,100)-(150,200) and resize SE handle (200,200) -> (300,300)
		local Int is polyId: coord:canvas():currentDoc():addNodeShape(
			kind: ShapeKind:POLYGON,
			nodes: Array([
				ShapeNode(x: 100.0, y: 100.0),
				ShapeNode(x: 200.0, y: 100.0),
				ShapeNode(x: 150.0, y: 200.0)
			]),
			closed: true
		);
		coord:canvas():onPointerDown(docX: 150, docY: 130);
		coord:canvas():onPointerUp(docX: 150, docY: 130);
		Assert:areEqualInt(polyId, coord:canvas():selectedShapeId());
		coord:canvas():onPointerDown(docX: 200, docY: 200);
		coord:canvas():onPointerMove(docX: 300, docY: 300);
		coord:canvas():onPointerUp(docX: 300, docY: 300);
		local DrawShape is resizedPoly: coord:canvas():currentDoc():findShapeById(shapeId: polyId);
		Assert:areEqualInt(200, resizedPoly:w);
		Assert:areEqualInt(200, resizedPoly:h);
		Assert:areEqualInt(300, (resizedPoly:nodes:get(index: 1):x + 0.5) as Int);
		Assert:areEqualInt(300, (resizedPoly:nodes:get(index: 2):y + 0.5) as Int);
		coord:canvas():deleteSelected();
		coord:canvas():onPointerDown(docX: 250, docY: 250);
		coord:canvas():onPointerUp(docX: 250, docY: 250);

		# Delete selected circle
		coord:canvas():deleteSelected();
		Assert:areEqualInt(1, coord:canvas():currentDoc():activeLayer():shapes:length());
		Assert:areEqualInt(-1, coord:canvas():selectedShapeId());
	}

	Function is testMenuBarAndThemeSwitching(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);

		local Array of DrawMenuItem is menus: coord:topMenuBarMenus();
		Assert:areEqualInt(5, menus:length());
		Assert:areEqualString('File', menus:get(index: 0):label);
		Assert:areEqualString('Edit', menus:get(index: 1):label);
		Assert:areEqualString('View', menus:get(index: 2):label);
		Assert:areEqualString('Document', menus:get(index: 3):label);
		Assert:areEqualString('Help', menus:get(index: 4):label);
		Assert:areEqualInt(6, menus:get(index: 1):children:length());
		Assert:areEqualString('Undo', menus:get(index: 1):children:get(index: 0):label);
		Assert:areEqualString('Redo', menus:get(index: 1):children:get(index: 1):label);
		Assert:areEqualString('Cut', menus:get(index: 1):children:get(index: 3):label);
		Assert:areEqualString('Copy', menus:get(index: 1):children:get(index: 4):label);
		Assert:areEqualString('Paste', menus:get(index: 1):children:get(index: 5):label);
		Assert:areEqualInt(2, menus:get(index: 2):children:length());
		local DrawMenuItem is themeSub: menus:get(index: 2):children:get(index: 0);
		Assert:areEqualString('Theme', themeSub:label);
		Assert:areEqualInt(2, themeSub:children:length());
		local DrawMenuItem is qualSub: menus:get(index: 2):children:get(index: 1);
		Assert:areEqualString('Quality', qualSub:label);
		Assert:areEqualInt(3, qualSub:children:length());
		Assert:isTrue(coord:canvas():renderQuality() == RenderQuality:MEDIUM);
		local Function() is pickLow: qualSub:children:get(index: 0):onSelect;
		pickLow();
		Assert:isTrue(coord:canvas():renderQuality() == RenderQuality:LOW);
		local Function() is pickMed: qualSub:children:get(index: 1):onSelect;
		pickMed();
		Assert:isTrue(coord:canvas():renderQuality() == RenderQuality:MEDIUM);
		local Function() is pickHigh: qualSub:children:get(index: 2):onSelect;
		pickHigh();
		Assert:isTrue(coord:canvas():renderQuality() == RenderQuality:HIGH);
		Assert:areEqualInt(1, menus:get(index: 3):children:length());
		Assert:areEqualString('Page', menus:get(index: 3):children:get(index: 0):label);

		Assert:isTrue(coord:themePreset():current() == ThemePreset:DARK);
		local Function() is pickLight: themeSub:children:get(index: 0):onSelect;
		pickLight();
		Assert:isTrue(coord:themePreset():current() == ThemePreset:LIGHT);
		local Function() is pickDark: themeSub:children:get(index: 1):onSelect;
		pickDark();
		Assert:isTrue(coord:themePreset():current() == ThemePreset:DARK);
	}

	Function is testPagePropertiesPaletteAndZoom(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();

		# Document properties are visible when nothing is selected
		Assert:isTrue(coord:properties():isPageVisible():current());
		Assert:isFalse(coord:properties():isEmptyVisible():current());

		local DrawMenuItem is pageEntry: coord:topMenuBarMenus():get(index: 3):children:get(index: 0);
		local Function() is openPage: pageEntry:onSelect;
		openPage();
		Assert:isTrue(coord:properties():isPageVisible():current());
		Assert:isFalse(coord:properties():isEmptyVisible():current());

		# Update size, unit, and background via swatch drop payload
		coord:properties():setPageWidth(width: 1280.0);
		coord:properties():setPageHeight(height: 720.0);
		coord:properties():setPageUnitIndex(index: 1);
		Assert:areEqualString('1280 x 720 pt', coord:docSummaryText():current());
		Assert:isTrue(coord:canvas():currentDoc():unit == DocUnit:POINTS);

		local Array of Int is colors: coord:palette():activeColors();
		Assert:areEqualInt(257, colors:length());
		Assert:areEqualInt(0, colors:get(index: 0));

		local String is transPayload: ColorPalette:encodePayload(argb: 0);
		coord:properties():dropPageBackgroundColor(payload: transPayload);
		Assert:areEqualInt(0, coord:properties():pageBackgroundColor():current());
		Assert:areEqualInt(0, coord:canvas():currentDoc():backgroundColor);

		local String is redPayload: ColorPalette:encodePayload(argb: 0xFFFF0000);
		coord:properties():dropPageBackgroundColor(payload: redPayload);
		Assert:areEqualInt(0xFFFF0000, coord:properties():pageBackgroundColor():current());

		# Arming swatch target then clicking a palette swatch assigns and disarms
		local String is bluePayload: ColorPalette:encodePayload(argb: 0xFF0000FF);
		coord:properties():armSwatchTarget(target: SwatchTarget:PAGE_BG);
		Assert:isTrue(coord:properties():isSwatchTargetArmed(target: SwatchTarget:PAGE_BG):current());
		coord:palette():pickPaletteColor(payload: bluePayload);
		Assert:isFalse(coord:properties():isSwatchTargetArmed(target: SwatchTarget:PAGE_BG):current());
		Assert:areEqualInt(0xFF0000FF, coord:properties():pageBackgroundColor():current());

		# Zoom-to-fit & dynamic limits around document/viewport size (2x max zoom)
		coord:canvas():setViewportSize(width: 864, height: 664);
		coord:properties():setPageWidth(width: 800.0);
		coord:properties():setPageHeight(height: 600.0);
		coord:zoomToFit();
		local Float is fit100: coord:zoomPercent():current();
		Assert:isTrue(fit100 > 99.0 && fit100 < 101.0);
		local Float is min1: coord:zoomMinPercent():current();
		local Float is max1: coord:zoomMaxPercent():current();
		local Float is frac1: (fit100 - min1) / (max1 - min1);
		Assert:isTrue(frac1 > 0.13 && frac1 < 0.19);

		# Changing document size to 1600x1200 halves fit (~50%) and recalculates limits
		coord:properties():setPageWidth(width: 1600.0);
		coord:properties():setPageHeight(height: 1200.0);
		coord:zoomToFit();
		local Float is fit50: coord:zoomPercent():current();
		Assert:isTrue(fit50 > 49.0 && fit50 < 51.0);
		local Float is min2: coord:zoomMinPercent():current();
		local Float is max2: coord:zoomMaxPercent():current();
		local Float is frac2: (fit50 - min2) / (max2 - min2);
		Assert:isTrue(frac2 > 0.13 && frac2 < 0.19);

		# Manual zoomPercent clamping against dynamic bounds
		coord:setZoomPercent(percent: 1.0);
		Assert:isTrue(coord:zoomPercent():current() >= min2 - 0.1 && coord:zoomPercent():current() <= min2 + 0.1);

		# Touch tool pan and Ctrl+Scroll zoom
		coord:toolbox():chooseTouch();
		Assert:isTrue(coord:toolbox():isTouchActive():current());
		coord:canvas():onPointerDown(docX: 100, docY: 100);
		Assert:isTrue(coord:canvas():onPanDelta(dx: 45, dy: -20));
		coord:canvas():onPointerUp(docX: 145, docY: 80);
		Assert:areEqualInt(45, coord:canvas():panX());
		Assert:areEqualInt(-20, coord:canvas():panY());

		local Float is beforeScroll: coord:zoomPercent():current();
		coord:canvas():onCtrlScroll(delta: -1);
		Assert:isTrue(coord:zoomPercent():current() > beforeScroll);
		coord:zoomToFit();
		Assert:areEqualInt(0, coord:canvas():panX());
		Assert:areEqualInt(0, coord:canvas():panY());

		# Pinch zoom (touchpad & touchscreen) scales from gesture start
		local Float is pinchBase: coord:zoomPercent():current();
		Assert:isTrue(coord:canvas():onPinch(phase: 0, scalePermille: 1000, dx: 0, dy: 0));
		Assert:isTrue(coord:canvas():onPinch(phase: 1, scalePermille: 1500, dx: 10, dy: -5));
		Assert:isTrue(coord:zoomPercent():current() > pinchBase);
		Assert:areEqualInt(10, coord:canvas():panX());
		Assert:areEqualInt(-5, coord:canvas():panY());
		Assert:isTrue(coord:canvas():onPinch(phase: 2, scalePermille: 1000, dx: 0, dy: 0));

		# Small scrollbar-toggle viewport delta (<=20px) does not jitter zoomMin/zoomMax
		local Float is minBefore: coord:zoomMinPercent():current();
		coord:canvas():setViewportSize(width: 850, height: 650);
		Assert:isTrue(coord:zoomMinPercent():current() == minBefore);
	}

	Function is testViewMenuRadioButtons(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		local Array of DrawMenuItem is menus: coord:topMenuBarMenus();
		local DrawMenuItem is viewMenu: menus:get(index: 2);
		local DrawMenuItem is themeMenu: viewMenu:children:get(index: 0);
		local DrawMenuItem is qualityMenu: viewMenu:children:get(index: 1);

		local DrawMenuItem is lightItem: themeMenu:children:get(index: 0);
		local DrawMenuItem is darkItem: themeMenu:children:get(index: 1);
		Assert:isTrue(lightItem:kind == DrawMenuItemKind:RADIO);
		Assert:isTrue(darkItem:kind == DrawMenuItemKind:RADIO);
		Assert:isFalse(lightItem:checked);
		Assert:isTrue(darkItem:checked);

		local DrawMenuItem is lowItem: qualityMenu:children:get(index: 0);
		local DrawMenuItem is medItem: qualityMenu:children:get(index: 1);
		local DrawMenuItem is highItem: qualityMenu:children:get(index: 2);
		Assert:isTrue(lowItem:kind == DrawMenuItemKind:RADIO);
		Assert:isTrue(medItem:kind == DrawMenuItemKind:RADIO);
		Assert:isTrue(highItem:kind == DrawMenuItemKind:RADIO);
		Assert:isFalse(lowItem:checked);
		Assert:isTrue(medItem:checked);
		Assert:isFalse(highItem:checked);
	}

	Function is testShapePropertiesAndLayersTree(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is s1: doc:addShape(kind: ShapeKind:RECTANGLE, x: 10, y: 10, w: 40, h: 30);
		local Int is s2: doc:addShape(kind: ShapeKind:CIRCLE, x: 70, y: 20, w: 30, h: 30);

		# Layers tree reflects layers and shapes in top-to-bottom z-order
		local Array of LayerTreeItem is roots: coord:layers():layerTreeRoots();
		Assert:areEqualInt(1, roots:length());
		local LayerTreeItem is layerNode: roots:get(index: 0);
		Assert:areEqualInt(2, layerNode:children:length());
		Assert:areEqualString("shape:{{s2}}", layerNode:children:get(index: 0):id);
		Assert:areEqualString("Circle #{{s2}}", layerNode:children:get(index: 0):label);
		Assert:areEqualString("shape:{{s1}}", layerNode:children:get(index: 1):id);
		Assert:areEqualString("Rectangle #{{s1}}", layerNode:children:get(index: 1):label);

		# Selecting a shape in the tree selects it on canvas and shows Shape properties
		coord:layers():selectTreeNode(id: "shape:{{s2}}");
		Assert:areEqualInt(s2, coord:canvas():selectedShapeId());
		Assert:areEqualString("shape:{{s2}}", coord:layers():selectedTreeNodeId());
		Assert:isTrue(coord:properties():isShapeVisible():current());
		Assert:isFalse(coord:properties():isPageVisible():current());

		# Updating border thickness, border color, and fill color updates the selected shape
		coord:properties():setShapeBorderWidth(width: 6.0);
		coord:properties():dropShapeBorderColor(payload: ColorPalette:encodePayload(argb: 0xFFFF0000));
		coord:properties():dropShapeFillColor(payload: ColorPalette:encodePayload(argb: 0xFF00FF00));
		local DrawShape is updated: doc:findShapeById(shapeId: s2);
		Assert:areEqualInt(6, updated:strokeWidth);
		Assert:areEqualInt(0xFFFF0000, updated:strokeColor);
		Assert:areEqualInt(0xFF00FF00, updated:fillColor);
	}

	Function is testPolygonCurveManipulateGradientsAndRadius(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();

		# 1. Polygon tool: 3 clicks + click near start closes polygon
		coord:toolbox():choosePolygon();
		Assert:isTrue(coord:toolbox():isPolygonActive():current());
		coord:canvas():onPointerDown(docX: 100, docY: 100);
		coord:canvas():onPointerUp(docX: 100, docY: 100);
		coord:canvas():onPointerDown(docX: 180, docY: 100);
		coord:canvas():onPointerUp(docX: 180, docY: 100);
		coord:canvas():onPointerDown(docX: 140, docY: 180);
		coord:canvas():onPointerUp(docX: 140, docY: 180);
		coord:canvas():onPointerDown(docX: 102, docY: 102);
		local Int is polyId: coord:canvas():selectedShapeId();
		Assert:isTrue(polyId > 0);
		local DrawShape is poly: doc:findShapeById(shapeId: polyId);
		Assert:isTrue(poly:kind == ShapeKind:POLYGON);
		Assert:isTrue(poly:closed);
		Assert:areEqualInt(3, poly:nodes:length());

		# 2. Curve tool: click + drag handle + Enter commits open curve
		coord:toolbox():chooseCurve();
		Assert:isTrue(coord:toolbox():isCurveActive():current());
		coord:canvas():onPointerDown(docX: 220, docY: 120);
		coord:canvas():onPointerMove(docX: 245, docY: 100);
		coord:canvas():onPointerUp(docX: 245, docY: 100);
		coord:canvas():onPointerDown(docX: 300, docY: 150);
		coord:canvas():onPointerUp(docX: 300, docY: 150);
		coord:canvas():finishNodeDraft();
		local Int is curveId: coord:canvas():selectedShapeId();
		Assert:isTrue(curveId > 0);
		local DrawShape is crv: doc:findShapeById(shapeId: curveId);
		Assert:isTrue(crv:kind == ShapeKind:CURVE);
		Assert:isFalse(crv:closed);
		Assert:areEqualInt(2, crv:nodes:length());
		Assert:isTrue(crv:nodes:get(index: 0):smooth);

		# 3. Manipulate tool moves polygon vertex
		coord:toolbox():chooseManipulate();
		Assert:isTrue(coord:toolbox():isManipulateActive():current());
		coord:layers():selectTreeNode(id: "shape:{{polyId}}");
		coord:canvas():onPointerDown(docX: 180, docY: 100);
		coord:canvas():onPointerMove(docX: 210, docY: 110);
		coord:canvas():onPointerUp(docX: 210, docY: 110);
		Assert:areEqualInt(210, (poly:nodes:get(index: 1):x + 0.5) as Int);
		Assert:areEqualInt(110, (poly:nodes:get(index: 1):y + 0.5) as Int);

		# 4. Rectangle corner radius and gradient fills + JSON round-trip
		local Int is rectId: doc:addShape(kind: ShapeKind:RECTANGLE, x: 20, y: 20, w: 120, h: 80);
		coord:layers():selectTreeNode(id: "shape:{{rectId}}");
		Assert:isTrue(coord:properties():isRectCornerVisible():current());
		coord:properties():setShapeCornerRadius(radius: 16.0);
		coord:properties():setShapeFillKindIndex(index: 1);
		coord:properties():dropShapeFillColor2(payload: ColorPalette:encodePayload(argb: 0xFFFF8800));
		coord:properties():setShapeGradAngle(angle: 45.0);
		Assert:isTrue(coord:properties():isGradientVisible():current());
		Assert:isTrue(coord:properties():isLinearGradVisible():current());

		local String is encoded: DrawJsonCodec():encodeDoc(doc: doc);
		local DrawDoc is decoded: DrawJsonCodec():decodeDoc(jsonText: encoded);
		Assert:areEqualInt(3, decoded:activeLayer():shapes:length());
		local DrawShape is decRect: decoded:activeLayer():shapes:get(index: 2);
		Assert:areEqualInt(16, decRect:cornerRadius);
		Assert:isTrue(decRect:fillKind == FillKind:LINEAR_GRADIENT);
		Assert:areEqualInt(0xFFFF8800, decRect:fillColor2);
		Assert:isTrue(decRect:gradAngleDeg > 44.0 && decRect:gradAngleDeg < 46.0);
	}

	Function is testThemePersistenceAndSvgTigerImportExport(){
		local FakeDrawStore is store: ();
		store:savedTheme: ThemePreset:LIGHT;
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		Assert:isTrue(coord:themePreset():current() == ThemePreset:LIGHT);

		# Multi-band GradientFill linear / radial / conical sampling
		local Array of GradientStop is stops: Array([
			GradientStop(offset: 0.0, color: Color(r: 255, g: 0, b: 0)),
			GradientStop(offset: 0.5, color: Color(r: 0, g: 255, b: 0)),
			GradientStop(offset: 1.0, color: Color(r: 0, g: 0, b: 255))
		]);
		local GradientFill is linGrad: (kind: GradientKind:LINEAR, spread: GradientSpread:PAD, stops: stops, x1: 0.0, y1: 0.5, x2: 1.0, y2: 0.5);
		Assert:isTrue(linGrad:sampleAt(u: 0.0, v: 0.5):red() > 240);
		Assert:isTrue(linGrad:sampleAt(u: 0.5, v: 0.5):green() > 240);
		Assert:isTrue(linGrad:sampleAt(u: 1.0, v: 0.5):blue() > 240);

		local GradientFill is conGrad: (kind: GradientKind:CONICAL, stops: stops, cx: 0.5, cy: 0.5);
		Assert:isTrue(conGrad:sampleAt(u: 0.9, v: 0.5):red() > 200);

		# Export & re-import SVG with rounded rect & gradient
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is rid: doc:addShape(kind: ShapeKind:RECTANGLE, x: 10, y: 20, w: 100, h: 60);
		local DrawShape is rect: doc:findShapeById(shapeId: rid);
		rect:cornerRadius: 12;
		rect:fillKind: FillKind:LINEAR_GRADIENT;
		rect:fillColor: 0xFFFF0000;
		rect:fillColor2: 0xFF0000FF;
		local String is svgOut: DrawSvgCodec():encodeSvg(doc: doc);
		local DrawDoc is reimported: DrawSvgCodec():decodeSvg(svgText: svgOut, fallbackTitle: 'Test');
		Assert:isTrue(reimported:activeLayer():shapes:length() >= 1);

		# Import classic Ghostscript_Tiger.svg test image using base:data:Xml
		local String is tigerSvg: fileRead(path: 'examples/specdraw/resources/test-images/Ghostscript_Tiger.svg', default: '');
		Assert:isTrue(tigerSvg:length() > 10000);
		local DrawDoc is tigerDoc: DrawSvgCodec():decodeSvg(svgText: tigerSvg, fallbackTitle: 'Ghostscript_Tiger.svg');
		Assert:areEqualInt(900, tigerDoc:width);
		Assert:areEqualInt(900, tigerDoc:height);
		Assert:isTrue(tigerDoc:activeLayer():shapes:length() > 100);

		# Render Ghostscript_Tiger.svg with viewport clip and zoom transitions (70% -> 150%)
		coord:newDrawing();
		local DrawDoc is activeDoc: coord:canvas():currentDoc();
		activeDoc:width: tigerDoc:width;
		activeDoc:height: tigerDoc:height;
		activeDoc:layers:clear();
		activeDoc:layers:add(item: tigerDoc:activeLayer());
		# Compare 120% zoom clipped (200,60,1000,700) vs unclipped (0,0,1280,1280) inside (200,60,1000,700)
		local DrawCanvasScrap is scrap: (coord: coord:canvas());
		scrap:arrange(bounds: Rect(x: 200, y: 60, width: 1144, height: 1144));
		coord:setZoomPercent(percent: 120.0);
		local PixelCanvas is pxClip: (width: 1280, height: 800);
		pxClip:clear(color: 0xFFFFFFFF);
		local DrawContext is ctxClip: (canvas: pxClip);
		ctxClip:quality: RenderQuality:MEDIUM;
		ctxClip:setClip(x: 200, y: 60, w: 1000, h: 700);
		scrap:onPaint(ctx: ctxClip);

		local PixelCanvas is pxFull: (width: 1280, height: 1280);
		pxFull:clear(color: 0xFFFFFFFF);
		local DrawContext is ctxFull: (canvas: pxFull);
		ctxFull:quality: RenderQuality:MEDIUM;
		scrap:onPaint(ctx: ctxFull);

		local Int is clipDiffs: 0;
		local Int is cx: 220;
		while { cx < 1180 } {
			local Int is cy: 70;
			while { cy < 750 } {
				if { pxClip:getPixel(x: cx, y: cy) != pxFull:getPixel(x: cx, y: cy) } then {
					clipDiffs: clipDiffs + 1;
				}
				cy: cy + 11;
			}
			cx: cx + 23;
		}
		Assert:areEqualInt(0, clipDiffs);
		pxClip:dispose();
		pxFull:dispose();
	}

	Function is testMultiSelectRotateAndUndoRedo(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();

		local Int is r1: doc:addShape(kind: ShapeKind:RECTANGLE, x: 50, y: 50, w: 40, h: 40);
		local Int is r2: doc:addShape(kind: ShapeKind:RECTANGLE, x: 150, y: 100, w: 60, h: 40);

		# Select r1, then shift-click r2 for multi-selection
		coord:canvas():onPointerDown(docX: 70, docY: 70);
		coord:canvas():onPointerUp(docX: 70, docY: 70);
		Assert:isTrue(coord:canvas():isShapeSelected(shapeId: r1));
		Assert:isFalse(coord:canvas():isShapeSelected(shapeId: r2));

		coord:canvas():onPointerDown(docX: 180, docY: 120, shift: true);
		coord:canvas():onPointerUp(docX: 180, docY: 120);
		Assert:isTrue(coord:canvas():isShapeSelected(shapeId: r1));
		Assert:isTrue(coord:canvas():isShapeSelected(shapeId: r2));
		local Array of Int is sb: coord:canvas():selectedBounds();
		Assert:areEqualInt(4, sb:length());
		Assert:areEqualInt(50, sb:get(index: 0));
		Assert:areEqualInt(50, sb:get(index: 1));
		Assert:areEqualInt(160, sb:get(index: 2));
		Assert:areEqualInt(90, sb:get(index: 3));

		# Dragging moves both selected shapes
		coord:canvas():onPointerDown(docX: 70, docY: 70);
		coord:canvas():onPointerMove(docX: 90, docY: 80);
		coord:canvas():onPointerUp(docX: 90, docY: 80);
		Assert:areEqualInt(70, doc:findShapeById(shapeId: r1):x);
		Assert:areEqualInt(170, doc:findShapeById(shapeId: r2):x);

		# Undo restores previous positions; redo re-applies move
		coord:canvas():undo();
		Assert:areEqualInt(50, coord:canvas():currentDoc():findShapeById(shapeId: r1):x);
		Assert:areEqualInt(150, coord:canvas():currentDoc():findShapeById(shapeId: r2):x);
		coord:canvas():redo();
		Assert:areEqualInt(70, coord:canvas():currentDoc():findShapeById(shapeId: r1):x);
		Assert:areEqualInt(170, coord:canvas():currentDoc():findShapeById(shapeId: r2):x);

		# Click already-selected shape without dragging to toggle rotate mode
		coord:canvas():onPointerDown(docX: 90, docY: 80);
		coord:canvas():onPointerUp(docX: 90, docY: 80);
		Assert:isTrue(coord:canvas():isShapeSelected(shapeId: r1));
		Assert:isFalse(coord:canvas():isRotateMode());
		coord:canvas():onPointerDown(docX: 90, docY: 80);
		coord:canvas():onPointerUp(docX: 90, docY: 80);
		Assert:isTrue(coord:canvas():isRotateMode());

		# Drag SE corner (110, 100) around center (90, 80) to SW (70, 100) -> ~90 deg rotation
		coord:canvas():onPointerDown(docX: 110, docY: 100);
		coord:canvas():onPointerMove(docX: 70, docY: 100);
		coord:canvas():onPointerUp(docX: 70, docY: 100);
		local DrawShape is rotated: coord:canvas():currentDoc():findShapeById(shapeId: r1);
		Assert:areEqualInt(4, rotated:nodes:length());
		coord:canvas():undo();
		Assert:areEqualInt(0, coord:canvas():currentDoc():findShapeById(shapeId: r1):nodes:length());
	}

	Function is testLayersGroupsReorderAndVisibility(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is s1: doc:addShape(kind: ShapeKind:RECTANGLE, x: 20, y: 20, w: 40, h: 40);

		# Add a layer and a group
		coord:layers():addLayer();
		coord:layers():addLayerGroup();
		local Array of LayerTreeItem is roots: coord:layers():layerTreeRoots();
		Assert:areEqualInt(3, roots:length());
		Assert:isTrue(roots:get(index: 0):canDropInto);

		# Collapse the group and verify expanded=false is preserved across rebuilds
		local String is grpId: roots:get(index: 0):id;
		coord:layers():toggleTreeNodeExpanded(id: grpId, expanded: false);
		local Array of LayerTreeItem is roots2: coord:layers():layerTreeRoots();
		Assert:isFalse(roots2:get(index: 0):expanded);

		# Drag-reparent Layer 1 into the Group (zone == 0)
		local String is l1Id: roots2:get(index: 2):id;
		coord:layers():reorderTreeNode(srcId: l1Id, dstId: grpId, zone: 0);
		local Array of LayerTreeItem is roots3: coord:layers():layerTreeRoots();
		Assert:areEqualInt(2, roots3:length());
		Assert:areEqualInt(1, roots3:get(index: 0):children:length());

		# Toggle group visibility off -> shape s1 is hidden from hit-test and visible collection
		coord:layers():toggleNodeVisibility(id: grpId);
		local Array of DrawShape is visOff: Array();
		coord:canvas():currentDoc():collectVisibleShapes(out: visOff);
		Assert:areEqualInt(0, visOff:length());
		Assert:areEqualInt(0, coord:canvas():currentDoc():hitTestTopVisibleShape(px: 30, py: 30):id);

		# Toggle group visibility back on -> shape s1 is visible again
		coord:layers():toggleNodeVisibility(id: grpId);
		local Array of DrawShape is visOn: Array();
		coord:canvas():currentDoc():collectVisibleShapes(out: visOn);
		Assert:areEqualInt(1, visOn:length());
		Assert:areEqualInt(s1, coord:canvas():currentDoc():hitTestTopVisibleShape(px: 30, py: 30):id);

		# JSON roundtrip preserves group hierarchy and visibility
		local String is encoded: DrawJsonCodec():encodeDoc(doc: coord:canvas():currentDoc());
		local DrawDoc is decoded: DrawJsonCodec():decodeDoc(jsonText: encoded);
		local Array of DrawShape is decVis: Array();
		decoded:collectVisibleShapes(out: decVis);
		Assert:areEqualInt(1, decVis:length());
		Assert:isTrue(decoded:layers:get(index: 1):isGroup);
		Assert:areEqualInt(1, decoded:layers:get(index: 1):children:length());
	}

	Function is testThreadedDragWithUnstablePainting(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is k: 0;
		while { k < 16 } {
			local Int is sid: doc:addShape(kind: ShapeKind:CURVE, x: 40, y: 40, w: 80, h: 80);
			local DrawShape is s: doc:findShapeById(shapeId: sid);
			s:closed: true;
			s:nodes:clear();
			s:nodes:add(item: ShapeNode(x: 40.0, y: 40.0, cx1: 40.0, cy1: 40.0, cx2: 70.0, cy2: 40.0));
			s:nodes:add(item: ShapeNode(x: 120.0, y: 40.0, cx1: 90.0, cy1: 40.0, cx2: 120.0, cy2: 70.0));
			s:nodes:add(item: ShapeNode(x: 120.0, y: 120.0, cx1: 120.0, cy1: 90.0, cx2: 90.0, cy2: 120.0));
			s:nodes:add(item: ShapeNode(x: 40.0, y: 120.0, cx1: 70.0, cy1: 120.0, cx2: 40.0, cy2: 90.0));
			k: k + 1;
		}
		coord:onPointerDown(docX: 80, docY: 80);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local DrawCanvasScrap is scrap: (coord: coord:canvas());
				scrap:stablePainting: false;
				scrap:arrange(bounds: Rect(x: 0, y: 0, width: 320, height: 320));
				local PixelCanvas is px: (width: 320, height: 320);
				local DrawContext is ctx: (canvas: px);
				local |Boolean| is done: false;

				local Task of Void is dragger: scope:spawn(task: local Function(){
					local Int is step: 0;
					while { !done:get() } {
						coord:onPointerMove(docX: 80 + (step % 30) - 15, docY: 80 + ((step * 3) % 30) - 15);
						step: step + 1;
					}
					coord:onPointerUp(docX: 80, docY: 80);
				});

				local Int is iter: 0;
				while { iter < 120 } {
					scrap:onPaint(ctx: ctx);
					iter: iter + 1;
				}
				done:set(value: true);
				dragger:await();
				scrap:onDispose();
				px:dispose();
			}
		);
		Assert:isTrue(doc:activeLayer():shapes:length() == 16);
	}

	Function is testMultiStopGradientsAndCanvasHandleDrag(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is sid: doc:addShape(kind: ShapeKind:RECTANGLE, x: 100, y: 100, w: 200, h: 100);
		coord:onPointerDown(docX: 150, docY: 150);
		coord:onPointerUp(docX: 150, docY: 150);

		# Switch to Linear Gradient -> seeds 2 stops
		coord:properties():setShapeFillKindIndex(index: 1);
		Assert:areEqualInt(2, coord:properties():activeGradStops():length());
		Assert:isFalse(coord:properties():canRemoveGradStop():current());

		# Add a 3rd stop at 0.5, set alpha to 50%, move offset to 0.35
		coord:properties():addGradStop(offset: 0.5);
		Assert:areEqualInt(3, coord:properties():activeGradStops():length());
		Assert:isTrue(coord:properties():canRemoveGradStop():current());
		coord:properties():dropSelectedGradStopColor(payload: ColorPalette:encodePayload(argb: 0xFFFF0000));
		coord:properties():setSelectedGradStopAlphaPct(pct: 50.0);
		Assert:isTrue(coord:properties():selectedGradStopAlphaPct():current() >= 49.0 && coord:properties():selectedGradStopAlphaPct():current() <= 51.0);
		coord:properties():setGradStopOffset(index: coord:properties():selectedGradStopIndex():current(), offset01: 0.35, commitUndo: true);

		# Drag linear start handle on canvas from (100, 150) to (150, 125)
		coord:onPointerDown(docX: 100, docY: 150);
		coord:onPointerMove(docX: 150, docY: 125);
		coord:onPointerUp(docX: 150, docY: 125);
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		Assert:isTrue(s:hasCustomGradCoords);
		Assert:isTrue(s:gradX1 > 0.2);

		# JSON roundtrip preserves stops and custom coords
		local String is encoded: DrawJsonCodec():encodeDoc(doc: doc);
		local DrawDoc is decoded: DrawJsonCodec():decodeDoc(jsonText: encoded);
		local DrawShape is ds: decoded:activeLayer():shapes:get(index: 0);
		Assert:areEqualInt(3, ds:gradStops:length());
		Assert:isTrue(ds:hasCustomGradCoords);

		# Swap stop colors (drag-sort) and drop color directly on stop index 1
		local Int is c0Before: DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 0):color);
		local Int is c1Before: DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 1):color);
		coord:properties():swapGradStopColors(fromIdx: 0, toIdx: 1);
		Assert:areEqualInt(c1Before, DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 0):color));
		Assert:areEqualInt(c0Before, DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 1):color));
		coord:properties():dropGradStopColor(index: 1, payload: ColorPalette:encodePayload(argb: 0xFF00FF00));
		Assert:areEqualInt(0xFF00FF00, DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 1):color));

		# Selecting a stop arms it so clicking a palette swatch assigns its color
		coord:properties():selectGradStop(index: 0);
		Assert:isTrue(coord:properties():isSwatchTargetArmed(target: SwatchTarget:GRAD_STOP):current());
		coord:palette():pickPaletteColor(payload: ColorPalette:encodePayload(argb: 0xFF0000FF));
		Assert:areEqualInt(0xFF0000FF, DrawShape:colorToArgb(c: coord:properties():activeGradStops():get(index: 0):color));

		# Remove stop -> back to 2; cannot remove below 2
		coord:properties():removeSelectedGradStop();
		Assert:areEqualInt(2, coord:properties():activeGradStops():length());
		coord:properties():removeSelectedGradStop();
		Assert:areEqualInt(2, coord:properties():activeGradStops():length());

		# Radial gradient separate H/V radii & angle drag
		coord:properties():setShapeFillKindIndex(index: 2);
		coord:onPointerDown(docX: 300, docY: 150);
		coord:onPointerMove(docX: 280, docY: 195);
		coord:onPointerUp(docX: 280, docY: 195);
		Assert:isTrue(s:gradRx != s:gradRy);
		Assert:isTrue(s:gradAngleDeg > 10.0);

		# Conical gradient wrap-around blend when stops start > 0.0 / end < 1.0
		local GradientFill is conGrad: (
			kind: GradientKind:CONICAL,
			stops: Array([
				GradientStop(offset: 0.1, color: Color(r: 255, g: 0, b: 0)),
				GradientStop(offset: 0.9, color: Color(r: 0, g: 0, b: 255))
			]),
			cx: 0.5, cy: 0.5, angleDeg: 0.0
		);
		local Color is seamCol: conGrad:sampleAt(u: 1.0, v: 0.5);
		Assert:isTrue(seamCol:red() > 80 && seamCol:blue() > 80);
	}

	Function is testManipulateDoubleClickNodeCycle(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is sid: doc:addShape(kind: ShapeKind:POLYGON, x: 50, y: 50, w: 100, h: 100);
		local DrawShape is poly: doc:findShapeById(shapeId: sid);
		poly:nodes:clear();
		poly:nodes:add(item: ShapeNode(x: 50.0, y: 50.0));
		poly:nodes:add(item: ShapeNode(x: 150.0, y: 50.0));
		poly:nodes:add(item: ShapeNode(x: 100.0, y: 150.0));
		poly:recomputeBoundsFromNodes();

		coord:chooseManipulate();
		coord:onPointerDown(docX: 100, docY: 80);
		coord:onPointerUp(docX: 100, docY: 80);
		local ShapeNode is n0: poly:nodes:get(index: 0);
		Assert:areEqualInt(0, n0:mode);

		# Double-click node 0 -> Point -> Sharp (promotes POLYGON to CURVE with handles)
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		Assert:areEqualInt(1, n0:mode);
		Assert:isFalse(n0:smooth);
		Assert:isTrue(n0:hasHandles());
		Assert:isTrue(poly:kind == ShapeKind:CURVE);

		# Double-click node 0 again -> Sharp -> Smooth
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		Assert:areEqualInt(2, n0:mode);
		Assert:isTrue(n0:smooth);

		# Double-click node 0 again -> Smooth -> Point (collapses handles)
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		coord:onPointerDown(docX: 50, docY: 50);
		coord:onPointerUp(docX: 50, docY: 50);
		Assert:areEqualInt(0, n0:mode);
		Assert:isFalse(n0:hasHandles());
	}

	Function is testGridOverlayAndSnapToGrid(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();

		coord:properties():setPageGridEnabled(enabled: true);
		coord:properties():setPageSnapToGrid(enabled: true);
		coord:properties():setPageGridSpacing(spacing: 10.0);
		Assert:isTrue(doc:gridEnabled);
		Assert:isTrue(doc:snapToGrid);
		Assert:areEqualInt(10, doc:gridSpacing);

		# Verify JSON roundtrip preserves grid/snap settings
		local DrawJsonCodec is codec: ();
		local String is encoded: codec:encodeDoc(doc: doc);
		local DrawDoc is decoded: codec:decodeDoc(jsonText: encoded);
		Assert:isTrue(decoded:gridEnabled);
		Assert:isTrue(decoded:snapToGrid);
		Assert:areEqualInt(10, decoded:gridSpacing);

		# Draw rectangle with snap enabled: (13, 27) -> (10, 30), (64, 76) -> (60, 80)
		coord:chooseRectangle();
		coord:onPointerDown(docX: 13, docY: 27);
		coord:onPointerMove(docX: 64, docY: 76);
		coord:onPointerUp(docX: 64, docY: 76);
		local DrawShape is r: doc:activeLayer():shapes:get(index: 0);
		Assert:areEqualInt(10, r:x);
		Assert:areEqualInt(30, r:y);
		Assert:areEqualInt(50, r:w);
		Assert:areEqualInt(50, r:h);
	}

	Function is testCustomPalettesAndEditor(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);

		# Basic is read-only and protected from mutation/deletion
		Assert:isTrue(coord:palette():isActivePaletteReadOnly());
		Assert:areEqualInt(257, coord:palette():activeColors():length());
		coord:palette():deleteActivePalette();
		coord:palette():addPaletteSwatch();
		Assert:areEqualInt(257, coord:palette():activeColors():length());

		# Create new palette seeded with classic 16 colors
		coord:palette():editPalette();
		Assert:isTrue(coord:palette():isPaletteEditorOpen():current());
		coord:palette():createPalette();
		Assert:isFalse(coord:palette():isActivePaletteReadOnly());
		Assert:areEqualInt(16, coord:palette():activeColors():length());

		# Rename, add, color, reorder, and remove swatches
		coord:palette():renameActivePalette(name: 'Brand');
		Assert:areEqualString('Brand', coord:palette():activePaletteName());
		coord:palette():addPaletteSwatch();
		Assert:areEqualInt(17, coord:palette():activeColors():length());
		coord:palette():setPaletteSwatchColor(index: 16, argb: 0x80123456);
		Assert:areEqualInt(0x80123456, coord:palette():activeColors():get(index: 16));
		coord:palette():reorderPaletteSwatch(fromIdx: 16, toIdx: 0);
		Assert:areEqualInt(0x80123456, coord:palette():activeColors():get(index: 0));
		coord:palette():removePaletteSwatch(index: 1);
		Assert:areEqualInt(16, coord:palette():activeColors():length());

		# Verify persistence across coordinator restart
		local SpecDrawCoordinator is coord2: (fileStore: store, recentStore: store, settingsStore: store);
		Assert:areEqualString('Brand', coord2:palette():activePaletteName());
		Assert:areEqualInt(16, coord2:palette():activeColors():length());
		Assert:areEqualInt(0x80123456, coord2:palette():activeColors():get(index: 0));

		# Delete custom palette falls back to Basic
		coord2:palette():deleteActivePalette();
		Assert:isTrue(coord2:palette():isActivePaletteReadOnly());
		Assert:areEqualInt(1, coord2:palette():paletteNames():length());
	}

	Function is testPaletteEditorPopoverCloseAndRemoveButtons(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		local SignalBag is bag: ();
		local PaletteEditorPopover is pop: PaletteView():build(coord: coord:palette(), bag: bag) as PaletteEditorPopover;
		local SuitCanvas is canvas: (width: 800, height: 600);
		local DrawContext is ctx: (canvas: canvas);
		local Size is sz: pop:measure(c: Constraints(minW: 0, maxW: 240, minH: 0, maxH: 400));
		pop:arrange(bounds: Rect(x: 10, y: 300, width: sz:width, height: sz:height));
		pop:paint(ctx: ctx);

		coord:palette():createPalette();
		coord:palette():editPalette();
		local Int is t0: Time:monotonicMs();
		pop:stepAnimations(nowMs: t0);
		pop:stepAnimations(nowMs: t0 + 500);
		pop:paintOverlay(ctx: ctx);
		Assert:isTrue(coord:palette():isPaletteEditorOpen():current());

		# Click headerRight 'x' close button on Popover
		local Rect is hr: pop:headerRight:bounds;
		local Int is hx: hr:x + hr:width / 2;
		local Int is hy: hr:y + hr:height / 2;
		Assert:isTrue(pop:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: hx, y: hy)));
		Assert:isTrue(pop:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: hx, y: hy)));
		Assert:isFalse(coord:palette():isPaletteEditorOpen():current());

		# Re-open and click row 0 'x' remove swatch button
		coord:palette():editPalette();
		pop:stepAnimations(nowMs: t0 + 1000);
		pop:stepAnimations(nowMs: t0 + 1500);
		pop:paintOverlay(ctx: ctx);
		Assert:isTrue(coord:palette():isPaletteEditorOpen():current());
		local Int is beforeLen: coord:palette():activeColors():length();
		local Rect is rmBounds: pop:removeBtn:bounds;
		local Int is rx: rmBounds:x + rmBounds:width / 2;
		local Int is ry: rmBounds:y + rmBounds:height / 2;
		Assert:isTrue(pop:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: rx, y: ry)));
		Assert:isTrue(pop:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: rx, y: ry)));
		Assert:areEqualInt(beforeLen - 1, coord:palette():activeColors():length());
		bag:clear();
	}

	local Function of String is writeTestBmp2x1(){
		local String is tmpPath: File:fileTemp(template: "{{Uri:systemTempDir()}}/specdraw_test_XXXXXX.bmp");
		# 2x1 24-bit uncompressed BMP (62 bytes): pixel (0,0)=Red (BGR 0,0,255), pixel (1,0)=Blue (BGR 255,0,0)
		local Array of Int is bytes: Array([
			66, 77, 62, 0, 0, 0, 0, 0, 0, 0, 54, 0, 0, 0,
			40, 0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 0, 1, 0, 24, 0,
			0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 255, 255, 0, 0, 0, 0
		]);
		local Int is buf: Mem:alloc(bytes: bytes:length());
		local Int is i: 0;
		while { i < bytes:length() } {
			Mem:storeByte(ptr: buf, byteOffset: i, val: bytes:get(index: i));
			i: i + 1;
		}
		local String is modeStr: 'wb';
		local Int is pCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: tmpPath), byteOffset: 0);
		local Int is mCstr: Mem:loadI64(ptr: Mem:objToAddr(obj: modeStr), byteOffset: 0);
		local Int is fh: File:rawOpen(pathCstr: pCstr, modeCstr: mCstr);
		if { fh != 0 } then {
			File:rawWriteChunk(handle: fh, srcAddr: buf, len: bytes:length());
			File:rawClose(handle: fh);
		}
		Mem:free(ptr: buf);
		return tmpPath;
	}

	Function is testImagePlacementFileDropAndSvgRoundTrip(){
		local String is bmpPath: writeTestBmp2x1();
		local PixelCanvas is probed: MediaImageCache:shared:getOrDecode(href: bmpPath);
		local Boolean is hasNativeImg: probed:width == 2 && probed:height == 1;
		if { !hasNativeImg } then {
			local PixelCanvas is mock2x1: (width: 2, height: 1);
			mock2x1:setPixel(x: 0, y: 0, color: 0xFFFF0000);
			mock2x1:setPixel(x: 1, y: 0, color: 0xFF0000FF);
			MediaImageCache:shared:cacheCanvas(href: bmpPath, pc: mock2x1);
		}
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local Int is baseShapes: doc:layers:get(index: 0):shapes:length();

		# 1. Fixed-aspect-ratio placement via startImagePlacement (2:1 image)
		coord:startImagePlacement(path: bmpPath);
		Assert:isTrue(coord:toolbox():isImageActive():current());
		coord:canvas():onPointerDown(docX: 10, docY: 10);
		coord:canvas():onPointerMove(docX: 110, docY: 40);
		coord:canvas():onPointerUp(docX: 110, docY: 40);
		local DrawShape is img1: doc:findShapeById(shapeId: coord:canvas():selectedShapeId());
		Assert:isTrue(img1:id > 0);
		Assert:isTrue(img1:kind == ShapeKind:IMAGE);
		Assert:areEqualInt(100, img1:w);
		Assert:areEqualInt(50, img1:h);

		# 2. OS file drop onto canvas
		Assert:isTrue(coord:canvas():onFileDrop(path: bmpPath, docX: 300, docY: 200));
		local DrawShape is img2: doc:findShapeById(shapeId: coord:canvas():selectedShapeId());
		Assert:isTrue(img2:id > 0 && img2:id != img1:id);
		Assert:isTrue(img2:kind == ShapeKind:IMAGE);
		Assert:isTrue(img2:imageHref:startsWith(prefix: 'data:image/bmp;base64,'));

		# 3. JSON & SVG round-trip + stdlib SvgRenderer rasterization of <image>
		local String is jsonOut: DrawJsonCodec():encodeDoc(doc: doc);
		local DrawDoc is jsonBack: DrawJsonCodec():decodeDoc(jsonText: jsonOut);
		Assert:areEqualInt(baseShapes + 2, jsonBack:layers:get(index: 0):shapes:length());
		Assert:isTrue(jsonBack:layers:get(index: 0):shapes:get(index: baseShapes):kind == ShapeKind:IMAGE);

		local String is svgOut: DrawSvgCodec():encodeSvg(doc: doc);
		Assert:isTrue(svgOut:contains(needle: '<image '));
		local DrawDoc is svgBack: DrawSvgCodec():decodeSvg(svgText: svgOut);
		Assert:areEqualInt(baseShapes + 3, svgBack:layers:get(index: 0):shapes:length());
		Assert:isTrue(svgBack:layers:get(index: 0):shapes:get(index: baseShapes + 1):kind == ShapeKind:IMAGE);

		local String is tinySvg: "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 2 1\"><image x=\"0\" y=\"0\" width=\"2\" height=\"1\" href=\"{{img2:imageHref}}\"/></svg>";
		local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: tinySvg, widthPx: 2, heightPx: 1);
		Assert:areEqualInt(2, bmp:width);
		Assert:areEqualInt(1, bmp:height);
		if { hasNativeImg } then {
			local Int is p0: Mem:loadI32(ptr: bmp:argbAddr, byteOffset: 0);
			local Int is p1: Mem:loadI32(ptr: bmp:argbAddr, byteOffset: 4);
			Assert:areEqualInt(255, (p0 >> 16) & 255);
			Assert:areEqualInt(255, p1 & 255);
		}

		File:fileRemove(path: bmpPath);
	}

	Function is testTextAndTextBoxLifecycleAndCodecs(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();

		# 1. Point Text tool: click -> inline edit -> type -> Enter -> ESC commit.
		coord:toolbox():chooseText();
		Assert:isTrue(coord:toolbox():isTextActive():current());
		coord:canvas():onPointerDown(docX: 80, docY: 90);
		Assert:isTrue(coord:canvas():isEditingText());
		Assert:isTrue(coord:canvas():onTextInput(codepoint: 72, ctrlHeld: false, altHeld: false));
		Assert:isTrue(coord:canvas():onTextInput(codepoint: 105, ctrlHeld: false, altHeld: false));
		Assert:isTrue(coord:canvas():onKeyInput(key: CanvasKey:ENTER, pressed: true, ctrlHeld: false, shiftHeld: false));
		Assert:isTrue(coord:canvas():onTextInput(codepoint: 33, ctrlHeld: false, altHeld: false));
		Assert:isTrue(coord:canvas():onKeyInput(key: CanvasKey:ESC, pressed: true, ctrlHeld: false, shiftHeld: false));
		Assert:isFalse(coord:canvas():isEditingText());

		local DrawShape is ptTxt: doc:findShapeById(shapeId: coord:canvas():selectedShapeId());
		Assert:isTrue(ptTxt:kind == ShapeKind:TEXT);
		Assert:areEqualString("Hi\n!", ptTxt:textContent);

		# 2. Text Box tool: drag box -> inline edit -> type -> properties update.
		coord:toolbox():chooseTextBox();
		Assert:isTrue(coord:toolbox():isTextBoxActive():current());
		coord:canvas():onPointerDown(docX: 120, docY: 120);
		coord:canvas():onPointerMove(docX: 260, docY: 220);
		coord:canvas():onPointerUp(docX: 260, docY: 220);
		Assert:isTrue(coord:canvas():isEditingText());
		Assert:isTrue(coord:canvas():onTextInput(codepoint: 65, ctrlHeld: false, altHeld: false));
		Assert:isTrue(coord:canvas():onTextInput(codepoint: 66, ctrlHeld: false, altHeld: false));
		Assert:isTrue(coord:canvas():onKeyInput(key: CanvasKey:ESC, pressed: true, ctrlHeld: false, shiftHeld: false));

		local DrawShape is boxTxt: doc:findShapeById(shapeId: coord:canvas():selectedShapeId());
		Assert:isTrue(boxTxt:kind == ShapeKind:TEXT_BOX);
		Assert:areEqualString('AB', boxTxt:textContent);
		Assert:isTrue(coord:properties():isTextVisible():current());
		coord:properties():setShapeFontSize(size: 32.0);
		coord:properties():setShapeTextBold(bold: true);
		coord:properties():setShapeTextItalic(italic: true);
		coord:properties():setShapeTextMono(mono: true);
		coord:properties():setShapeTextAlignIndex(index: 1);
		Assert:areEqualInt(32, boxTxt:fontSize);
		Assert:isTrue(boxTxt:textBold);
		Assert:isTrue(boxTxt:textItalic);
		Assert:isTrue(boxTxt:textMono);
		Assert:areEqualInt(1, coord:properties():shapeTextAlignIndex():current());

		# 3. JSON round-trip preserves TEXT and TEXT_BOX properties.
		local String is jsonOut: DrawJsonCodec():encodeDoc(doc: doc);
		local DrawDoc is jsonBack: DrawJsonCodec():decodeDoc(jsonText: jsonOut);
		local Array of DrawShape is jShapes: jsonBack:layers:get(index: 0):shapes;
		Assert:isTrue(jShapes:get(index: 0):kind == ShapeKind:TEXT);
		Assert:areEqualString("Hi\n!", jShapes:get(index: 0):textContent);
		Assert:isTrue(jShapes:get(index: 1):kind == ShapeKind:TEXT_BOX);
		Assert:areEqualInt(32, jShapes:get(index: 1):fontSize);
		Assert:isTrue(jShapes:get(index: 1):textBold);

		# 4. SVG export emits <text>/<tspan> and import restores TEXT and TEXT_BOX.
		local String is svgOut: DrawSvgCodec():encodeSvg(doc: doc);
		Assert:isTrue(svgOut:contains(needle: '<text '));
		Assert:isTrue(svgOut:contains(needle: '<tspan '));
		local DrawDoc is svgBack: DrawSvgCodec():decodeSvg(svgText: svgOut);
		local Array of DrawShape is sShapes: svgBack:layers:get(index: 0):shapes;
		Assert:areEqualInt(3, sShapes:length());
		Assert:isTrue(sShapes:get(index: 1):kind == ShapeKind:TEXT);
		Assert:areEqualString("Hi\n!", sShapes:get(index: 1):textContent);
		Assert:isTrue(sShapes:get(index: 2):kind == ShapeKind:TEXT_BOX);
		Assert:areEqualString('AB', sShapes:get(index: 2):textContent);
	}

	Function is testCopyCutAndPasteShapes(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		coord:newDrawing();
		local DrawDoc is doc: coord:canvas():currentDoc();
		local DrawLayer is layer: doc:layers:get(index: 0);
		local DrawShape is r: (
			id: 10,
			kind: ShapeKind:RECTANGLE,
			name: 'Rect1',
			x: 40,
			y: 50,
			w: 80,
			h: 60
		);
		doc:nextShapeId: 11;
		layer:shapes:add(item: r);
		coord:setSingleSelection(id: 10);

		coord:copySelectedShapes();
		coord:pasteCopiedShapes();
		Assert:areEqualInt(2, layer:shapes:length());
		local DrawShape is pasted: layer:shapes:get(index: 1);
		Assert:areEqualInt(52, pasted:x);
		Assert:areEqualInt(62, pasted:y);
		Assert:areEqualInt(pasted:id, coord:primarySelectedShapeId());

		coord:cutSelectedShapes();
		Assert:areEqualInt(1, layer:shapes:length());
		coord:pasteCopiedShapes();
		Assert:areEqualInt(2, layer:shapes:length());
	}
}
