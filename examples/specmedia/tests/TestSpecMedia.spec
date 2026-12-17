#! specunit: suite
#! Unit tests for SpecMedia coordinator, player null object, and aspect blitter.

Class of SpecUnitTest is TestSpecMedia{
	replace [String] is namespace: ['specmedia', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'fabric', [Color, DrawContext, PixelCanvas]],
		['base', 'media', MediaRegistry],
		['base', 'suit', 'layout', Rect],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'coordinator', SpecMediaCoordinator],
		['specmedia', 'coordinator', 'interfaces', NoOpMediaPlayer],
		['specmedia', 'model', CodecTreeItem],
		['specmedia', 'util', MediaTreeMapper],
		['specmedia', 'view', MediaFitBlit]
	];

	replace [Str] is testGroup: ['examples', 'specmedia'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testMediaRegistryDefaultsAndCoordinatorTree(){
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		Assert:areEqualInt(0, libs:length());
		local Array of String is emptyCodecs: MediaRegistry:shared:supportedCodecs(lib: 'ffmpeg', kind: 'audio', appName: 'specmedia');
		Assert:areEqualInt(0, emptyCodecs:length());

		local SpecMediaCoordinator is coord: ();
		local Array of CodecTreeItem is items: coord:codecTreeItems();
		Assert:areEqualInt(1, items:length());
		Assert:areEqualString('none', items:get(index: 0):id);

		local Array of TreeNode is roots: MediaTreeMapper:toTreeNodes(items: items);
		Assert:areEqualInt(1, roots:length());
		Assert:areEqualString('none', roots:get(index: 0):id);
	}

	Function is testCoordinatorMenuOpenPathsAndTabState(){
		local Boolean is exited: false;
		local SpecMediaCoordinator is coord: (onRequestExit: local Function(){
			exited: true;
		});
		Assert:areEqualString('SpecMedia', coord:windowTitle());

		coord:requestOpen();
		Assert:isTrue(coord:fileOpenEm():current());
		coord:cancelOpen();
		Assert:isFalse(coord:fileOpenEm():current());

		coord:selectTab(index: 2);
		Assert:areEqualInt(2, coord:activeTabIndex():current());

		local Int is rev0: coord:tabsRevision():current();
		coord:openPaths(paths: Array());
		Assert:isFalse(coord:fileOpenEm():current());
		Assert:areEqualInt(rev0, coord:tabsRevision():current());

		coord:openPath(path: '/tmp/nonexistent_media_file.mp4');
		Assert:areEqualInt(rev0, coord:tabsRevision():current());
		Assert:areEqualInt(2, coord:activeTabIndex():current());

		coord:closeFile();
		Assert:areEqualInt(0, coord:activeTabIndex():current());
		Assert:areEqualInt(rev0 + 1, coord:tabsRevision():current());
		Assert:areEqualInt(0, coord:mediaTabs():length());
		Assert:isFalse(exited);

		coord:requestQuit();
		Assert:isTrue(exited);
	}

	Function is testNoOpPlayerAndMediaFitBlit(){
		local NoOpMediaPlayer is p: ();
		local Boolean is called: false;
		p:withVideoFrame(fn: local Function(PixelCanvas is _f){
			called: true;
		});
		Assert:isFalse(called);
		Assert:isFalse(p:isPlaying());
		Assert:areEqualString('', p:timeTextEm():current());
		p:togglePlay();
		p:seekSeconds(sec: 5.0);
		p:tick();
		p:close();

		local PixelCanvas is src: (width: 4, height: 2);
		src:clear(color: Color(r: 255, g: 0, b: 0):toArgb());
		local PixelCanvas is dst: (width: 8, height: 8);
		dst:clear(color: Color(r: 0, g: 0, b: 0):toArgb());
		local DrawContext is ctx: (canvas: dst);
		MediaFitBlit:drawFit(ctx: ctx, src: src, bounds: Rect(x: 0, y: 0, width: 8, height: 8));
		Assert:areEqualInt(Color(r: 255, g: 0, b: 0):toArgb(), dst:getPixel(x: 4, y: 4));
		Assert:areEqualInt(Color(r: 0, g: 0, b: 0):toArgb(), dst:getPixel(x: 0, y: 0));
		src:dispose();
		dst:dispose();
	}
}
