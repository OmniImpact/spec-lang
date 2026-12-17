#! Package specwidgets:coordinator
#! In-process coordinator for the Run-mode borderless, backgroundless widget preview window.

## Holds the live [WidgetDoc] and controllable text overrides for [WidgetPreviewScrap].
Class of IWidgetRunnerCoordinator is WidgetRunnerCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', IntEmitter],
		['specwidgets', 'model', WidgetDoc],
		['specwidgets', 'util', WidgetRenderer],
		['specwidgets', 'coordinator', 'interfaces', IWidgetRunnerCoordinator]
	];

	local IntEmitter is revEm: (initial: 1);
	local WidgetDoc is doc: ();
	local Map of String is texts: Map();

	replace Function is init(WidgetDoc is doc){
		:doc: doc;
	}

	## Updates the live [WidgetDoc] and triggers a repaint.
	Function is syncDoc(WidgetDoc is nextDoc){
		doc: nextDoc;
		revEm:emit(value: revEm:current() + 1);
	}

	## Updates a controllable text override for [key] and triggers a repaint.
	Function is setTextOverride(String is key, String is value){
		texts:set(key: key, value: value);
		revEm:emit(value: revEm:current() + 1);
	}

	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of WidgetDoc is currentDoc(){ return doc; }
	replace Function of Int is docWidthPt(){ return doc:widthPt; }
	replace Function of Int is docHeightPt(){ return doc:heightPt; }
	replace Function of Array of Float is shadowMarginsPt(){ return WidgetRenderer:shadowMarginsPt(doc: doc); }
	replace Function of Map of String is textOverrides(){ return texts; }

	replace Function of Boolean is pollActive(){
		return true;
	}
}
