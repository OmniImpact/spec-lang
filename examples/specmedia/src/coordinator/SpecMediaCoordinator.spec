#! Package specmedia:coordinator
#! Coordinator inspecting [base:media:MediaRegistry] and managing opened media decoder tabs.

## Implementation of [ISpecMediaCoordinator].
Class of ISpecMediaCoordinator is SpecMediaCoordinator{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [BrightnessEffect, ContrastEffect, GaussianBlurEffect, ImageEffect, ImageEffectStack, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'media', [MediaCapabilities, MediaCodecKind, MediaImage, MediaRegistry, MediaStream]],
		['specmedia', 'model', [CodecTreeItem, MediaKind]],
		['specmedia', 'coordinator', [ActiveMediaPlayerProxy, MediaPlayerController]],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, ISpecMediaCoordinator, MediaTabEntry, NoOpMediaPlayer]]
	];

	Function() is onRequestExit: local Function(){};

	local BoolEmitter is openDlgEm: (initial: false);
	local IntEmitter is tabsRevEm: (initial: 0);
	local IntEmitter is activeTabEm: (initial: 0);
	local BoolEmitter is codecsVisibleEm: (initial: true);
	local BoolEmitter is imageVisibleEm: (initial: false);
	local BoolEmitter is videoVisibleEm: (initial: false);
	local BoolEmitter is audioVisibleEm: (initial: false);
	local EnumEmitter of MediaImage is activeImageEm: (initial: MediaImage());
	local FloatEmitter is imgBrightPctEm: (initial: 50.0);
	local TextEmitter is imgBrightTextEm: (initial: 'Brightness: 50%');
	local FloatEmitter is imgContrastPctEm: (initial: 50.0);
	local TextEmitter is imgContrastTextEm: (initial: 'Contrast: 50%');
	local FloatEmitter is imgBlurPctEm: (initial: 0.0);
	local TextEmitter is imgBlurTextEm: (initial: 'Blur: 0%');
	local ImageEffectStack is imageEffectStack: ();
	local BrightnessEffect is imgBrightFx: ();
	local ContrastEffect is imgContrastFx: ();
	local GaussianBlurEffect is imgBlurFx: ();
	local MediaImage is sourceImage: ();
	local PixelCanvas is filteredImageCanvas: PixelCanvas:EMPTY;
	local Boolean is hasFilteredCanvas: false;
	local ActiveMediaPlayerProxy is playerProxy: ();
	local Array of MediaTabEntry is tabs: Array();

	## Initializes the coordinator with an optional [onRequestExit] callback.
	replace Function is init(Function() is onRequestExit: local Function(){}){
		:onRequestExit: onRequestExit;
		imageEffectStack:add(effect: imgBrightFx as ImageEffect);
		imageEffectStack:add(effect: imgContrastFx as ImageEffect);
		imageEffectStack:add(effect: imgBlurFx as ImageEffect);
	}

	replace Function of String is windowTitle(){
		return 'SpecMedia';
	}

	replace Function of BoolEmitter is fileOpenEm(){ return openDlgEm; }
	replace Function of IntEmitter is tabsRevision(){ return tabsRevEm; }
	Function of Array of MediaTabEntry is mediaTabs(){ return tabs; }
	replace Function of Array of String is tabTitles(){
		local Array of String is titles: Array(['Codecs']);
		each tabs { (MediaTabEntry is entry)
			titles:add(item: entry:title);
		}
		titles;
	}
	replace Function of IntEmitter is activeTabIndex(){ return activeTabEm; }
	replace Function of BoolEmitter is codecsVisible(){ return codecsVisibleEm; }
	replace Function of BoolEmitter is imageVisible(){ return imageVisibleEm; }
	replace Function of BoolEmitter is videoVisible(){ return videoVisibleEm; }
	replace Function of BoolEmitter is audioVisible(){ return audioVisibleEm; }
	replace Function of EnumEmitter of MediaImage is activeImage(){ return activeImageEm; }
	replace Function of FloatEmitter is imageBrightnessPctEm(){ return imgBrightPctEm; }
	replace Function of TextEmitter is imageBrightnessTextEm(){ return imgBrightTextEm; }
	replace Function of FloatEmitter is imageContrastPctEm(){ return imgContrastPctEm; }
	replace Function of TextEmitter is imageContrastTextEm(){ return imgContrastTextEm; }
	replace Function of FloatEmitter is imageBlurPctEm(){ return imgBlurPctEm; }
	replace Function of TextEmitter is imageBlurTextEm(){ return imgBlurTextEm; }
	replace Function of IMediaPlayer is activePlayer(){ return playerProxy; }

	local Function is disposeFilteredImage(){
		if { hasFilteredCanvas } then {
			filteredImageCanvas:dispose();
			filteredImageCanvas: PixelCanvas:EMPTY;
			hasFilteredCanvas: false;
		}
	}

	local Function is refreshActiveImage(){
		if { !sourceImage:valid || sourceImage:width <= 0 || sourceImage:height <= 0 } then {
			activeImageEm:emit(value: MediaImage());
			return;
		}
		if { imageEffectStack:isAllBypassed() } then {
			activeImageEm:emit(value: sourceImage);
			return;
		}
		if { !hasFilteredCanvas || filteredImageCanvas:width != sourceImage:width || filteredImageCanvas:height != sourceImage:height } then {
			disposeFilteredImage();
			filteredImageCanvas: PixelCanvas(width: sourceImage:width, height: sourceImage:height);
			hasFilteredCanvas: true;
		}
		imageEffectStack:applyCopy(src: sourceImage:canvas, dst: filteredImageCanvas);
		local MediaImage is outImg: ();
		outImg:canvas: filteredImageCanvas;
		outImg:width: sourceImage:width;
		outImg:height: sourceImage:height;
		outImg:valid: true;
		activeImageEm:emit(value: outImg);
	}

	replace Function is setImageBrightnessPercent(Float is pct){
		imgBrightFx:setBrightnessPercent(pct: pct);
		local Float is bp: imgBrightFx:brightnessPercent();
		local Int is rounded: (bp + 0.5) as Int;
		imgBrightPctEm:emit(value: bp);
		imgBrightTextEm:emit(value: "Brightness: {{rounded}}%");
		refreshActiveImage();
	}

	replace Function is setImageContrastPercent(Float is pct){
		imgContrastFx:setContrastPercent(pct: pct);
		local Float is cp: imgContrastFx:contrastPercent();
		local Int is rounded: Math:toInt(value: cp + 0.5);
		imgContrastPctEm:emit(value: cp);
		imgContrastTextEm:emit(value: "Contrast: {{rounded}}%");
		refreshActiveImage();
	}

	replace Function is setImageBlurPercent(Float is pct){
		imgBlurFx:setBlurPercent(pct: pct);
		local Float is bl: imgBlurFx:blurPercent();
		local Int is rounded: Math:toInt(value: bl + 0.5);
		imgBlurPctEm:emit(value: bl);
		imgBlurTextEm:emit(value: "Blur: {{rounded}}%");
		refreshActiveImage();
	}

	local Function is syncActiveTab(){
		local Int is idx: activeTabEm:current();
		if { idx <= 0 || idx > tabs:length() } then {
			codecsVisibleEm:emit(value: true);
			imageVisibleEm:emit(value: false);
			videoVisibleEm:emit(value: false);
			audioVisibleEm:emit(value: false);
			playerProxy:setDelegate(next: NoOpMediaPlayer());
			return;
		}
		local MediaTabEntry is entry: tabs:get(index: idx - 1);
		codecsVisibleEm:emit(value: false);
		imageVisibleEm:emit(value: entry:kind == MediaKind:IMAGE);
		videoVisibleEm:emit(value: entry:kind == MediaKind:VIDEO);
		audioVisibleEm:emit(value: entry:kind == MediaKind:AUDIO);
		if { entry:kind == MediaKind:IMAGE } then {
			sourceImage: entry:image;
			refreshActiveImage();
			playerProxy:setDelegate(next: NoOpMediaPlayer());
		} else {
			playerProxy:setDelegate(next: entry:player);
		}
	}

	replace Function is selectTab(Int is index){
		activeTabEm:emit(value: index);
		syncActiveTab();
	}

	replace Function is requestOpen(){
		openDlgEm:emit(value: true);
	}

	replace Function is requestQuit(){
		closeFile();
		onRequestExit();
	}

	replace Function is cancelOpen(){
		openDlgEm:emit(value: false);
	}

	replace Function is closeFile(){
		each tabs { (MediaTabEntry is e)
			if { e:hasPlayer } then { e:player:close(); }
			if { e:image:valid } then { e:image:dispose(); }
		}
		tabs:clear();
		sourceImage: MediaImage();
		disposeFilteredImage();
		playerProxy:setDelegate(next: NoOpMediaPlayer());
		activeImageEm:emit(value: MediaImage());
		activeTabEm:emit(value: 0);
		syncActiveTab();
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
	}

	local Function of String is baseFileName(String is path){
		local Array of String is parts: path:replaceAll(search: '\\', replacement: '/'):split(delimiter: '/');
		if { parts:length() == 0 } then { return path; }
		local String is name: parts:get(index: parts:length() - 1, default: path);
		return if({ name == '' }, { path }, { name });
	}

	local Function of MediaTabEntry is openStreamTab(String is baseName, String is lib, String is path, MediaKind is kind){
		local MediaStream is st: MediaStream:open(lib: lib, path: path, appName: 'specmedia');
		if { !st:isOpen() } then { return MediaTabEntry(); }
		local MediaPlayerController is ctrl: (stream: st);
		return MediaTabEntry(
			title: "{{baseName}} ({{lib}})",
			kind: kind,
			hasPlayer: true,
			player: ctrl as IMediaPlayer
		);
	}

	replace Function is openPaths(Array of String is paths){
		if { paths:length() > 0 } then {
			openPath(path: paths:get(index: 0));
		} else {
			cancelOpen();
		}
	}

	replace Function is openPath(String is path){
		openDlgEm:emit(value: false);
		if { path:trim() == '' } then { return; }

		local String is baseName: baseFileName(path: path);
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		local Array of MediaTabEntry is opened: Array();
		each libs { (String is lib)
			local MediaCapabilities is caps: MediaRegistry:shared:probeFile(lib: lib, path: path, appName: 'specmedia');
			if { caps:video } then {
				local MediaTabEntry is entry: openStreamTab(baseName: baseName, lib: lib, path: path, kind: MediaKind:VIDEO);
				if { entry:hasPlayer } then { opened:add(item: entry); }
			} else if { caps:audio } then {
				local MediaTabEntry is entry: openStreamTab(baseName: baseName, lib: lib, path: path, kind: MediaKind:AUDIO);
				if { entry:hasPlayer } then { opened:add(item: entry); }
			} else if { caps:image } then {
				local MediaImage is img: MediaImage:decode(lib: lib, path: path, appName: 'specmedia');
				if { img:valid } then {
					opened:add(item: MediaTabEntry(
						title: "{{baseName}} ({{lib}})",
						kind: MediaKind:IMAGE,
						image: img
					));
				}
			}
		}
		if { opened:length() == 0 } then { return; }
		closeFile();
		each opened { (MediaTabEntry is entry)
			tabs:add(item: entry);
		}
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
		activeTabEm:emit(value: 1);
		syncActiveTab();
	}

	local Function of CodecTreeItem is buildKindItem(String is lib, MediaCodecKind is kind, String is keyTag, String is label){
		local Array of String is codecs: MediaRegistry:shared:supportedCodecs(lib: lib, kind: kind, appName: 'specmedia');
		local Array of CodecTreeItem is children: Array();
		each codecs { (String is c)
			children:add(item: CodecTreeItem(id: "{{lib}}/{{keyTag}}/{{c}}", label: c));
		}
		if { children:length() == 0 } then {
			children:add(item: CodecTreeItem(id: "{{lib}}/{{keyTag}}/none", label: '(none)'));
		}
		return CodecTreeItem(
			id: "{{lib}}/{{keyTag}}",
			label: "{{label}} ({{codecs:length()}})",
			expanded: false,
			children: children
		);
	}

	replace Function of Array of CodecTreeItem is codecTreeItems(){
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		local Array of CodecTreeItem is roots: Array();
		each libs { (String is lib)
			local Array of CodecTreeItem is kinds: Array([
				buildKindItem(lib: lib, kind: MediaCodecKind:AUDIO, keyTag: 'audio', label: 'Audio'),
				buildKindItem(lib: lib, kind: MediaCodecKind:VIDEO, keyTag: 'video', label: 'Video'),
				buildKindItem(lib: lib, kind: MediaCodecKind:IMAGE, keyTag: 'image', label: 'Image')
			]);
			roots:add(item: CodecTreeItem(
				id: lib,
				label: lib,
				expanded: true,
				children: kinds
			));
		}
		if { roots:length() == 0 } then {
			roots:add(item: CodecTreeItem(id: 'none', label: 'No third-party media libraries linked'));
		}
		return roots;
	}
}
