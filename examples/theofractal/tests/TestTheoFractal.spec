#! specunit: suite

Class of SpecUnitTest is TestTheoFractal{
	replace [String] is namespace: ['theofractal', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'theo', '*'],
		['theofractal', 'model', ColorTheme],
		['theofractal', 'util', [as ColorPalette(), FractalStrings]],
		['theofractal', 'coordinator', ExplorerCoordinator],
		['theofractal', 'view', ExplorerFrame]
	];

	replace [Str] is testGroup: ['examples', 'theofractal'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testInitialEmptyState(){
		local ExplorerCoordinator is coord: ();
		Assert:isFalse(coord:hasFractal());
		Assert:isTrue(coord:activeFractalName() == '');
		Assert:isTrue(coord:selectedTheme == ColorTheme:GRAYSCALE);
		Assert:isFalse(coord:helpOpen():current());
		local [Int] is pixels: coord:ensurePixels(w: 40, h: 40);
		Assert:isTrue(pixels:length() == 0);
	}

	Function is testAllFractalsRenderNonEmpty(){
		local ExplorerCoordinator is coord: ();
		local [String] is names: [
			FractalStrings:OPT_SIERPINSKI,
			FractalStrings:OPT_SNOWFLAKE,
			FractalStrings:OPT_MANDELBROT,
			FractalStrings:OPT_BARNSLEY_FERN,
			FractalStrings:OPT_JULIA,
			FractalStrings:OPT_BURNING_SHIP,
			FractalStrings:OPT_DRAGON
		];
		local Int is bg: Color32:pack(r: 10, g: 12, b: 18);
		times names:length() { (Int is ni)
			coord:selectFractal(name: names:get(index: ni));
			Assert:isTrue(coord:hasFractal());
			local [Int] is pixels: coord:ensurePixels(w: 48, h: 48);
			Assert:isTrue(pixels:length() == 48 * 48);
			local Int is litCount: 0;
			times pixels:length() { (Int is pi)
				if { pixels:get(index: pi) != bg } then {
					litCount++;
				}
			}
			Assert:isTrue(litCount > 10);
		}
	}

	Function is testThemesAndColorMapping(){
		local TheoColor is gray: colorForValue(t: 0.5, theme: ColorTheme:GRAYSCALE);
		Assert:isTrue(gray:c1 == gray:c2);
		Assert:isTrue(gray:c2 == gray:c3);

		local TheoColor is cool: colorForValue(t: 0.5, theme: ColorTheme:COOL);
		Assert:isTrue(cool:c3 > cool:c1);

		local TheoColor is warm: colorForValue(t: 0.5, theme: ColorTheme:WARM);
		Assert:isTrue(warm:c1 > warm:c3);

		local TheoColor is rain: colorForValue(t: 0.0, theme: ColorTheme:RAINBOW);
		Assert:isTrue(rain:c1 == 255);

		local TheoColor is forest: colorForValue(t: 0.5, theme: ColorTheme:FOREST);
		Assert:isTrue(forest:c2 > forest:c1 && forest:c2 > forest:c3);

		local TheoColor is sunsetPurple: colorForValue(t: 0.25, theme: ColorTheme:SUNSET);
		Assert:isTrue(sunsetPurple:c3 > sunsetPurple:c1 && sunsetPurple:c1 > sunsetPurple:c2);
		local TheoColor is sunsetOrange: colorForValue(t: 0.72, theme: ColorTheme:SUNSET);
		Assert:isTrue(sunsetOrange:c1 > sunsetOrange:c2 && sunsetOrange:c2 > sunsetOrange:c3);
	}

	Function is testViewportPanAndZoom(){
		local ExplorerCoordinator is coord: ();
		coord:selectFractal(name: FractalStrings:OPT_MANDELBROT);
		local Float is cx0: coord:viewport:centerX;
		local Float is cy0: coord:viewport:centerY;
		local Float is z0: coord:viewport:zoom;

		coord:panLeft();
		Assert:isTrue(coord:viewport:centerX < cx0);
		coord:panRight();
		Assert:isTrue(coord:viewport:centerX > cx0 - 0.001 && coord:viewport:centerX < cx0 + 0.001);

		coord:panUp();
		Assert:isTrue(coord:viewport:centerY < cy0);
		coord:panDown();
		Assert:isTrue(coord:viewport:centerY > cy0 - 0.001 && coord:viewport:centerY < cy0 + 0.001);

		coord:zoomIn();
		Assert:isTrue(coord:viewport:zoom > z0);
		coord:zoomOut();
		Assert:isTrue(coord:viewport:zoom > z0 - 0.01 && coord:viewport:zoom < z0 + 0.01);

		coord:panLeft();
		coord:zoomIn();
		coord:resetView();
		Assert:isTrue(coord:viewport:centerX == cx0);
		Assert:isTrue(coord:viewport:zoom == z0);
	}

	Function is testBottomDropdownOpensUpAndShortcutsWork(){
		local Boolean is quitCalled: false;
		local ExplorerCoordinator is coord: (onQuit: { quitCalled: true; });
		local ExplorerFrame is frame: (coord: coord);
		frame:layout(x: 0, y: 0, w: 80, h: 24);

		local TheoBuffer is buf: (width: 80, height: 24);
		local TheoRenderer is renderer: ();
		frame:paint(buf: buf, renderer: renderer);

		# Fractal dropdown is focused initially; pressing Enter opens popup above bottom bar
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(frame:hasBlockingOverlay());
		frame:paint(buf: buf, renderer: renderer);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:ESC)));
		Assert:isFalse(frame:hasBlockingOverlay());

		coord:selectFractal(name: FractalStrings:OPT_SIERPINSKI);
		local Float is cy0: coord:viewport:centerY;
		local Float is z0: coord:viewport:zoom;

		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'w')));
		Assert:isTrue(coord:viewport:centerY > cy0);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 's')));
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'e')));
		Assert:isTrue(coord:viewport:zoom > z0);
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'q')));

		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'h')));
		Assert:isTrue(coord:helpOpen():current());
		Assert:isTrue(frame:hasBlockingOverlay());
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:ESC)));
		Assert:isFalse(coord:helpOpen():current());
		Assert:isFalse(frame:hasBlockingOverlay());

		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'q', ctrl: true)));
		Assert:isTrue(quitCalled);

		frame:paint(buf: buf, renderer: renderer);
		Assert:isTrue(buf:cellAt(x: 73, y: 18):ch == '▲');
	}

	Function is testSwitchAndAntialiasing(){
		local ExplorerCoordinator is coord: ();
		Assert:isFalse(coord:antialiasing():current());

		local ExplorerFrame is frame: (coord: coord);
		frame:layout(x: 0, y: 0, w: 90, h: 24);
		frame:fractalFocus:focused: false;
		frame:aaFocus:requestFocus();
		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: ' ')));
		Assert:isTrue(coord:antialiasing():current());

		coord:selectFractal(name: FractalStrings:OPT_MANDELBROT);
		local [Int] is aaPixels: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(aaPixels:length() == 32 * 32);

		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: ' ')));
		Assert:isFalse(coord:antialiasing():current());

		coord:selectFractal(name: FractalStrings:OPT_BARNSLEY_FERN);
		repeat 4 { coord:zoomIn(); }
		local [Int] is zoomedFern: coord:ensurePixels(w: 48, h: 48);
		local Int is bg: Color32:pack(r: 10, g: 12, b: 18);
		local Int is lit: 0;
		times zoomedFern:length() { (Int is zi)
			if { zoomedFern:get(index: zi) != bg } then {
				lit++;
			}
		}
		Assert:isTrue(lit > 50);
	}

	Function is testDeepZoomAndFidelity(){
		local ExplorerCoordinator is coord: ();
		coord:selectFractal(name: FractalStrings:OPT_MANDELBROT);
		coord:viewport:centerX: -0.7436438870371587;
		coord:viewport:centerY: 0.13182590420531197;
		coord:viewport:zoomBy(factor: 1000000000.0);
		Assert:isTrue(coord:viewport:zoom > 500000000.0);
		local [Int] is deepMandel: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(deepMandel:length() == 32 * 32);

		coord:selectFractal(name: FractalStrings:OPT_SNOWFLAKE);
		coord:viewport:centerX: 0.0;
		coord:viewport:centerY: 1.0;
		coord:viewport:zoomBy(factor: 100000000.0);
		local [Int] is deepSnow: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(deepSnow:length() == 32 * 32);

		coord:selectFractal(name: FractalStrings:OPT_SIERPINSKI);
		coord:viewport:centerX: 0.0;
		coord:viewport:centerY: 1.0;
		coord:viewport:zoomBy(factor: 100000000.0);
		local [Int] is deepSierp: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(deepSierp:length() == 32 * 32);

		coord:selectFractal(name: FractalStrings:OPT_DRAGON);
		coord:viewport:centerX: 0.0;
		coord:viewport:centerY: 0.0;
		coord:viewport:zoomBy(factor: 100000000.0);
		local [Int] is deepDragon: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(deepDragon:length() == 32 * 32);

		coord:selectFractal(name: FractalStrings:OPT_BARNSLEY_FERN);
		coord:viewport:centerX: 0.0;
		coord:viewport:centerY: 1.6;
		coord:viewport:zoomBy(factor: 1000000.0);
		local [Int] is deepFern: coord:ensurePixels(w: 32, h: 32);
		Assert:isTrue(deepFern:length() == 32 * 32);
		local Int is fernBg: Color32:pack(r: 10, g: 12, b: 18);
		local Int is fernLit: 0;
		times deepFern:length() { (Int is fi)
			if { deepFern:get(index: fi) != fernBg } then { fernLit++; }
		}
		Assert:isTrue(fernLit > 10);
	}

	Function is testMetricsAndPaletteRotation(){
		local ExplorerCoordinator is coord: ();
		local ExplorerFrame is frame: (coord: coord);
		frame:layout(x: 0, y: 0, w: 90, h: 24);
		Assert:isTrue(coord:metricsTitle():current() == ' Metrics: idle ');

		coord:selectFractal(name: FractalStrings:OPT_MANDELBROT);
		local TheoBuffer is buf: (width: 90, height: 24);
		local TheoRenderer is renderer: ();
		frame:paint(buf: buf, renderer: renderer);

		Assert:isTrue(coord:lastIterations >= 100);
		Assert:isTrue(coord:lastThreadCount >= 1);
		Assert:isTrue(coord:lastRenderMs >= 0.0);
		local String is title: coord:metricsTitle():current();
		Assert:isTrue(title:contains(needle: 'Iter: '));
		Assert:isTrue(title:contains(needle: 'Thr: '));
		Assert:isTrue(title:contains(needle: 'ms | '));
		Assert:isTrue(title:contains(needle: ' fps'));

		Assert:isFalse(coord:paletteRotate():current());
		Assert:isFalse(frame:onTick());

		Assert:isTrue(frame:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'p')));
		Assert:isTrue(coord:paletteRotate():current());
		Assert:isTrue(frame:onTick());

		local Int is c0: color32ForValue(t: 0.25, theme: ColorTheme:RAINBOW, offset: 0.0);
		local Int is cMid: color32ForValue(t: 0.25, theme: ColorTheme:RAINBOW, offset: 0.5);
		local Int is cFull: color32ForValue(t: 0.25, theme: ColorTheme:RAINBOW, offset: 1.0);
		Assert:isTrue(c0 != cMid);
		Assert:isTrue(c0 == cFull);

		local Int is aaEdge: color32ForSample(paletteT: 0.0, coverage: 0.25, edgeGlow: 0.0, theme: ColorTheme:RAINBOW, offset: 0.0);
		Assert:isTrue(Color32:red(color: aaEdge) > 65 && Color32:red(color: aaEdge) < 80);
		Assert:isTrue(Color32:green(color: aaEdge) >= 12 && Color32:green(color: aaEdge) < 35);

		local Int is baseRot: color32ForSample(paletteT: 0.25, coverage: 1.0, edgeGlow: 0.0, theme: ColorTheme:COOL, offset: 0.3);
		local Int is glowRot: color32ForSample(paletteT: 0.25, coverage: 1.0, edgeGlow: 1.0, theme: ColorTheme:COOL, offset: 0.3);
		Assert:isTrue(Color32:red(color: glowRot) > Color32:red(color: baseRot));
	}
}
