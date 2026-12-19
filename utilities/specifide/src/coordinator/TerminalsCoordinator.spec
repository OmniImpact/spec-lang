#! Package specifide:coordinator
#! Feature coordinator managing multiple live terminal tabs inside the `Terminals` tool window.

## Implements [ITerminalsCoordinator] over a factory of [IPtyPort] instances.
Class of ITerminalsCoordinator is TerminalsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', 'terminal', AnsiParser],
		['specifide', 'coordinator', TerminalSessionCoordinator],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IPtyPort, ITerminalSessionCoordinator, ITerminalsCoordinator, NoOpIdeHost, NoOpPtyPort]],
		['specifide', 'model', TerminalTabModel]
	];

	local IIdeHost is host: NoOpIdeHost();
	local Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); };
	local String is defaultCwd: '';
	local Array of TerminalTabModel is tabs: Array();
	local Array of ITerminalSessionCoordinator is sessions: Array();
	local Int is nextTabNum: 1;
	local Int is nextTabId: 1;
	local Int is selectedIdx: 0;

	local StringListEmitter is tabTitlesEm: (initial: []);
	local IntEmitter is selectedTabEm: (initial: 0);
	local BoolEmitter is hasTabsEm: (initial: false);
	local BoolEmitter is scrollLockedEm: (initial: false);
	local IntEmitter is revEm: (initial: 0);

	## Initializes [TerminalsCoordinator] with [host] and [ptyFactory].
	replace Function is init(
		IIdeHost is host: NoOpIdeHost(),
		Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); }
	){
		:host: host;
		:ptyFactory: ptyFactory;
	}

	## Updates the default working directory for newly opened shell tabs.
	Function is setDefaultCwd(String is dirPath){
		defaultCwd: dirPath;
	}

	replace Function of StringListEmitter is tabTitles(){ return tabTitlesEm; }
	replace Function of IntEmitter is selectedTabIndex(){ return selectedTabEm; }
	replace Function of BoolEmitter is hasTabs(){ return hasTabsEm; }
	replace Function of BoolEmitter is activeScrollLocked(){ return scrollLockedEm; }
	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of Int is tabCount(){ return tabs:length(); }

	replace Function of Int is tabIdAt(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return -1; }
		return tabs:get(index: idx):id;
	}

	replace Function of ITerminalSessionCoordinator is sessionAt(Int is idx){
		if { idx < 0 || idx >= sessions:length() } then { return TerminalSessionCoordinator(); }
		return sessions:get(index: idx);
	}

	replace Function of Boolean is isScrollLockedAt(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return false; }
		return tabs:get(index: idx):scrollLocked;
	}

	local Function is syncEmitters(Int is nextSel){
		local Int is sel: nextSel;
		if { sel >= tabs:length() } then { sel: tabs:length() - 1; }
		if { sel < 0 } then { sel: 0; }
		selectedIdx: sel;
		local [String] is titles: [];
		times tabs:length() { (Int is i)
			titles:push(item: tabs:get(index: i):title);
		}
		tabTitlesEm:emit(value: titles);
		selectedTabEm:emit(value: sel);
		hasTabsEm:emit(value: tabs:length() > 0);
		if { tabs:length() > 0 } then {
			scrollLockedEm:emit(value: tabs:get(index: sel):scrollLocked);
		} else {
			scrollLockedEm:emit(value: false);
		}
		revEm:emit(value: revEm:current() + 1);
		host:requestUiRedraw();
	}

	local Function of ITerminalSessionCoordinator is createTab(String is title, Boolean is isRunTab, String is cwd, String is initialCmd: ''){
		local Function of IPtyPort() is factory: ptyFactory;
		local ITerminalSessionCoordinator is session: TerminalSessionCoordinator(ptyPort: factory(), host: host);
		local Int is id: nextTabId;
		nextTabId: nextTabId + 1;
		local String is effCwd: if({ cwd != '' }, { cwd }, { defaultCwd });
		tabs:add(item: TerminalTabModel(id: id, title: title, isRunTab: isRunTab, cwd: effCwd));
		sessions:add(item: session);
		if { !session:start(cwd: effCwd) } then {
			AnsiParser():feed(chunk: "[specifide] Failed to start terminal in '{{effCwd}}'.\r\n", buf: session:getBuffer());
		} else if { initialCmd != '' } then {
			session:sendLine(text: initialCmd);
		}
		syncEmitters(nextSel: tabs:length() - 1);
		return session;
	}

	replace Function is openShellTab(String is cwd: ''){
		local String is title: "Terminal {{nextTabNum}}";
		nextTabNum: nextTabNum + 1;
		createTab(title: title, isRunTab: false, cwd: cwd);
	}

	replace Function is openCommandTab(String is title, String is command, String is cwd){
		local String is tabTitle: if({ title:trim() != '' }, { title }, { "Run {{nextTabNum}}" });
		createTab(title: tabTitle, isRunTab: true, cwd: cwd, initialCmd: command);
	}

	replace Function of Int is openDirectTab(String is title, String is binaryPath, Array of String is args, String is cwd){
		local String is tabTitle: if({ title:trim() != '' }, { title }, { "Run {{nextTabNum}}" });
		local String is effCwd: if({ cwd != '' }, { cwd }, { defaultCwd });
		local Int is id: nextTabId;
		nextTabId: nextTabId + 1;
		local Function of IPtyPort() is factory: ptyFactory;
		local TerminalSessionCoordinator is session: (ptyPort: factory(), host: host);
		tabs:add(item: TerminalTabModel(id: id, title: tabTitle, isRunTab: true, cwd: effCwd));
		sessions:add(item: session);
		local Boolean is ok: session:startDirect(command: binaryPath, args: args, cwd: effCwd);
		if { !ok } then {
			AnsiParser():feed(chunk: "[specifide] Failed to launch '{{binaryPath}}' in '{{effCwd}}'.\r\n", buf: session:getBuffer());
		}
		syncEmitters(nextSel: tabs:length() - 1);
		return if({ ok }, { session:childPid() }, { 0 });
	}

	replace Function is selectTab(Int is idx){
		if { idx < 0 || idx >= tabs:length() || idx == selectedIdx } then { return; }
		syncEmitters(nextSel: idx);
	}

	replace Function is reorderTab(Int is fromIdx, Int is toIdx){
		local Int is n: tabs:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local TerminalTabModel is mvTab: tabs:get(index: fromIdx);
		local ITerminalSessionCoordinator is mvSess: sessions:get(index: fromIdx);
		local Array of TerminalTabModel is nextTabs: Array();
		local Array of ITerminalSessionCoordinator is nextSess: Array();
		times n { (Int is i)
			if { i == toIdx && toIdx < fromIdx } then {
				nextTabs:add(item: mvTab);
				nextSess:add(item: mvSess);
			}
			if { i != fromIdx } then {
				nextTabs:add(item: tabs:get(index: i));
				nextSess:add(item: sessions:get(index: i));
			}
			if { i == toIdx && toIdx > fromIdx } then {
				nextTabs:add(item: mvTab);
				nextSess:add(item: mvSess);
			}
		}
		tabs: nextTabs;
		sessions: nextSess;
		syncEmitters(nextSel: toIdx);
	}

	replace Function is closeTab(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return; }
		sessions:get(index: idx):shutdown();
		tabs:removeAt(index: idx);
		sessions:removeAt(index: idx);
		local Int is nextSel: if({ idx < selectedIdx }, { selectedIdx - 1 }, { selectedIdx });
		syncEmitters(nextSel: nextSel);
	}

	replace Function is toggleActiveScrollLock(){
		if { tabs:length() == 0 } then { return; }
		local TerminalTabModel is tab: tabs:get(index: selectedIdx);
		tab:scrollLocked: !tab:scrollLocked;
		scrollLockedEm:emit(value: tab:scrollLocked);
		host:requestUiRedraw();
	}

	replace Function of Boolean is pollAll(){
		local Boolean is anyChanged: false;
		times sessions:length() { (Int is i)
			if { sessions:get(index: i):poll() } then {
				anyChanged: true;
			}
		}
		return anyChanged;
	}

	replace Function is closeAllTabs(){
		times sessions:length() { (Int is i)
			sessions:get(index: i):shutdown();
		}
		tabs:clear();
		sessions:clear();
		syncEmitters(nextSel: 0);
	}

	replace Function is destroy(){
		closeAllTabs();
		host: NoOpIdeHost();
	}
}
