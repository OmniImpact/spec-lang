#! Package specterm:coordinator:interfaces
#! Cohesive CIMV application coordinator interface for [SpecTerm] tab lifecycle,
#! reactive state emitters, theme/scale/font synchronization, and per-tab terminal toggles.

Interface is ISpecTermCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'struct', Array],
		['specterm', 'coordinator', 'interfaces', ITerminalSessionCoordinator]
	];

	## Reactive list of tab titles in display order.
	Function of StringListEmitter is tabTitles();

	## Reactive list of stable tab IDs (as strings) for view reconciliation.
	Function of StringListEmitter is tabIds();

	## Reactive active tab index.
	Function of IntEmitter is activeTab();

	## Reactive keyboard focus state for the active terminal view.
	Function of BoolEmitter is terminalFocused();

	## Reactive Scroll Lock state for the active tab.
	Function of BoolEmitter is scrollLocked();

	## Reactive Insert/Overwrite mode state for the active tab (`true` = Overwrite).
	Function of BoolEmitter is overwriteMode();

	## Reactive status bar mode label (`INS` or `OVR`).
	Function of TextEmitter is insertModeLabel();

	## Reactive status bar dimensions and cursor summary.
	Function of TextEmitter is statusSummary();

	## Reactive dark-theme state (`true` = Dark, `false` = Light).
	Function of BoolEmitter is darkTheme();

	## Reactive UI scale multiplier.
	Function of FloatEmitter is uiScale();

	## Reactive terminal font size in points.
	Function of FloatEmitter is fontPt();

	## Reactive About dialog open state.
	Function of BoolEmitter is aboutOpen();

	## Reactive tab-rename popover open state.
	Function of BoolEmitter is renameOpen();

	## Reactive tab-rename input text.
	Function of TextEmitter is renameText();

	## Converts [tabTitles] list into an [Array] for [TabBar].
	Function of Array of String is tabTitleArray();

	## Returns the number of open shell tabs.
	Function of Int is tabCount();

	## Returns the clamped active tab index.
	Function of Int is activeTabIndex();

	## Returns the title of the tab at [idx] (empty if out of bounds).
	Function of String is tabTitle(Int is idx);

	## Returns the stable ID of the tab at [idx] (`-1` if out of bounds).
	Function of Int is tabIdAt(Int is idx);

	## Returns the session coordinator for the tab at [idx].
	Function of ITerminalSessionCoordinator is sessionAt(Int is idx);

	## Returns `true` when the dark theme is active.
	Function of Boolean is isDarkTheme();

	## Returns the current UI scale multiplier.
	Function of Float is activeUiScale();

	## Returns the current terminal font size in points.
	Function of Float is activeFontPt();

	## Spawns a new shell tab, optionally starting its PTY immediately.
	Function is spawnShellTab(Boolean is startNow);

	## Spawns and immediately starts a new shell tab.
	Function is spawnNewShellTab();

	## Selects tab [idx] and focuses its terminal view.
	Function is selectTab(Int is idx);

	## Moves the tab at [fromIdx] to [toIdx].
	Function is reorderTab(Int is fromIdx, Int is toIdx);

	## Renames the tab at [idx] to [nextTitle].
	Function is renameTab(Int is idx, String is nextTitle);

	## Closes the tab at [idx]; returns `true` when the last tab closed (app should stop).
	Function of Boolean is closeTab(Int is idx);

	## Closes the tab at [idx] and requests host stop if it was the last tab.
	Function is closeTabOrStop(Int is idx);

	## Applies [preset] across all tabs and emits theme state.
	Function is applyThemePreset(ThemePreset is preset);

	## Applies the Light theme preset across all tabs.
	Function is selectLightTheme();

	## Applies the Dark theme preset across all tabs.
	Function is selectDarkTheme();

	## Applies UI [scale] across all tabs and emits scale state.
	Function is applyUiScale(Float is scale);

	## Applies terminal font size [pt] across all tabs and emits font state.
	Function is applyFontPt(Float is pt);

	## Adjusts terminal font size by [delta] across all tabs.
	Function is adjustFontPt(Float is delta);

	## Resets terminal font size to the default across all tabs.
	Function is resetFontPt();

	## Increases terminal font size by 1pt across all tabs.
	Function is increaseFontPt();

	## Decreases terminal font size by 1pt across all tabs.
	Function is decreaseFontPt();

	## Toggles Scroll Lock on the active tab.
	Function is toggleScrollLock();

	## Toggles Insert/Overwrite mode on the active tab.
	Function is toggleOverwriteMode();

	## Removes keyboard focus from all terminal views.
	Function is unfocusAllTabs();

	## Restores keyboard focus to the active terminal view.
	Function is focusActiveTab();

	## Opens the About dialog and unfocuses terminals.
	Function is openAbout();

	## Closes the About dialog and restores terminal focus.
	Function is closeAbout();

	## Requests application exit via [ITermHost].
	Function is requestExit();

	## Requests a UI redraw via [ITermHost].
	Function is requestRedraw();

	## Polls all tabs for PTY output and syncs status emitters; returns `true` when any tab updated.
	Function of Boolean is pollAllTabs();

	## Refreshes status bar emitters from the active tab's buffer and mode flags.
	Function is syncStatus();

	## Starts the initial tab's PTY session.
	Function is startInitialTab();

	## Terminates all open tab PTY sessions.
	Function is shutdownAll();

	## Detaches the host adapter and PTY factory for teardown.
	Function is clearHost();

	## Opens the rename popover for tab [idx] pre-filled with [currentTitle].
	Function is startRenameTab(Int is idx, String is currentTitle);

	## Commits [nextTitle] for the active rename target tab and closes the popover.
	Function is commitRename(String is nextTitle);

	## Cancels tab renaming and closes the popover.
	Function is cancelRename();

	## Handles rename popover open-state changes.
	Function is onRenameOpenChange(Boolean is isOpen);
}
