#! Package svgrender
#! Composition root for `svgrender`.

## Entrypoint wiring `SvgRenderCoordinator`, `SvgRasterizerAdapter`, and `CliView`.
Class is SvgRender{
	replace [String] is namespace: ['svgrender'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as Process()],
		['svgrender', 'coordinator', SvgRenderCoordinator],
		['svgrender', 'util', SvgRasterizerAdapter],
		['svgrender', 'view', CliView]
	];

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local SvgRenderCoordinator is coord: (
			rasterizer: SvgRasterizerAdapter(),
			view: CliView()
		);
		local Int is code: coord:runRender(
			inputPath: cli:getString(name: 'input'),
			outPath: cli:getString(name: 'out'),
			size: cli:getInt(name: 'size'),
			bgHex: cli:getString(name: 'bg')
		);
		if { code != 0 } then {
			Process:exit(status: code);
		}
	}
}
