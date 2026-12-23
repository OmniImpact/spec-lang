#! Package specmedia:coordinator:interfaces
#! Capability contract driving [SpecMediaView].

## Interface driving [SpecMediaView] to display loaded media libraries, menus, and media tabs.
Interface is ISpecMediaCoordinator{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'media', MediaImage],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['specmedia', 'model', CodecTreeItem],
		['specmedia', 'coordinator', 'interfaces', IMediaPlayer]
	];

	## Returns the window title.
	Function of String is windowTitle();

	## Builds the root [CodecTreeItem] hierarchy of loaded media libraries and codecs.
	Function of Array of CodecTreeItem is codecTreeItems();

	## Emits whether the Open File dialog is visible.
	Function of BoolEmitter is fileOpenEm();

	## Emits a revision counter whenever opened media tabs change.
	Function of IntEmitter is tabsRevision();

	## Returns the ordered tab title labels (`Codecs` followed by opened tabs).
	Function of Array of String is tabTitles();

	## Emits the active tab index.
	Function of IntEmitter is activeTabIndex();

	## Emits whether the Codecs tab page is visible.
	Function of BoolEmitter is codecsVisible();

	## Emits whether the Image tab page is visible.
	Function of BoolEmitter is imageVisible();

	## Emits whether the Video tab page is visible.
	Function of BoolEmitter is videoVisible();

	## Emits whether the Audio tab page is visible.
	Function of BoolEmitter is audioVisible();

	## Emits the currently active [MediaImage] for the Image tab.
	Function of EnumEmitter of MediaImage is activeImage();

	## Emits current image brightness percentage (`0..100`, default `50`).
	Function of FloatEmitter is imageBrightnessPctEm();

	## Emits formatted image brightness label text.
	Function of TextEmitter is imageBrightnessTextEm();

	## Emits current image contrast percentage (`0..100`, default `50`).
	Function of FloatEmitter is imageContrastPctEm();

	## Emits formatted image contrast label text.
	Function of TextEmitter is imageContrastTextEm();

	## Emits current image Gaussian blur percentage (`0..100`, default `0`).
	Function of FloatEmitter is imageBlurPctEm();

	## Emits formatted image Gaussian blur label text.
	Function of TextEmitter is imageBlurTextEm();

	## Sets image brightness percentage (`0..100`, `50` = neutral).
	Function is setImageBrightnessPercent(Float is pct);

	## Sets image contrast percentage (`0..100`, `50` = neutral).
	Function is setImageContrastPercent(Float is pct);

	## Sets image Gaussian blur percentage (`0..100`, `0` = off).
	Function is setImageBlurPercent(Float is pct);

	## Returns the active [IMediaPlayer] proxy for Video and Audio tabs.
	Function of IMediaPlayer is activePlayer();

	## Selects tab at [index].
	Function is selectTab(Int is index);

	## Opens [path] and creates one tab per supporting decoder.
	Function is openPath(String is path);

	## Opens the first selected path from [paths], or cancels if empty.
	Function is openPaths(Array of String is paths);

	## Opens the open-file dialog.
	Function is requestOpen();

	## Cancels the open-file dialog.
	Function is cancelOpen();

	## Closes the currently opened file and its tabs.
	Function is closeFile();

	## Closes open media and requests application exit.
	Function is requestQuit();
}
