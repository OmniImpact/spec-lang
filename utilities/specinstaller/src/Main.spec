#! Package specinstaller
#! Pure GUI composition root for `specinstaller`.

## Launches the `specinstaller` Suit GUI window bound to [InstallerCoordinator].
Class is Main{
	replace [String] is namespace: ['specinstaller'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'signal', SignalBag],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'sys', [as Defer(), as Process(), as Time()]],
		['base', 'sys', 'thread', ThreadScope],
		['specinstaller', 'coordinator', [InstallerCoordinator, OsInstallBackend]],
		['specinstaller', 'view', InstallerView]
	];

	replace Function is init(){
		local OsInstallBackend is backend: ();
		local InstallerCoordinator is coord: (backend: backend);
		local SuitApp is app: (
			title: "{{coord:appTitle:current()}} Installer",
			width: 640,
			height: 440,
			minWidth: 560,
			minHeight: 380,
			centerOnOpen: true,
			iconSvg: coord:appIconSvg:current()
		);
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: { (ThreadScope is scope)
				coord:setUiCallbacks(
					onClose: local Function(){ Process:exit(status: 0); },
					onRedraw: local Function(){ app:requestUiRedraw(); },
					spawner: local Function(Function is work){ scope:spawn(task: work); }
				);
				local SignalBag is bag: ();
				bag:track(slot: 'theme', emitter: coord:themePreset, collector: coord:themePreset:collect(
					onEmit: local Function(ThemePreset is preset){
						app:setTheme(theme: Theme:forPreset(preset: preset));
					}
				));
				app:setTheme(theme: Theme:forPreset(preset: coord:themePreset:current()));
				app:setRootView(view: InstallerView(coord: coord));
				local Int is timerId: Time:setInterval(scope: scope, ms: 80, count: 0, callback: local Function(){
					app:requestUiRedraw();
				});
				Defer:push(action: {
					Time:cancelTimer(timerId: timerId);
					bag:clear();
					app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){};
				});
				app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){
					coord:drainEvents();
				};
				app:run();
			}
		);
	}
}
