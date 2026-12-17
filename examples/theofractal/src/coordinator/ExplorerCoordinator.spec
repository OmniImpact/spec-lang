#! Package theofractal:coordinator
#! CIMV coordinator managing active [Fractal], [ColorTheme], [FractalViewport], Help state, shortcuts, and pixel cache.

## Implements [IExplorerCoordinator] with unidirectional reactive emitters and zero View references.
Class of IExplorerCoordinator is ExplorerCoordinator{
	replace [String] is namespace: ['theofractal', 'coordinator'];

	merge [[String]] is using: [
		['theofractal', 'coordinator', 'interfaces', IExplorerCoordinator],
		['theofractal', 'model', [Fractal, FractalKind, FractalRegistry, ColorTheme, FractalViewport, FractalRenderer, SampleGrid]],
		['theofractal', 'util', [FractalStrings, ParallelRowRunner, as ColorPalette()]],
		['base', 'math', as Math()],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'sys', as Time()]
	];

	FractalRegistry is registry: ();
	Array of Fractal is activeFractal: Array();
	ColorTheme is selectedTheme: ColorTheme:GRAYSCALE;
	Float is paletteOffset: 0.0;
	Int is rotateStartMs: 0;
	Int is lastPaletteTickMs: 0;
	FractalViewport is viewport: ();
	FractalRenderer is renderer: ();

	SampleGrid is cachedSamples: ();
	[Int] is cachedPixels: [];
	Int is cachedW: 0;
	Int is cachedH: 0;
	Int is canvasW: 0;
	Int is canvasH: 0;
	Boolean is renderDirty: true;
	Boolean is paletteDirty: true;

	Int is lastIterations: 0;
	Int is lastThreadCount: 1;
	Float is lastRenderMs: 0.0;
	Float is lastFps: 0.0;
	Int is lastFrameNs: 0;

	Function is onQuit: {};

	local BoolEmitter is hasFractalEm: (initial: false);
	local BoolEmitter is antialiasingEm: (initial: false);
	local BoolEmitter is paletteRotateEm: (initial: false);
	local BoolEmitter is helpOpenEm: (initial: false);
	local TextEmitter is metricsTitleEm: (initial: ' Metrics: idle ');
	local IntEmitter is renderVersionEm: (initial: 0);

	replace Function is init(Function is onQuit: {}){
		:onQuit: onQuit;
	}

	replace Function of BoolEmitter is hasFractalEmitter(){ hasFractalEm }
	replace Function of BoolEmitter is antialiasing(){ antialiasingEm }
	replace Function of BoolEmitter is paletteRotate(){ paletteRotateEm }
	replace Function of BoolEmitter is helpOpen(){ helpOpenEm }
	replace Function of TextEmitter is metricsTitle(){ metricsTitleEm }
	replace Function of IntEmitter is renderVersion(){ renderVersionEm }

	replace Function of [String] is fractalOptions(){ FractalStrings:fractalOptions() }

	replace Function of Boolean is hasFractal(){ activeFractal:length() > 0 }

	## Returns the active fractal name, or `''` when none is selected.
	Function of String is activeFractalName(){
		if { activeFractal:length() == 0 } then { return ''; }
		return FractalStrings:fractalLabel(kind: activeFractal:get(index: 0):kind());
	}

	local Function is notifyRenderChanged(){
		renderVersionEm:emit(value: renderVersionEm:current() + 1);
	}

	local Function is markRenderDirty(){
		renderDirty: true;
		notifyRenderChanged();
	}

	replace Function is selectFractal(String is name){
		local [FractalKind] is matched: FractalStrings:fractalKindByLabel(label: name);
		if { matched:length() > 0 } then {
			activeFractal: registry:findByKind(kind: matched:get(index: 0));
		} else {
			activeFractal: Array();
		}
		if { activeFractal:length() > 0 } then {
			viewport:copyFrom(other: activeFractal:get(index: 0):defaultViewport());
		}
		hasFractalEm:emit(value: activeFractal:length() > 0);
		markRenderDirty();
	}

	replace Function is selectTheme(String is name){
		selectedTheme: themeFromName(name: name);
		paletteDirty: true;
		notifyRenderChanged();
	}

	replace Function is setPaletteRotate(Boolean is enabled){
		if { paletteRotateEm:current() == enabled } then { return; }
		paletteRotateEm:emit(value: enabled);
		if { enabled } then {
			local Int is nowMs: monotonicMs();
			rotateStartMs: nowMs - toInt(value: paletteOffset * 6000.0);
			lastPaletteTickMs: 0;
		}
		paletteDirty: true;
		notifyRenderChanged();
	}

	replace Function of Boolean is tickPalette(){
		if { !paletteRotateEm:current() || !hasFractal() } then { return false; }
		local Int is nowMs: monotonicMs();
		if { lastPaletteTickMs > 0 && (nowMs - lastPaletteTickMs) < 40 } then { return false; }
		lastPaletteTickMs: nowMs;
		local Int is elapsed: (nowMs - rotateStartMs) % 6000;
		if { elapsed < 0 } then { elapsed: elapsed + 6000; }
		paletteOffset: toFloat(value: elapsed) / 6000.0;
		paletteDirty: true;
		notifyRenderChanged();
		return true;
	}

	local Function of String is formatTenths(Float is v){
		local Float is clamped: if({ v < 0.0 }, { 0.0 }, { v });
		local Int is tenths: toInt(value: round(value: clamped * 10.0));
		local Int is whole: tenths / 10;
		local Int is frac: tenths % 10;
		return "{{whole}}.{{frac}}";
	}

	local Function is publishMetricsTitle(){
		if { !hasFractal() } then {
			metricsTitleEm:emit(value: ' Metrics: idle ');
			return;
		}
		metricsTitleEm:emit(value: " Iter: {{lastIterations}} | Thr: {{lastThreadCount}} | {{formatTenths(v: lastRenderMs)}}ms | {{formatTenths(v: lastFps)}} fps ");
	}

	replace Function is setAntialiasing(Boolean is enabled){
		if { antialiasingEm:current() == enabled } then { return; }
		antialiasingEm:emit(value: enabled);
		markRenderDirty();
	}

	replace Function is panLeft(){
		if { !hasFractal() } then { return; }
		viewport:pan(dxFraction: -0.15, dyFraction: 0.0);
		markRenderDirty();
	}

	replace Function is panRight(){
		if { !hasFractal() } then { return; }
		viewport:pan(dxFraction: 0.15, dyFraction: 0.0);
		markRenderDirty();
	}

	replace Function is panUp(){
		if { !hasFractal() } then { return; }
		local Float is dir: if({ activeFractal:get(index: 0):isYUp() }, { 0.15 }, { -0.15 });
		viewport:pan(dxFraction: 0.0, dyFraction: dir);
		markRenderDirty();
	}

	replace Function is panDown(){
		if { !hasFractal() } then { return; }
		local Float is dir: if({ activeFractal:get(index: 0):isYUp() }, { -0.15 }, { 0.15 });
		viewport:pan(dxFraction: 0.0, dyFraction: dir);
		markRenderDirty();
	}

	replace Function is zoomIn(){
		if { !hasFractal() } then { return; }
		viewport:zoomBy(factor: 1.4);
		markRenderDirty();
	}

	replace Function is zoomOut(){
		if { !hasFractal() } then { return; }
		viewport:zoomBy(factor: 1.0 / 1.4);
		markRenderDirty();
	}

	replace Function is resetView(){
		if { !hasFractal() } then { return; }
		viewport:copyFrom(other: activeFractal:get(index: 0):defaultViewport());
		markRenderDirty();
	}

	replace Function is openHelp(){
		if { helpOpenEm:current() } then { return; }
		helpOpenEm:emit(value: true);
	}

	replace Function is closeHelp(){
		if { !helpOpenEm:current() } then { return; }
		helpOpenEm:emit(value: false);
	}

	replace Function is quit(){
		onQuit();
	}

	replace Function of Boolean is handleShortcut(String is key, Boolean is ctrl){
		if { ctrl && (key == 'q' || key == 'Q') } then {
			quit();
			return true;
		}
		if { key == 'a' || key == 'A' } then { panLeft(); return true; }
		if { key == 'd' || key == 'D' } then { panRight(); return true; }
		if { key == 'w' || key == 'W' } then { panUp(); return true; }
		if { key == 's' || key == 'S' } then { panDown(); return true; }
		if { key == 'q' || key == 'Q' } then { zoomOut(); return true; }
		if { key == 'e' || key == 'E' } then { zoomIn(); return true; }
		if { key == 'r' || key == 'R' } then { resetView(); return true; }
		if { key == 'p' || key == 'P' } then { setPaletteRotate(enabled: !paletteRotateEm:current()); return true; }
		if { key == 'h' || key == 'H' || key == '?' } then { openHelp(); return true; }
		return false;
	}

	replace Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is isChar){
		if { isChar } then {
			return handleShortcut(key: key, ctrl: ctrl);
		}
		return false;
	}

	replace Function is setCanvasSize(Int is w, Int is h){
		if { canvasW == w && canvasH == h } then { return; }
		canvasW: w;
		canvasH: h;
		ensurePixels(w: w, h: h);
	}

	replace Function of [Int] is currentPixels(){
		ensurePixels(w: canvasW, h: canvasH);
	}

	replace Function of Int is currentPixelWidth(){ cachedW }

	replace Function of Int is currentPixelHeight(){ cachedH }

	replace Function of [Int] is ensurePixels(Int is w, Int is h){
		if { !hasFractal() || w <= 0 || h <= 0 } then {
			cachedSamples: SampleGrid();
			cachedPixels: [];
			cachedW: 0;
			cachedH: 0;
			renderDirty: false;
			paletteDirty: false;
			lastIterations: 0;
			lastThreadCount: 1;
			lastRenderMs: 0.0;
			lastFps: 0.0;
			lastFrameNs: 0;
			publishMetricsTitle();
			return cachedPixels;
		}
		local Boolean is needSample: renderDirty || cachedW != w || cachedH != h;
		if { needSample || paletteDirty } then {
			local Int is t0: monotonicNs();
			if { lastFrameNs > 0 && t0 > lastFrameNs } then {
				local Float is instFps: 1000000000.0 / toFloat(value: t0 - lastFrameNs);
				if { lastFps <= 0.0 } then {
					lastFps: instFps;
				} else {
					lastFps: lastFps * 0.8 + instFps * 0.2;
				}
			}
			lastFrameNs: t0;

			local Fractal is frac: activeFractal:get(index: 0);
			if { needSample } then {
				cachedSamples: renderer:sampleFractal(
					fractal: frac,
					viewport: viewport,
					w: w,
					h: h,
					antialiasing: antialiasingEm:current(),
					rowRunner: ParallelRowRunner:run
				);
				cachedW: w;
				cachedH: h;
				renderDirty: false;
				lastIterations: frac:lastIterations;
				lastThreadCount: frac:lastThreadCount;
			}
			cachedPixels: colorizeSamples(
				samples: cachedSamples,
				theme: selectedTheme,
				offset: paletteOffset
			);
			paletteDirty: false;
			local Int is elapsedNs: monotonicNs() - t0;
			lastRenderMs: toFloat(value: elapsedNs) / 1000000.0;
			publishMetricsTitle();
		}
		return cachedPixels;
	}
}
