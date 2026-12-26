#! Package specinstaller:coordinator:interfaces
#! Narrow UI contract binding all declarative `specinstaller` wizard views to [InstallerCoordinator].

## Reactive contract for the Overview, Confirm, Browse, Progress, and Results wizard screens.
Interface is IInstallerCoordinator{
	replace [String] is namespace: ['specinstaller', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]],
		['specinstaller', 'model', StepRow]
	];

	## Active route name for [NavStack] (`'overview'`, `'confirm'`, `'browse'`, `'progress'`, `'results'`).
	TextEmitter is activeRoute;

	## Wizard breadcrumb bar state (4 steps: Overview -> Confirm/Select Location -> Action -> Outcome).
	TextEmitter is crumb1;
	TextEmitter is crumb2;
	TextEmitter is crumb3;
	TextEmitter is crumb4;
	BoolEmitter is crumb1Active;
	BoolEmitter is crumb2Active;
	BoolEmitter is crumb3Active;
	BoolEmitter is crumb4Active;
	BoolEmitter is crumb1Muted;
	BoolEmitter is crumb2Muted;
	BoolEmitter is crumb3Muted;
	BoolEmitter is crumb4Muted;

	## Persistent footer bar & theme toggle state.
	TextEmitter is footerAppLabel;
	EnumEmitter of ThemePreset is themePreset;
	BoolEmitter is isDarkTheme;
	BoolEmitter is isLightTheme;

	## Overview screen state.
	TextEmitter is appTitle;
	TextEmitter is appDescription;
	TextEmitter is appIconSvg;
	BoolEmitter is hasAppIcon;
	TextEmitter is installedBadge;
	TextEmitter is installerVersionPill;
	StringListEmitter is scopeOptions;
	IntEmitter is scopeIndex;
	TextEmitter is installedVersion;
	TextEmitter is installedBuildDate;
	TextEmitter is installerVersion;
	TextEmitter is installerBuildDate;
	TextEmitter is buildComparison;
	TextEmitter is customDirLabel;
	BoolEmitter is showConfigButton;
	TextEmitter is primaryActionLabel;
	BoolEmitter is showUninstall;

	## Confirm screen state.
	TextEmitter is confirmTitle;
	TextEmitter is confirmActionLabel;
	TextEmitter is confirmScopeLabel;
	TextEmitter is confirmTargetPath;
	TextEmitter is confirmVersionSummary;
	TextEmitter is confirmNotice;
	BoolEmitter is confirmNoticeVisible;
	TextEmitter is confirmButtonLabel;
	BoolEmitter is confirmActionsVisible;
	BoolEmitter is closePromptVisible;
	TextEmitter is closePromptTitle;
	TextEmitter is closePromptMessage;

	## Browse screen state.
	TextEmitter is browseTitle;
	TextEmitter is browseConfirmLabel;
	TextEmitter is browseInitialDir;

	## Progress screen state.
	TextEmitter is progressHeader;
	TextEmitter is progressSubtitle;
	FloatEmitter is progressValue;
	BoolEmitter is progressFinished;
	ListEmitter of StepRow is stepRows;

	## Results screen state.
	TextEmitter is resultBadge;
	TextEmitter is resultTitle;
	TextEmitter is resultSummary;
	TextEmitter is resultPath;
	BoolEmitter is hasResultPath;
	BoolEmitter is canLaunch;
	BoolEmitter is canOpenFolder;
	TextEmitter is launchButtonLabel;

	## View event handlers.
	Function is onScopeChange(Int is idx);
	Function is openInstallDirConfig();
	Function is openExtractStandalone();
	Function is onBrowseConfirm(String is path);
	Function is onBrowseCancel();
	Function is runPrimaryAction();
	Function is runUninstall();
	Function is confirmPendingAction();
	Function is cancelConfirmAction();
	Function is confirmCloseRunningApp();
	Function is cancelCloseRunningApp();
	Function is openResultsScreen();
	Function is launchApp();
	Function is openExtractedFolder();
	Function of String is sunIcon();
	Function of String is moonIcon();
	Function is toggleTheme();
	Function is setUiCallbacks(Function is onClose, Function is onRedraw, Function is spawner);
	Function is closeWindow();
}
