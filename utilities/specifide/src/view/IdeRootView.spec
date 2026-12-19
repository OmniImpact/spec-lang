#! Package specifide:view
#! Root [SuitView] hosting the [NavStack] (Welcome -> Workspace), [FileDialog], [AboutDialogView], and [UnsavedChangesDialogView].

## Root CIMV [SuitView] for `specifide`.
Class of SuitView is IdeRootView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', [ISuitDialog, SuitApp]],
		['base', 'scrap', Tooltip],
		['base', 'suit', 'layout', [Align, Column, NavRoute, NavStack, Node]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', 'file', FileDialog],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'view', AboutDialogView],
		['specifide', 'view', 'editor', UnsavedChangesDialogView],
		['specifide', 'view', 'welcome', WelcomeView],
		['specifide', 'view', 'wizard', WizardView],
		['specifide', 'view', 'workspace', WorkspaceView]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local SuitApp is attachedApp: ();
	local WelcomeView is welcomeView;
	local WizardView is wizardView;
	local WorkspaceView is workspaceView;
	local FileDialog is openDirDlg: ();
	local AboutDialogView is aboutDlg;
	local UnsavedChangesDialogView is unsavedDlg;
	local Node is navNode: ();
	local Tooltip is tipOverlay: ();

	## Initializes [IdeRootView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
		welcomeView: WelcomeView(coord: coord);
		wizardView: WizardView(wiz: coord:wizard());
		workspaceView: WorkspaceView(coord: coord);
		aboutDlg: AboutDialogView(coord: coord);
		unsavedDlg: UnsavedChangesDialogView(editorCoord: coord:editor());
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		bag:track(
			slot: 'title',
			emitter: coord:projectTitle(),
			collector: coord:projectTitle():collect(onEmit: app:setTitle)
		);
	}

	## Syncs the active terminal pane viewport after PTY output arrives.
	Function is syncActiveTerminal(){
		workspaceView:syncActiveTerminal();
	}

	replace Function is onDestroy(){
		bag:clear();
		welcomeView:onDestroy();
		wizardView:onDestroy();
		workspaceView:onDestroy();
		openDirDlg:dispose();
		tipOverlay:dispose();
		navNode:dispose();
		attachedApp: SuitApp();
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([openDirDlg as ISuitDialog, aboutDlg as ISuitDialog, unsavedDlg as ISuitDialog]);
	}

	replace Function of Node is onCreate(){
		openDirDlg: FileDialog(
			title: 'Open or Create Spec Project Directory',
			dialogTitle: coord:folderDialogTitle(),
			open: coord:folderDialogOpen(),
			saveMode: coord:folderDialogSaveMode(),
			directoryMode: coord:folderDialogDirMode(),
			initialDir: '.',
			folderIconResolver: coord:folderIconSvg,
			directoryValidator: coord:validateProjectDir,
			onSelect: coord:onFolderDialogSelect,
			onCancel: coord:onFolderDialogCancel
		);

		local Node is welcomeNode: welcomeView:onCreate();
		local Node is wizardNode: wizardView:onCreate();
		local Node is workspaceNode: workspaceView:onCreate();
		attachedApp:setMenuBar(menuBar: workspaceView:getMenuBar());

		navNode: NavStack(
			route: coord:activeRoute(),
			routes: Array([
				NavRoute(name: 'welcome', child: welcomeNode),
				NavRoute(name: 'wizard', child: wizardNode),
				NavRoute(name: 'workspace', child: workspaceNode)
			])
		) as Node;
		tipOverlay: Tooltip();
		tipOverlay:setTarget(root: navNode);
		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				navNode,
				tipOverlay as Node
			])
		) as Node;
	}
}
