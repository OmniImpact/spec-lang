#! Package specifide:model
#! Grouped menu callback descriptors passed to [IdeMenuController:buildMenus].

## Carries action callbacks grouped by top-level menu to keep menu builder signatures narrow.
Class is IdeMenuActions{
	replace [String] is namespace: ['specifide', 'model'];

	Function() is onOpenProject: local Function(){};
	Function() is onCloseProject: local Function(){};
	Function() is onSave: local Function(){};
	Function() is onSaveAs: local Function(){};
	Function() is onSettings: local Function(){};
	Function() is onQuit: local Function(){};

	Function() is onUndo: local Function(){};
	Function() is onRedo: local Function(){};
	Function() is onUndoHistory: local Function(){};
	Function() is onCopy: local Function(){};
	Function() is onCut: local Function(){};
	Function() is onPaste: local Function(){};
	Function() is onSelectAll: local Function(){};
	Function() is onFind: local Function(){};
	Function() is onReplace: local Function(){};

	Function() is onToggleWrap: local Function(){};
	Function() is onToggleLineNums: local Function(){};
	Function() is onToggleMono: local Function(){};

	Function() is onRun: local Function(){};
	Function() is onBuild: local Function(){};
	Function() is onTest: local Function(){};
	Function() is onLint: local Function(){};
	Function() is onClean: local Function(){};
	Function() is onEditRunConfigs: local Function(){};
	Function() is onNewTerminal: local Function(){};

	Function() is onDebug: local Function(){};
	Function() is onDebugContinue: local Function(){};
	Function() is onDebugStepOver: local Function(){};
	Function() is onDebugStepIn: local Function(){};
	Function() is onDebugStepOut: local Function(){};
	Function() is onDebugStop: local Function(){};

	Function() is onAbout: local Function(){};
}
