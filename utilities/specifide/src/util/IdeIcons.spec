#! Package specifide:util
#! Bundled SVG icons for `specifide` (application icon and Spec project folder icon).

## Lazy-loaded SVG icon store for `specifide`.
Class is IdeIcons{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'sys', Bundle]
	];

	held IdeIcons is shared: ();

	held String is DEFAULT_APP_SVG: "<svg viewBox=\"0 0 64 64\"><rect x=\"4\" y=\"4\" width=\"56\" height=\"56\" rx=\"14\" fill=\"#0F172A\" stroke=\"#334155\" stroke-width=\"2\"/><path d=\"M22 20L14 32L22 44\" fill=\"none\" stroke=\"#38BDF8\" stroke-width=\"4.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M42 20L50 32L42 44\" fill=\"none\" stroke=\"#6366F1\" stroke-width=\"4.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><circle cx=\"32\" cy=\"32\" r=\"5\" fill=\"#38BDF8\"/></svg>";

	String is appIcon: IdeIcons:DEFAULT_APP_SVG;
	String is specProjectFolderSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M1.5 3.2h4.4l1.2 1.4h7.4v8.2H1.5z\" fill=\"currentColor\" fill-opacity=\"0.18\" stroke=\"currentColor\" stroke-width=\"1.2\" stroke-linejoin=\"round\"/><path d=\"M6.4 6.6L4.6 8.7l1.8 2.1M9.6 6.6l1.8 2.1-1.8 2.1\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is expandAllSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M4 6.5L8 3l4 3.5M4 9.5L8 13l4-3.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is collapseAllSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M4 3.5L8 7l4-3.5M4 12.5L8 9l4 3.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";

	replace Function is init(){
		local Bundle is b: ();
		local String is loaded: b:readText(path: 'resources/icons/app-icon.svg');
		if { loaded != '' } then {
			appIcon: loaded;
		}
	}
}
