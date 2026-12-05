#! SpecUnit regression suite verifying that Suit2 lazy NavStack page switches,
#! LayerBuffer disposal, and multi-threaded ARC cycle pruning plateau without
#! unbounded memory growth.

Class of SpecUnitTest is TestSuitMemoryPlateau{
	replace [[String]] is using: [
		['specunit', SpecUnitTest],
		['specunit', SpecUnitRunner],
		['specunit', as Assert()],
		['base', 'sys', as Process()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Time()],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'sys', 'thread', [ThreadScope, Task, Shared]],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'suit', [SuitCanvas, InputEvent]],
		['base', 'fabric', [DrawContext, Color, StrokeStyle, FillMode]],
		['base', 'suit', [Theme, Material, MaterialBackground, MaterialEdge, MaterialLayer, ColorFill, PatternFill, LayerBuffer, InputQueue]],
		['base', 'suit', 'layout', [Node, Rect, Constraints, Column, Row, Grid, FlowH, Center, Padding, NavRoute, NavStack]],
		['base', 'scrap', [Label, Button, Panel, ScrollView, SectionH, Slider, Checkbox, RadioButton, Switch, ProgressBar, TextInput, DecoratedTextInput, NumberInput, SelectDropdown, ColorDropdown, TabContainer, TabEdge, Icon, ImageSvg, Badge]],
		['base', 'wardrobe', [MaterialEditor, MaterialSwatch, TextStylesEditor]]
	];

	## Flipping a lazy NavStack through nested widget pages (including cyclic
	## closures, tinted SVGs, and MaterialEditor / TextStylesEditor) must plateau
	## after warmup without unbounded RSS growth.
	Function is testNavStackNestedWidgetsPlateau(){
		local Theme is theme: Theme();
		local SuitCanvas is canvas: SuitCanvas(width: 800, height: 500);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local Array of Material is allMats: Array([
			theme:background, theme:panel, theme:surface, theme:button
		]);
		local String is starSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 1.5 L10 5.6 L14.5 6.2 L11.2 9.4 L12 13.9 L8 11.7 L4 13.9 L4.8 9.4 L1.5 6.2 L6 5.6 Z\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/></svg>";

		local TextEmitter is route: TextEmitter(initial: 'empty');
		local NavStack is nav: NavStack(
			route: route,
			routes: Array([
				NavRoute(name: 'empty', builder: local Function of Node(){
					return Label(text: 'empty');
				}),
				NavRoute(name: 'widgets', builder: local Function of Node(){
					local Column is col: Column(gapPt: 6.0);
					col:addChild(child: Panel(child: Padding(child: Center(child: Label(text: 'Nested')), all: 6.0)));
					col:addChild(child: Grid(children: Array([Button(label: 'B1'), Button(label: 'B2')]), columns: 2));
					col:addChild(child: FlowH(children: Array([Badge(text: 'X'), Badge(text: 'Y')])));
					col:addChild(child: Checkbox(label: 'Chk', checked: true));
					col:addChild(child: Slider(minVal: 0.0, maxVal: 100.0, value: 50.0));
					col:addChild(child: ColorDropdown(color: Color(r: 90, g: 130, b: 190)));
					local DecoratedTextInput is dec: DecoratedTextInput(
						text: 'hi',
						leftIconSvg: starSvg,
						onLeftClick: local Function(){ local String is _t: dec:text; }
					);
					col:addChild(child: dec);
					col:addChild(child: Icon(svg: starSvg, sizePt: 20.0, tintMaterial: theme:accent));
					col:addChild(child: MaterialSwatch(material: Material(name: 'Lin', background: MaterialBackground:fromFill(fillDef: PatternFill(mode: FillMode:LINEAR, colorA: Color(r: 30, g: 50, b: 90), colorB: Color(r: 90, g: 170, b: 230))))));
					return ScrollView(child: col, showEndCaps: true, showJumpButtons: true);
				}),
				NavRoute(name: 'editor', builder: local Function of Node(){
					return TabContainer(
						titles: Array(['Material', 'Text Styles']),
						pages: Array([
							MaterialEditor(material: theme:panel, anchorChoices: allMats),
							TextStylesEditor(textStyles: theme:textStyles)
						]),
						edge: TabEdge:TOP
					);
				})
			])
		);
		nav:applyTheme(theme: theme);

		# Warmup rounds to populate shared font / theme caches
		local Int is w: 0;
		while({ w < 4 }, {
			nav:replaceRoute(name: 'widgets');
			ctx:rebind(canvas: canvas);
			nav:measure(c: Constraints(minW: 800, maxW: 800, minH: 500, maxH: 500));
			nav:arrange(bounds: Rect(x: 0, y: 0, width: 800, height: 500));
			nav:paint(ctx: ctx);
			nav:replaceRoute(name: 'editor');
			ctx:rebind(canvas: canvas);
			nav:measure(c: Constraints(minW: 800, maxW: 800, minH: 500, maxH: 500));
			nav:arrange(bounds: Rect(x: 0, y: 0, width: 800, height: 500));
			nav:paint(ctx: ctx);
			nav:replaceRoute(name: 'empty');
			w: w + 1;
		});

		local Int is midRss: 0;
		local Int is i: 0;
		while({ i < 16 }, {
			nav:replaceRoute(name: 'widgets');
			ctx:rebind(canvas: canvas);
			nav:measure(c: Constraints(minW: 800, maxW: 800, minH: 500, maxH: 500));
			nav:arrange(bounds: Rect(x: 0, y: 0, width: 800, height: 500));
			nav:paint(ctx: ctx);
			nav:replaceRoute(name: 'editor');
			ctx:rebind(canvas: canvas);
			nav:measure(c: Constraints(minW: 800, maxW: 800, minH: 500, maxH: 500));
			nav:arrange(bounds: Rect(x: 0, y: 0, width: 800, height: 500));
			nav:paint(ctx: ctx);
			nav:replaceRoute(name: 'empty');
			if({ i == 7 }, { midRss: Process:currentMemoryKb(); });
			i: i + 1;
		});
		local Int is endRss: Process:currentMemoryKb();
		local Int is tailDeltaKb: endRss - midRss;
		Assert:isTrue(tailDeltaKb <= 256);

		nav:dispose();
		Mem:prune();
	}

	## LayerBuffer:dispose() must release double-buffered pixel memory and allow
	## clean re-acquisition on subsequent frames (as used by the 3D & Vulkan tab).
	Function is testLayerBufferDisposeReleasesMemory(){
		local LayerBuffer is layer: LayerBuffer(width: 1, height: 1);
		layer:dispose();
		Assert:isFalse(layer:hasBuffers());

		local Int is baseRss: Process:currentMemoryKb();
		local SuitCanvas is b1: layer:acquireBack(width: 1000, height: 800);
		b1:clear(color: (255 << 24) | 40);
		layer:publish(x: 0, y: 0);
		local SuitCanvas is b2: layer:acquireBack(width: 1000, height: 800);
		b2:clear(color: (255 << 24) | 80);
		layer:publish(x: 0, y: 0);
		Assert:isTrue(layer:hasBuffers());
		local Int is peakRss: Process:currentMemoryKb();
		Assert:isTrue(peakRss > baseRss + 4000);

		layer:dispose();
		Assert:isFalse(layer:hasBuffers());
		local Int is afterRss: Process:currentMemoryKb();
		Assert:isTrue(afterRss < peakRss - 4000);

		# Re-acquiring after dispose must work cleanly
		local SuitCanvas is b3: layer:acquireBack(width: 64, height: 64);
		b3:clear(color: (255 << 24) | 120);
		Assert:isTrue(layer:hasBuffers());
		layer:dispose();
		Assert:isFalse(layer:hasBuffers());
	}

	## Multi-threaded SuitApp-style NavStack flipping (UI worker thread + main
	## thread pushing InputEvents) must still prune cyclic widget graphs and plateau.
	Function is testMultithreadedNavStackPrunePlateau(){
		local Shared of InputQueue is iq: Shared(value: InputQueue());
		local Boolean is done: false;
		local Int is midRss: 0;
		local Int is endRss: 0;

		ThreadScope:open(onError: local Function of Boolean(Any is e){ return false; }, body: local Function(ThreadScope is scope){
			local Task of Void is worker: scope:spawn(task: local Function(){
				local Theme is theme: Theme();
				local SuitCanvas is canvas: SuitCanvas(width: 600, height: 400);
				local DrawContext is ctx: DrawContext(canvas: canvas);
				local Array of Material is allMats: Array([
					theme:background, theme:panel, theme:surface, theme:button
				]);
				local TextEmitter is route: TextEmitter(initial: 'empty');
				local NavStack is nav: NavStack(
					route: route,
					routes: Array([
						NavRoute(name: 'empty', builder: local Function of Node(){ return Label(text: 'empty'); }),
						NavRoute(name: 'ed', builder: local Function of Node(){
							return MaterialEditor(material: theme:panel, anchorChoices: allMats);
						})
					])
				);
				nav:applyTheme(theme: theme);
				local Array of InputEvent is batch: Array();
				local Int is i: 0;
				while({ i < 20 }, {
					batch:clear();
					iq:with(action: local Function(InputQueue is q){ q:drain(out: batch); });
					nav:replaceRoute(name: 'ed');
					ctx:rebind(canvas: canvas);
					nav:measure(c: Constraints(minW: 600, maxW: 600, minH: 400, maxH: 400));
					nav:arrange(bounds: Rect(x: 0, y: 0, width: 600, height: 400));
					nav:paint(ctx: ctx);
					nav:replaceRoute(name: 'empty');
					if({ i == 9 }, { midRss: Process:currentMemoryKb(); });
					i: i + 1;
				});
				endRss: Process:currentMemoryKb();
				nav:dispose();
				Mem:prune();
				done: true;
			});

			while({ !done }, {
				iq:with(action: local Function(InputQueue is q){ q:push(ev: InputEvent:None); });
				Time:sleepMs(ms: 2);
			});
			worker:await();
		});

		local Int is tailDeltaKb: endRss - midRss;
		Assert:isTrue(tailDeltaKb <= 256);
	}
}
