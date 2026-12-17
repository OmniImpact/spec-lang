#! Package specterm:coordinator
#! CIMV application coordinator for [SpecTerm]: owns [TermTabModel] lifecycle, ordering,
#! rename, theme/scale/font propagation, reactive emitters, and PTY polling via [ITermHost]/[IPtyPort].

Class of ISpecTermCoordinator is SpecTermCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'wardrobe', 'terminal', TerminalBuffer],
		['specterm', 'model', [TermSettings, TermTabModel]],
		['specterm', 'coordinator', TerminalSessionCoordinator],
		['specterm', 'coordinator', 'interfaces', [IPtyPort, ISpecTermCoordinator, ITermHost, ITerminalSessionCoordinator, NoOpPtyPort, NoOpTermHost]],
		['specterm', 'util', TermStrings]
	];

	Array of TermTabModel is tabs: Array();
	Array of ITerminalSessionCoordinator is sessions: Array();
	local Int is nextTabNum: 1;
	local Int is nextTabId: 1;
	local Int is selectedIdx: 0;
	ITermHost is host: NoOpTermHost();
	Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); };

	StringListEmitter is tabTitlesEmitter: (initial: []);
	StringListEmitter is tabIdsEmitter: (initial: []);
	IntEmitter is activeTabEmitter: (initial: 0);
	BoolEmitter is terminalFocusedEmitter: (initial: true);
	BoolEmitter is scrollLockedEmitter: (initial: false);
	BoolEmitter is overwriteModeEmitter: (initial: false);
	TextEmitter is insertModeLabelEmitter: (initial: TermStrings:STATUS_INSERT);
	TextEmitter is statusSummaryEmitter: (initial: '');
	BoolEmitter is darkThemeEmitter: (initial: true);
	BoolEmitter is renameOpenEmitter: (initial: false);
	TextEmitter is renameTextEmitter: (initial: '');
	local Int is renameTargetIdx: -1;
	FloatEmitter is uiScaleEmitter: (initial: TermSettings:DEFAULT_SCALE);
	FloatEmitter is fontPtEmitter: (initial: TermSettings:DEFAULT_FONT_PT);
	BoolEmitter is aboutOpenEmitter: (initial: false);

	## Initializes a [SpecTermCoordinator] with optional [host] and [ptyFactory] ports.
	replace Function is init(
		ITermHost is host: NoOpTermHost(),
		Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); }
	){
		:host: host;
		:ptyFactory: ptyFactory;
	}

	replace Function of StringListEmitter is tabTitles(){ return tabTitlesEmitter; }
	replace Function of StringListEmitter is tabIds(){ return tabIdsEmitter; }
	replace Function of IntEmitter is activeTab(){ return activeTabEmitter; }
	replace Function of BoolEmitter is terminalFocused(){ return terminalFocusedEmitter; }
	replace Function of BoolEmitter is scrollLocked(){ return scrollLockedEmitter; }
	replace Function of BoolEmitter is overwriteMode(){ return overwriteModeEmitter; }
	replace Function of TextEmitter is insertModeLabel(){ return insertModeLabelEmitter; }
	replace Function of TextEmitter is statusSummary(){ return statusSummaryEmitter; }
	replace Function of BoolEmitter is darkTheme(){ return darkThemeEmitter; }
	replace Function of FloatEmitter is uiScale(){ return uiScaleEmitter; }
	replace Function of FloatEmitter is fontPt(){ return fontPtEmitter; }
	replace Function of BoolEmitter is aboutOpen(){ return aboutOpenEmitter; }

	replace Function of Int is tabCount(){ return tabs:length(); }

	replace Function of Int is activeTabIndex(){
		if { selectedIdx < 0 || selectedIdx >= tabs:length() } then { return 0; }
		return selectedIdx;
	}

	replace Function of String is tabTitle(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return ''; }
		return tabs:get(index: idx):title;
	}

	replace Function of Int is tabIdAt(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return -1; }
		return tabs:get(index: idx):id;
	}

	replace Function of ITerminalSessionCoordinator is sessionAt(Int is idx){
		if { idx < 0 || idx >= sessions:length() } then { return TerminalSessionCoordinator(); }
		return sessions:get(index: idx);
	}

	replace Function of Boolean is isDarkTheme(){
		if { sessions:length() > 0 } then { return sessions:get(index: activeTabIndex()):isDarkTheme(); }
		return true;
	}

	replace Function of Float is activeUiScale(){
		if { sessions:length() > 0 } then { return sessions:get(index: activeTabIndex()):getUiScale(); }
		return TermSettings:DEFAULT_SCALE;
	}

	replace Function of Float is activeFontPt(){
		if { sessions:length() > 0 } then { return sessions:get(index: activeTabIndex()):getFontPt(); }
		return TermSettings:DEFAULT_FONT_PT;
	}

	local Function is syncStatusBar(){
		if { tabs:length() > 0 } then {
			local Int is sel: activeTabIndex();
			local TermTabModel is cur: tabs:get(index: sel);
			local TerminalBuffer is buf: sessions:get(index: sel):getBuffer();
			local Int is curRow: buf:cursorRow + 1;
			local Int is curCol: buf:cursorCol + 1;
			statusSummaryEmitter:emit(value: "Rows: {{buf:rows}}  Cols: {{buf:cols}}   ·   Row {{curRow}}, Col {{curCol}}");
			scrollLockedEmitter:emit(value: cur:scrollLocked);
			overwriteModeEmitter:emit(value: cur:overwriteMode);
			insertModeLabelEmitter:emit(value: if({ cur:overwriteMode }, { TermStrings:STATUS_OVERWRITE }, { TermStrings:STATUS_INSERT }));
		}
	}

	local Function is syncSettingsEmitters(){
		darkThemeEmitter:emit(value: isDarkTheme());
		uiScaleEmitter:emit(value: activeUiScale());
		fontPtEmitter:emit(value: activeFontPt());
	}

	local Function is refreshTabsState(Int is nextSel){
		local Int is sel: nextSel;
		if { sel >= tabs:length() } then { sel: tabs:length() - 1; }
		if { sel < 0 } then { sel: 0; }
		selectedIdx: sel;

		local [String] is titles: [];
		local [String] is ids: [];
		times tabs:length() { (Int is i)
			local TermTabModel is t: tabs:get(index: i);
			titles:push(item: t:title);
			ids:push(item: "{{t:id}}");
		}
		tabIdsEmitter:emit(value: ids);
		tabTitlesEmitter:emit(value: titles);
		activeTabEmitter:emit(value: sel);
		terminalFocusedEmitter:emit(value: true);
		syncStatusBar();
	}

	## Adds a new tab without starting a PTY (used by tests and initial setup).
	Function is addShellTab(){
		local Function of IPtyPort() is factory: ptyFactory;
		local ITerminalSessionCoordinator is tabCoord: TerminalSessionCoordinator(ptyPort: factory(), host: host);
		local String is title: "{{TermStrings:TAB_SHELL_PREFIX}}{{nextTabNum}}";
		local Int is id: nextTabId;
		nextTabNum: nextTabNum + 1;
		nextTabId: nextTabId + 1;

		tabs:add(item: TermTabModel(id: id, title: title));
		sessions:add(item: tabCoord);
		if { tabs:length() == 1 } then {
			syncSettingsEmitters();
		}
		refreshTabsState(nextSel: tabs:length() - 1);
	}

	replace Function is spawnShellTab(Boolean is startNow){
		addShellTab();
		if { startNow && sessions:length() > 0 } then {
			sessions:get(index: sessions:length() - 1):start();
			host:requestUiRedraw();
		}
	}

	replace Function is spawnNewShellTab(){
		spawnShellTab(startNow: true);
	}

	replace Function is selectTab(Int is idx){
		if { idx >= 0 && idx < tabs:length() } then {
			refreshTabsState(nextSel: idx);
			host:requestUiRedraw();
		}
	}

	replace Function is reorderTab(Int is fromIdx, Int is toIdx){
		if { fromIdx >= 0 && fromIdx < tabs:length() && toIdx >= 0 && toIdx < tabs:length() && fromIdx != toIdx } then {
			local TermTabModel is mvTab: tabs:get(index: fromIdx);
			local ITerminalSessionCoordinator is mvSession: sessions:get(index: fromIdx);
			if { fromIdx < toIdx } then {
				range fromIdx toIdx { (Int is k)
					tabs:set(index: k, item: tabs:get(index: k + 1));
					sessions:set(index: k, item: sessions:get(index: k + 1));
				}
			} else {
				downto fromIdx (toIdx + 1) { (Int is k)
					tabs:set(index: k, item: tabs:get(index: k - 1));
					sessions:set(index: k, item: sessions:get(index: k - 1));
				}
			}
			tabs:set(index: toIdx, item: mvTab);
			sessions:set(index: toIdx, item: mvSession);
			refreshTabsState(nextSel: toIdx);
			host:requestUiRedraw();
		}
	}

	replace Function is renameTab(Int is idx, String is nextTitle){
		if { idx >= 0 && idx < tabs:length() } then {
			tabs:get(index: idx):title: nextTitle;
			refreshTabsState(nextSel: selectedIdx);
			host:requestUiRedraw();
		}
	}

	replace Function of Boolean is closeTab(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return false; }
		if { tabs:length() <= 1 } then { return true; }
		sessions:get(index: idx):shutdown();
		local Array of TermTabModel is keptTabs: Array();
		local Array of ITerminalSessionCoordinator is keptSessions: Array();
		times tabs:length() { (Int is i)
			if { i != idx } then {
				keptTabs:add(item: tabs:get(index: i));
				keptSessions:add(item: sessions:get(index: i));
			}
		}
		tabs: keptTabs;
		sessions: keptSessions;
		local Int is nextSel: if({ idx >= tabs:length() }, { tabs:length() - 1 }, { idx });
		refreshTabsState(nextSel: nextSel);
		host:requestUiRedraw();
		return false;
	}

	replace Function is closeTabOrStop(Int is idx){
		if { closeTab(idx: idx) } then {
			host:requestStop();
		}
	}

	replace Function is applyThemePreset(ThemePreset is preset){
		times sessions:length() { (Int is i)
			sessions:get(index: i):applyThemePreset(preset: preset);
		}
		darkThemeEmitter:emit(value: isDarkTheme());
		host:requestUiRedraw();
	}

	replace Function is applyUiScale(Float is scale){
		times sessions:length() { (Int is i)
			sessions:get(index: i):applyUiScale(scale: scale);
		}
		uiScaleEmitter:emit(value: activeUiScale());
		syncStatusBar();
		host:requestUiRedraw();
	}

	replace Function is applyFontPt(Float is pt){
		times sessions:length() { (Int is i)
			sessions:get(index: i):applyFontPt(pt: pt);
		}
		fontPtEmitter:emit(value: activeFontPt());
		syncStatusBar();
		host:requestUiRedraw();
	}

	replace Function is adjustFontPt(Float is delta){
		if { sessions:length() > 0 } then {
			applyFontPt(pt: activeFontPt() + delta);
		}
	}

	replace Function is resetFontPt(){
		applyFontPt(pt: TermSettings:DEFAULT_FONT_PT);
	}

	replace Function is toggleScrollLock(){
		if { tabs:length() > 0 } then {
			tabs:get(index: activeTabIndex()):toggleScrollLock();
			syncStatusBar();
			focusActiveTab();
			host:requestUiRedraw();
		}
	}

	replace Function is toggleOverwriteMode(){
		if { tabs:length() > 0 } then {
			local Int is sel: activeTabIndex();
			tabs:get(index: sel):toggleOverwriteMode();
			if { sessions:get(index: sel):getBuffer():inAltScreen } then {
				sessions:get(index: sel):sendInput(text: "{{String:fromCodePoint(code: 27)}}[2~");
			}
			syncStatusBar();
			focusActiveTab();
			host:requestUiRedraw();
		}
	}

	replace Function is unfocusAllTabs(){
		terminalFocusedEmitter:emit(value: false);
	}

	replace Function is focusActiveTab(){
		terminalFocusedEmitter:emit(value: true);
	}

	replace Function is openAbout(){
		unfocusAllTabs();
		aboutOpenEmitter:emit(value: true);
		host:requestUiRedraw();
	}

	replace Function is closeAbout(){
		aboutOpenEmitter:emit(value: false);
		focusActiveTab();
		host:requestUiRedraw();
	}

	replace Function is requestExit(){
		host:requestStop();
	}

	replace Function is requestRedraw(){
		host:requestUiRedraw();
	}

	replace Function of Boolean is pollAllTabs(){
		local Boolean is anyOutput: false;
		times sessions:length() { (Int is i)
			if { sessions:get(index: i):poll() } then { anyOutput: true; }
		}
		syncStatusBar();
		return anyOutput;
	}

	replace Function is syncStatus(){
		syncStatusBar();
	}

	replace Function is startInitialTab(){
		if { sessions:length() > 0 } then {
			sessions:get(index: 0):start();
		}
	}

	replace Function is shutdownAll(){
		times sessions:length() { (Int is i)
			sessions:get(index: i):shutdown();
		}
	}

	replace Function of BoolEmitter is renameOpen(){ renameOpenEmitter }
	replace Function of TextEmitter is renameText(){ renameTextEmitter }

	replace Function of Array of String is tabTitleArray(){
		local Array of String is arr: Array();
		each tabTitlesEmitter:current() { (String is title)
			arr:add(item: title);
		}
		arr;
	}

	local Function of MenuEntry is makeScaleEntry(Int is pct, Float is scaleVal, Int is activePct){
		MenuEntry(
			label: "{{pct}}%",
			kind: MenuEntryKind:RADIO,
			checked: pct == activePct,
			onSelect: { applyUiScale(scale: scaleVal); }
		);
	}

	local Function of MenuEntry is makeFontEntry(Int is ptInt, Float is ptVal, Int is activePt){
		MenuEntry(
			label: "{{ptInt}}pt",
			kind: MenuEntryKind:RADIO,
			checked: ptInt == activePt,
			onSelect: { applyFontPt(pt: ptVal); }
		);
	}

	replace Function of Array of MenuEntry is menuBarMenus(){
		local Boolean is isDark: isDarkTheme();
		local Int is activePct: ((activeUiScale() * 100.0) + 0.5) as Int;
		local Int is activePt: (activeFontPt() + 0.5) as Int;
		local Array of MenuEntry is scaleItems: Array([
			makeScaleEntry(pct: 75, scaleVal: 0.75, activePct: activePct),
			makeScaleEntry(pct: 100, scaleVal: 1.0, activePct: activePct),
			makeScaleEntry(pct: 125, scaleVal: 1.25, activePct: activePct),
			makeScaleEntry(pct: 150, scaleVal: 1.5, activePct: activePct),
			makeScaleEntry(pct: 175, scaleVal: 1.75, activePct: activePct),
			makeScaleEntry(pct: 200, scaleVal: 2.0, activePct: activePct)
		]);
		local Array of MenuEntry is fontItems: Array([
			MenuEntry(label: TermStrings:MENU_TEXT_LARGER, shortcut: 'Ctrl+=', onSelect: { adjustFontPt(delta: 1.0); }),
			MenuEntry(label: TermStrings:MENU_TEXT_SMALLER, shortcut: 'Ctrl+-', onSelect: { adjustFontPt(delta: -1.0); }),
			MenuEntry(label: TermStrings:MENU_TEXT_RESET, shortcut: 'Ctrl+0', onSelect: resetFontPt),
			MenuEntry(kind: MenuEntryKind:SEPARATOR),
			makeFontEntry(ptInt: 10, ptVal: 10.0, activePt: activePt),
			makeFontEntry(ptInt: 12, ptVal: 12.0, activePt: activePt),
			makeFontEntry(ptInt: 13, ptVal: 13.0, activePt: activePt),
			makeFontEntry(ptInt: 14, ptVal: 14.0, activePt: activePt),
			makeFontEntry(ptInt: 16, ptVal: 16.0, activePt: activePt),
			makeFontEntry(ptInt: 18, ptVal: 18.0, activePt: activePt),
			makeFontEntry(ptInt: 20, ptVal: 20.0, activePt: activePt),
			makeFontEntry(ptInt: 24, ptVal: 24.0, activePt: activePt)
		]);
		Array([
			MenuEntry(label: TermStrings:MENU_FILE, shortcut: 'Alt+F', children: Array([
				MenuEntry(label: TermStrings:MENU_NEW_SHELL, onSelect: spawnNewShellTab),
				MenuEntry(kind: MenuEntryKind:SEPARATOR),
				MenuEntry(label: TermStrings:MENU_EXIT, onSelect: requestExit)
			])),
			MenuEntry(label: TermStrings:MENU_VIEW, shortcut: 'Alt+V', children: Array([
				MenuEntry(label: TermStrings:MENU_THEME, children: Array([
					MenuEntry(label: TermStrings:MENU_THEME_LIGHT, kind: MenuEntryKind:RADIO, checked: !isDark, onSelect: { applyThemePreset(preset: ThemePreset:LIGHT); }),
					MenuEntry(label: TermStrings:MENU_THEME_DARK, kind: MenuEntryKind:RADIO, checked: isDark, onSelect: { applyThemePreset(preset: ThemePreset:DARK); })
				])),
				MenuEntry(label: TermStrings:MENU_SCALE, children: scaleItems),
				MenuEntry(label: TermStrings:MENU_TEXT_SIZE, children: fontItems)
			])),
			MenuEntry(label: TermStrings:MENU_HELP, shortcut: 'Alt+H', children: Array([
				MenuEntry(label: TermStrings:MENU_ABOUT, onSelect: openAbout)
			]))
		]);
	}

	replace Function is startRenameTab(Int is idx, String is currentTitle){
		unfocusAllTabs();
		renameTargetIdx: idx;
		renameTextEmitter:emit(value: currentTitle);
		renameOpenEmitter:emit(value: true);
		requestRedraw();
	}

	replace Function is commitRename(String is nextTitle){
		local String is trimmed: nextTitle:trim();
		if { renameTargetIdx >= 0 && trimmed:length() > 0 } then {
			renameTab(idx: renameTargetIdx, nextTitle: trimmed);
		}
		renameTargetIdx: -1;
		renameOpenEmitter:emit(value: false);
	}

	replace Function is cancelRename(){
		renameTargetIdx: -1;
		renameOpenEmitter:emit(value: false);
	}

	replace Function is onRenameOpenChange(Boolean is isOpen){
		renameOpenEmitter:emit(value: isOpen);
		if { !isOpen } then {
			renameTargetIdx: -1;
			focusActiveTab();
			requestRedraw();
		}
	}
}
