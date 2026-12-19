#! Package specifide:coordinator
#! Focused coordinator managing built artifact launches and standalone Theo terminal window lifecycle.

## Dispatches built artifacts across GUI monitor, standalone Theo window, or built-in terminal tabs.
Class is LaunchCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'coordinator', [RunMonitorCoordinator, TerminalSessionCoordinator, TerminalsCoordinator, WorkspaceLayoutCoordinator]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IPtyPort, NoOpIdeHost, NoOpPtyPort]],
		['specifide', 'model', [AppKind, BuildLaunchPlan, LaunchMode]],
		['specifide', 'util', [IdeStrings, RunCommandBuilder]]
	];

	local IIdeHost is host: NoOpIdeHost();
	local Function of IPtyPort() is ptyFactoryFn: local Function of IPtyPort(){ return NoOpPtyPort(); };
	local WorkspaceLayoutCoordinator is layoutCoord: ();
	local RunMonitorCoordinator is runMonCoord: ();
	local TerminalsCoordinator is terminalsCoord: ();
	local TerminalSessionCoordinator is theoWinSession: ();
	local Boolean is theoWinActive: false;
	local Int is theoTabId: -1;

	## Initializes [LaunchCoordinator] with shared shell coordinators and [ptyFactory].
	replace Function is init(
		IIdeHost is host: NoOpIdeHost(),
		Function of IPtyPort() is ptyFactory: local Function of IPtyPort(){ return NoOpPtyPort(); },
		WorkspaceLayoutCoordinator is layoutCoord: (),
		RunMonitorCoordinator is runMonCoord: (),
		TerminalsCoordinator is terminalsCoord: ()
	){
		:host: host;
		ptyFactoryFn: ptyFactory;
		:layoutCoord: layoutCoord;
		:runMonCoord: runMonCoord;
		:terminalsCoord: terminalsCoord;
	}

	## Polls the standalone Theo window session if active, syncing or closing on exit.
	Function is poll(){
		if { !theoWinActive } then { return; }
		if { theoWinSession:poll() } then {
			host:syncTerminalWindow();
		}
		if { theoWinSession:isExited() } then {
			closeTheoWindow();
		}
	}

	## Closes any active standalone Theo window or direct Theo terminal tab.
	Function is closeTheoWindow(){
		if { theoWinActive } then {
			theoWinActive: false;
			theoWinSession:shutdown();
			host:closeTerminalWindow();
		}
		if { theoTabId >= 0 } then {
			local Int is targetId: theoTabId;
			theoTabId: -1;
			times terminalsCoord:tabCount() { (Int is i)
				if { terminalsCoord:tabIdAt(idx: i) == targetId } then {
					terminalsCoord:closeTab(idx: i);
					return;
				}
			}
		}
	}

	## Launches [plan]'s built binary according to its effective [LaunchMode].
	Function is launchBuiltArtifact(BuildLaunchPlan is plan){
		local LaunchMode is eff: plan:effectiveLaunchMode();
		if { eff == LaunchMode:GUI } then {
			layoutCoord:activateTool(toolId: 'run');
			runMonCoord:launchGui(plan: plan);
			return;
		}
		if { eff == LaunchMode:TERMINAL_WINDOW } then {
			closeTheoWindow();
			local Function of IPtyPort() is factory: ptyFactoryFn;
			theoWinSession: TerminalSessionCoordinator(ptyPort: factory(), host: host);
			local Boolean is ok: theoWinSession:startDirect(
				command: plan:binaryPath,
				args: plan:programArgs,
				cwd: plan:workingDir
			);
			if { ok } then {
				theoWinActive: true;
				host:openTerminalWindow(title: plan:title, session: theoWinSession, onClosed: local Function(){
					theoWinActive: false;
					theoWinSession:shutdown();
				});
				layoutCoord:activateTool(toolId: 'run');
				runMonCoord:attachTheo(plan: plan, pid: theoWinSession:childPid(), modeHint: IdeStrings:RUN_MON_THEO_WINDOW_HINT);
			}
			return;
		}
		layoutCoord:activateTool(toolId: 'terminals');
		if { plan:appKind == AppKind:THEO_TUI } then {
			closeTheoWindow();
			local Int is pid: terminalsCoord:openDirectTab(title: plan:title, binaryPath: plan:binaryPath, args: plan:programArgs, cwd: plan:workingDir);
			if { terminalsCoord:tabCount() > 0 } then {
				theoTabId: terminalsCoord:tabIdAt(idx: terminalsCoord:tabCount() - 1);
			}
			layoutCoord:activateTool(toolId: 'run');
			runMonCoord:attachTheo(plan: plan, pid: pid, modeHint: IdeStrings:RUN_MON_THEO_TAB_HINT);
			return;
		}
		local Array of String is parts: Array([RunCommandBuilder:quoteArg(arg: plan:binaryPath)]);
		times plan:programArgs:length() { (Int is i)
			parts:add(item: RunCommandBuilder:quoteArg(arg: plan:programArgs:get(index: i)));
		}
		terminalsCoord:openCommandTab(title: plan:title, command: parts:join(separator: ' '), cwd: plan:workingDir);
	}

	## Stops any active Theo session and clears host references during teardown.
	Function is destroy(){
		closeTheoWindow();
		host: NoOpIdeHost();
	}
}
