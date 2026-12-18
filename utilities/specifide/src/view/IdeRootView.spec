#! Package specifide:view
#! Root [SuitView] hosting the [NavStack] (Welcome -> Workspace), [FileDialog], and [AboutDialogView].

## Root CIMV [SuitView] for `specifide`.
Class of SuitView is IdeRootView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', [ISuitDialog, SuitApp]],
		['base', 'suit', 'layout', [NavRoute, NavStack, Node]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', 'file', FileDialog],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'view', AboutDialogView],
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

	## Initializes [IdeRootView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
		welcomeView: WelcomeView(coord: coord);
		wizardView: WizardView(wiz: coord:wizard());
		workspaceView: WorkspaceView(coord: coord);
		aboutDlg: AboutDialogView(coord: coord);
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		bag:track(
			slot: 'title',
			emitter: coord:projectTitle(),
			collector: coord:projectTitle():collect(onEmit: app:setTitle)
		);
	}

	replace Function is onDestroy(){
		bag:clear();
		welcomeView:onDestroy();
		wizardView:onDestroy();
		workspaceView:onDestroy();
		openDirDlg:dispose();
		attachedApp: SuitApp();
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([openDirDlg as ISuitDialog, aboutDlg as ISuitDialog]);
	}

	replace Function of Node is onCreate(){
		openDirDlg: FileDialog(
			title: 'Open or Create Spec Project Directory',
			dialogTitle: coord:folderDialogTitle(),
			open: coord:folderDialogOpen(),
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

		return NavStack(
			route: coord:activeRoute(),
			routes: Array([
				NavRoute(name: 'welcome', child: welcomeNode),
				NavRoute(name: 'wizard', child: wizardNode),
				NavRoute(name: 'workspace', child: workspaceNode)
			])
		) as Node;
	}
}
