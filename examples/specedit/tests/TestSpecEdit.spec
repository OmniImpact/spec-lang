#! specunit: suite

Class of SpecUnitTest is TestSpecEdit{
	replace [String] is namespace: ['specedit', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'suit', SuitApp],
		['specedit', 'model', [EditorModel, SettingsModel]],
		['specedit', 'util', [SpecEditStrings, SettingsCategory]],
		['specedit', 'viewmodel', [AboutViewModel, EditorViewModel]],
		['specedit', 'view', EditorView]
	];

	Function is testStringsAndCategories(){
		Assert:areEqualString('appearance', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:APPEARANCE));
		Assert:areEqualString('locations', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:LOCATIONS));
		Assert:areEqualString('interface', SpecEditStrings:settingsCategoryRoute(cat: SettingsCategory:INTERFACE));
		Assert:areEqualInt(2, SpecEditStrings:settingsCategoryIndex(routeName: 'interface'));
		Assert:areEqualString('SpecEdit.spec', SpecEditStrings:baseName(path: '/home/user/SpecEdit.spec', fallback: 'Untitled'));
		Assert:areEqualString('Untitled', SpecEditStrings:baseName(path: '', fallback: 'Untitled'));
	}

	Function is testEditorViewModelMultiTabLifecycle(){
		local EditorViewModel is vm: EditorViewModel();
		Assert:isFalse(vm:hasOpenDocument());
		Assert:areEqualInt(0, vm:documents:length());

		vm:newDocument();
		Assert:isTrue(vm:hasOpenDocument());
		Assert:areEqualInt(1, vm:documents:length());
		Assert:areEqualInt(0, vm:activeDocIdx);

		vm:model:undoHistory:cursor: 1;
		vm:onDocumentEdited(text: 'hello spec');
		Assert:isTrue(vm:model:dirty);
		Assert:areEqualString('hello spec', vm:model:text);

		vm:newDocument();
		Assert:areEqualInt(2, vm:documents:length());
		Assert:areEqualInt(1, vm:activeDocIdx);

		vm:reorderTab(fromIdx: 1, toIdx: 0);
		Assert:areEqualInt(0, vm:activeDocIdx);

		# Shortcut Ctrl+N opens a third tab
		Assert:isTrue(vm:handleShortcut(key: 110, ctrl: true, shift: false));
		Assert:areEqualInt(3, vm:documents:length());
	}

	Function is testAboutViewModelStats(){
		local AboutViewModel is avm: AboutViewModel();
		Assert:isFalse(avm:open:current());
		avm:requestOpen();
		Assert:isTrue(avm:open:current());
		Assert:isTrue(avm:processStatsText:current():contains(needle: 'PID '));
	}

	Function is testHeadlessEditorViewRenders(){
		local EditorViewModel is vm: EditorViewModel();
		local SuitApp is app: EditorView(vm: vm):build();
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
