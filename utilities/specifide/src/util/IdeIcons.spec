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
	String is specProjectFolderSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M1.5 3.2h4.4l1.2 1.4h7.4v8.2H1.5z\" fill=\"#FFFFFF\" fill-opacity=\"0.18\" stroke=\"#FFFFFF\" stroke-width=\"1.2\" stroke-linejoin=\"round\"/><path d=\"M6.4 6.6L4.6 8.7l1.8 2.1M9.6 6.6l1.8 2.1-1.8 2.1\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is expandAllSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M4 6.5L8 3l4 3.5M4 9.5L8 13l4-3.5\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is collapseAllSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M4 3.5L8 7l4-3.5M4 12.5L8 9l4 3.5\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is filterSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M2 3h12L9.5 8.2v4.3l-3 1.5V8.2z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linejoin=\"round\"/></svg>";
	String is hiddenFilesSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M1.5 8s2.5-4.2 6.5-4.2S14.5 8 14.5 8s-2.5 4.2-6.5 4.2S1.5 8 1.5 8z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linejoin=\"round\"/><circle cx=\"8\" cy=\"8\" r=\"1.9\" fill=\"#FFFFFF\"/></svg>";
	String is hiddenFilesOffSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M1.5 8s2.5-4.2 6.5-4.2S14.5 8 14.5 8s-2.5 4.2-6.5 4.2S1.5 8 1.5 8z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-opacity=\"0.55\" stroke-width=\"1.2\" stroke-linejoin=\"round\"/><circle cx=\"8\" cy=\"8\" r=\"1.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-opacity=\"0.55\" stroke-width=\"1.2\"/><path d=\"M2.5 13.5L13.5 2.5\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.5\" stroke-linecap=\"round\"/></svg>";
	String is runSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M4.5 2.8L12.8 8l-8.3 5.2z\" fill=\"#FFFFFF\" stroke=\"#FFFFFF\" stroke-width=\"0.9\" stroke-linejoin=\"round\"/></svg>";
	String is debugSvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"5\" y=\"5\" width=\"6\" height=\"7.2\" rx=\"3\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.2\"/><path d=\"M6.2 4.8L5.2 2.8M9.8 4.8l1-2M2.5 7.5h2.4M11.1 7.5h2.4M2.5 10.5h2.4M11.1 10.5h2.4M5 12.2l-1.5 1.5M11 12.2l1.5 1.5\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.2\" stroke-linecap=\"round\"/></svg>";
	String is breakpointSvg: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"4.5\" fill=\"#FFFFFF\"/></svg>";
	String is debugArrowSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M3 4.2L12.5 8 3 11.8l2-3.8z\" fill=\"#FFFFFF\"/></svg>";
	String is continueSvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"3\" y=\"3\" width=\"2.2\" height=\"10\" fill=\"#FFFFFF\"/><path d=\"M7 3l6.5 5L7 13z\" fill=\"#FFFFFF\"/></svg>";
	String is stepOverSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M3.5 9.5a4.5 4.5 0 0 1 8.5-1.5M12.5 4.5v3.5H9\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><circle cx=\"8\" cy=\"12\" r=\"1.8\" fill=\"#FFFFFF\"/></svg>";
	String is stepIntoSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 2.5v7.5M4.8 6.8L8 10l3.2-3.2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><circle cx=\"8\" cy=\"12.8\" r=\"1.6\" fill=\"#FFFFFF\"/></svg>";
	String is stepOutSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 10V2.5M4.8 5.7L8 2.5l3.2 3.2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><circle cx=\"8\" cy=\"12.8\" r=\"1.6\" fill=\"#FFFFFF\"/></svg>";
	String is stopSvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"3.8\" y=\"3.8\" width=\"8.4\" height=\"8.4\" rx=\"1.2\" fill=\"#FFFFFF\"/></svg>";
	String is buildSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M9.8 2.5l3.7 3.7-2 2-1.2-1.2-5.7 5.7-1.6-1.6 5.7-5.7-1.2-1.2z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linejoin=\"round\"/></svg>";
	String is testsSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M6 2.5h4M7 2.5v3.8L3.4 12.2a1 1 0 0 0 .9 1.5h7.4a1 1 0 0 0 .9-1.5L9 6.3V2.5\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M5.2 10h5.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.2\" stroke-linecap=\"round\"/></svg>";
	String is lintSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 2l5 2v4.2c0 3-2.1 5.1-5 5.8-2.9-.7-5-2.8-5-5.8V4z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linejoin=\"round\"/><path d=\"M5.8 8.2l1.6 1.6 3-3.2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is gearSvg: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"2.2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\"/><path d=\"M8 1.8v1.5M8 12.7v1.5M1.8 8h1.5M12.7 8h1.5M3.6 3.6l1.1 1.1M11.3 11.3l1.1 1.1M12.4 3.6l-1.1 1.1M4.7 11.3l-1.1 1.1\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linecap=\"round\"/></svg>";
	String is newTermSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 3.2v9.6M3.2 8h9.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.5\" stroke-linecap=\"round\"/></svg>";
	String is refreshSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M12.8 8A4.8 4.8 0 1 1 11 4.2M12.8 2.6v2.6h-2.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
	String is scrollLockSvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"3.5\" y=\"7\" width=\"9\" height=\"6.5\" rx=\"1.2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\"/><path d=\"M5.5 7V5a2.5 2.5 0 0 1 5 0v2\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.3\" stroke-linecap=\"round\"/></svg>";

	replace Function is init(){
		local Bundle is b: ();
		local String is loaded: b:readText(path: 'resources/icons/app-icon.svg');
		if { loaded != '' } then {
			appIcon: loaded;
		}
	}
}
