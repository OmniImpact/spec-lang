#! Package suitshowcase:util
#! Navigation routes for the Suit2 Showcase, pairing each route's internal key with its display title.

Enum is ShowcaseRoute {
	replace [String] is namespace: ['suitshowcase', 'util'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	INTRO,
	THEME,
	PLAYGROUND,
	FILLS,
	COLORS,
	DATETIME,
	SURFACE,
	INPUTS,
	PROGRESS,
	BARS,
	OVERLAYS,
	COLLECTIONS,
	TREE,
	FILETREE,
	CODE,
	INTERACTION,
	ICONS,
	VULKAN,

	Function of String is key(){
		return match(on: :, when: [
			ShowcaseRoute:INTRO: { 'intro' },
			ShowcaseRoute:THEME: { 'theme' },
			ShowcaseRoute:PLAYGROUND: { 'playground' },
			ShowcaseRoute:FILLS: { 'fills' },
			ShowcaseRoute:COLORS: { 'colors' },
			ShowcaseRoute:DATETIME: { 'datetime' },
			ShowcaseRoute:SURFACE: { 'surface' },
			ShowcaseRoute:INPUTS: { 'inputs' },
			ShowcaseRoute:PROGRESS: { 'progress' },
			ShowcaseRoute:BARS: { 'bars' },
			ShowcaseRoute:OVERLAYS: { 'overlays' },
			ShowcaseRoute:COLLECTIONS: { 'collections' },
			ShowcaseRoute:TREE: { 'tree' },
			ShowcaseRoute:FILETREE: { 'filetree' },
			ShowcaseRoute:CODE: { 'code' },
			ShowcaseRoute:INTERACTION: { 'interaction' },
			ShowcaseRoute:ICONS: { 'icons' },
			ShowcaseRoute:VULKAN: { 'vulkan' }
		]);
	}

	Function of String is title(){
		return match(on: :, when: [
			ShowcaseRoute:INTRO: { 'Introduction' },
			ShowcaseRoute:THEME: { 'Theme Builder' },
			ShowcaseRoute:PLAYGROUND: { 'Material Playground' },
			ShowcaseRoute:FILLS: { 'Fills & Borders' },
			ShowcaseRoute:COLORS: { 'Color Pickers' },
			ShowcaseRoute:DATETIME: { 'Date & Time' },
			ShowcaseRoute:SURFACE: { 'Surface & Container' },
			ShowcaseRoute:INPUTS: { 'Inputs & Feedback' },
			ShowcaseRoute:PROGRESS: { 'Progress & Slider' },
			ShowcaseRoute:BARS: { 'Bars, Tabs & Menus' },
			ShowcaseRoute:OVERLAYS: { 'Toasts & Popovers' },
			ShowcaseRoute:COLLECTIONS: { 'Lists & Tables' },
			ShowcaseRoute:TREE: { 'Tree View' },
			ShowcaseRoute:FILETREE: { 'File Tree' },
			ShowcaseRoute:CODE: { 'Code Editor' },
			ShowcaseRoute:INTERACTION: { 'Interaction & Drag' },
			ShowcaseRoute:ICONS: { 'Icons & Vector' },
			ShowcaseRoute:VULKAN: { '3D & Vulkan' }
		]);
	}

	held Function of String is keyOf(ShowcaseRoute is r){
		return r:key();
	}

	held Function of String is titleOf(ShowcaseRoute is r){
		return r:title();
	}

	held Function of Int is indexOf(ShowcaseRoute is r){
		return r:ordinal();
	}

	held Function of Array of ShowcaseRoute is all(){
		return Array([
			ShowcaseRoute:INTRO,
			ShowcaseRoute:THEME,
			ShowcaseRoute:PLAYGROUND,
			ShowcaseRoute:FILLS,
			ShowcaseRoute:COLORS,
			ShowcaseRoute:DATETIME,
			ShowcaseRoute:SURFACE,
			ShowcaseRoute:INPUTS,
			ShowcaseRoute:PROGRESS,
			ShowcaseRoute:BARS,
			ShowcaseRoute:OVERLAYS,
			ShowcaseRoute:COLLECTIONS,
			ShowcaseRoute:TREE,
			ShowcaseRoute:FILETREE,
			ShowcaseRoute:CODE,
			ShowcaseRoute:INTERACTION,
			ShowcaseRoute:ICONS,
			ShowcaseRoute:VULKAN
		]);
	}

	held Function of Array of String is titles(){
		local Array of ShowcaseRoute is routes: ShowcaseRoute:all();
		local Array of String is out: Array();
		local Int is i: 0;
		Loops:while({ i < routes:length() }, {
			out:add(item: routes:get(index: i):title());
			i: i + 1;
		});
		return out;
	}

	held Function of ShowcaseRoute is byIndex(Int is idx){
		local Array of ShowcaseRoute is routes: ShowcaseRoute:all();
		return Conditional:if({ idx >= 0 && idx < routes:length() }, {
			routes:get(index: idx)
		}, {
			ShowcaseRoute:INTRO
		});
	}

	held Function of ShowcaseRoute is byKey(String is key){
		local Array of ShowcaseRoute is routes: ShowcaseRoute:all();
		local Int is i: 0;
		Loops:while({ i < routes:length() }, {
			local ShowcaseRoute is r: routes:get(index: i);
			Conditional:if({ r:key() == key }, { return r; });
			i: i + 1;
		});
		return ShowcaseRoute:INTRO;
	}
}
