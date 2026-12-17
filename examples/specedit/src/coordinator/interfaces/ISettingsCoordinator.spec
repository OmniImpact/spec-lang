#! Package specedit:coordinator:interfaces
#! Interface contract driving [SettingsDialogView] and its category section views.

Interface is ISettingsCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]]
	];

	## Reactive emitters for dialog visibility, navigation, appearance, locations, and interface defaults.
	Function of BoolEmitter is getOpen();
	Function of TextEmitter is getSelectedRoute();
	Function of IntEmitter is getSelectedCategoryIdx();
	Function of IntEmitter is getThemePresetIdx();
	Function of IntEmitter is getZoomPresetIdx();
	Function of FloatEmitter is getDocTextDeltaPt();
	Function of FloatEmitter is getBaseTextPt();
	Function of BoolEmitter is getDefaultMonospace();
	Function of BoolEmitter is getDefaultWrap();
	Function of BoolEmitter is getDefaultShowFileTree();
	Function of FloatEmitter is getUndoLimit();
	Function of StringListEmitter is getPinnedLabels();
	Function of BoolEmitter is getCanRemoveSelectedPinned();

	## Static option labels computed by the coordinator.
	Function of Array of String is categoryLabels();
	Function of Array of String is themeLabels();
	Function of Array of String is zoomLabels();

	## User intents.
	Function is openSettings();
	Function is closeSettings();
	Function is onDialogTick(Int is nowMs);
	Function is selectCategoryByIndex(Int is idx);
	Function is selectThemeByIndex(Int is idx);
	Function is selectZoomByIndex(Int is idx);
	Function is setDocTextDelta(Float is nextVal);
	Function is resetDocTextDelta();
	Function is setBaseTextPt(Float is nextVal);
	Function is resetBaseTextPt();
	Function is resetAppearance();
	Function is onDefaultMonoChanged(Boolean is next);
	Function is onDefaultWrapChanged(Boolean is next);
	Function is onDefaultShowTreeChanged(Boolean is next);
	Function is setUndoLimitFloat(Float is nextVal);
	Function is resetUndoLimit();
	Function is pinCurrentDirectory();
	Function is requestAddLocation();
	Function is selectPinned(Int is idx);
	Function is movePinned(Int is fromIdx, Int is toIdx);
	Function is removeSelectedPinned();
}
