#! Package specterm:coordinator:interfaces
#! Cohesive CIMV application coordinator interface for [SpecTerm] tab lifecycle,
#! theme/scale/font synchronization, and per-tab terminal state toggles.

Interface is ISpecTermCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]]
	];

	## Returns the number of open shell tabs.
	Function of Int is tabCount();

	## Returns the clamped active tab index.
	Function of Int is activeTabIndex();

	## Returns the title of the tab at [idx] (empty if out of bounds).
	Function of String is tabTitle(Int is idx);

	## Returns the active Suit [Theme].
	Function of Theme is activeTheme();

	## Returns `true` when the dark theme is active.
	Function of Boolean is isDarkTheme();

	## Returns the current UI scale multiplier.
	Function of Float is activeUiScale();

	## Returns the current terminal font size in points.
	Function of Float is activeFontPt();

	## Spawns a new shell tab, optionally starting its PTY immediately.
	Function is spawnShellTab(Boolean is startNow, ThreadScope is scope, SuitApp is app);

	## Selects tab [idx] and focuses its terminal view.
	Function is selectTab(Int is idx);

	## Moves the tab at [fromIdx] to [toIdx].
	Function is reorderTab(Int is fromIdx, Int is toIdx);

	## Renames the tab at [idx] to [nextTitle].
	Function is renameTab(Int is idx, String is nextTitle);

	## Closes the tab at [idx]; returns `true` when the last tab closed (app should stop).
	Function of Boolean is closeTab(Int is idx);

	## Applies [preset] across all tabs and updates app theme.
	Function is applyThemePreset(ThemePreset is preset);

	## Applies UI [scale] across all tabs and updates app theme.
	Function is applyUiScale(Float is scale);

	## Applies terminal font size [pt] across all tabs.
	Function is applyFontPt(Float is pt);

	## Adjusts terminal font size by [delta] across all tabs.
	Function is adjustFontPt(Float is delta);

	## Toggles Scroll Lock on the active tab.
	Function is toggleScrollLock();

	## Toggles Insert/Overwrite mode on the active tab.
	Function is toggleOverwriteMode();

	## Removes keyboard focus from all terminal views.
	Function is unfocusAllTabs();

	## Restores keyboard focus to the active terminal view.
	Function is focusActiveTab();

	## Polls all tabs for PTY output and syncs the status bar; returns `true` when any tab updated.
	Function of Boolean is pollAllTabs();

	## Starts the initial tab's PTY on [scope] and [app].
	Function is startInitialTab(ThreadScope is scope, SuitApp is app);

	## Terminates all open tab PTY sessions.
	Function is shutdownAll();
}
