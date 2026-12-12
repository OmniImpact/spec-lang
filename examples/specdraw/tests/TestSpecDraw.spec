#! specunit: suite
#! Unit tests for SpecDraw CIMV coordinator, recent-file invalidation/removal, tab management, and JSON codec.

Class of SpecUnitTest is TestSpecDraw{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', MenuEntry],
		['specdraw', 'model', [DrawDoc, DrawJsonCodec, DrawShape, ShapeKind]],
		['specdraw', 'coordinator', SpecDrawCoordinator],
		['specdraw', 'tests', FakeDrawStore]
	];

	replace [Str] is testGroup: ['examples', 'specdraw'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testWelcomeStartupAndNewDrawingTabs(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store);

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
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store);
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
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store);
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

		# Delete selected circle
		coord:canvas():deleteSelected();
		Assert:areEqualInt(1, coord:canvas():currentDoc():activeLayer():shapes:length());
		Assert:areEqualInt(-1, coord:canvas():selectedShapeId());
	}

	Function is testMenuBarAndThemeSwitching(){
		local FakeDrawStore is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store);

		local Array of MenuEntry is menus: coord:topMenuBarMenus();
		Assert:areEqualInt(5, menus:length());
		Assert:areEqualString('File', menus:get(index: 0):label);
		Assert:areEqualString('Edit', menus:get(index: 1):label);
		Assert:areEqualString('View', menus:get(index: 2):label);
		Assert:areEqualString('Document', menus:get(index: 3):label);
		Assert:areEqualString('Help', menus:get(index: 4):label);
		Assert:areEqualInt(3, menus:get(index: 1):children:length());
		Assert:areEqualString('Cut', menus:get(index: 1):children:get(index: 0):label);
		Assert:areEqualString('Copy', menus:get(index: 1):children:get(index: 1):label);
		Assert:areEqualString('Paste', menus:get(index: 1):children:get(index: 2):label);
		Assert:areEqualInt(2, menus:get(index: 2):children:length());
		Assert:areEqualInt(1, menus:get(index: 3):children:length());
		Assert:areEqualString('Page', menus:get(index: 3):children:get(index: 0):label);

		Assert:isTrue(coord:themePreset():current() == ThemePreset:DARK);
		local Function() is pickLight: menus:get(index: 2):children:get(index: 0):onSelect;
		pickLight();
		Assert:isTrue(coord:themePreset():current() == ThemePreset:LIGHT);
		local Function() is pickDark: menus:get(index: 2):children:get(index: 1):onSelect;
		pickDark();
		Assert:isTrue(coord:themePreset():current() == ThemePreset:DARK);
	}
}
