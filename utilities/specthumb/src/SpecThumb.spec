#! Package specthumb
#! CLI entry point for `specthumb` (Linux Freedesktop thumbnailer for `SPECBNDL` executables).

## Pure-Spec Freedesktop thumbnailer CLI (`specthumb <input> <output.png> [size]` / `--install` / `--uninstall`).
Class is SpecThumb{
	replace [String] is namespace: ['specthumb'];

	replace [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as Output(), as Process(), as Stderr()]],
		['specthumb', [DesktopInstaller, ThumbRenderer]]
	];

	local held Function of Int is parsePositiveInt(String is s, Int is fallback){
		local Int is len: s:length();
		if { len == 0 } then { return fallback; }
		local Int is acc: 0;
		local Int is i: 0;
		while { i < len } {
			local Int is c: s:charCodeAt(index: i);
			if { c < 48 || c > 57 } then { return fallback; }
			acc: acc * 10 + (c - 48);
			i: i + 1;
		}
		return if({ acc > 0 }, { acc }, { fallback });
	}

	local held Function is printUsage(){
		Output:line('specthumb - Linux Freedesktop thumbnailer for Spec SPECBNDL executables');
		Output:line('Usage:');
		Output:line('  specthumb <input-binary> <output.png> [size]');
		Output:line('  specthumb --install');
		Output:line('  specthumb --uninstall');
	}

	replace Function is init(Map of String is args){
		local Array of String is argv: Process:rawArgs();
		local Int is argc: argv:length();
		if { argc < 1 } then {
			SpecThumb:printUsage();
			Process:exit(status: 1);
			return;
		}
		local String is arg1: argv:get(index: 0);
		if { arg1 == '--help' || arg1 == '-h' } then {
			SpecThumb:printUsage();
			return;
		}
		if { arg1 == '--install' } then {
			local String is selfExe: Dir:exePath();
			if { DesktopInstaller:install(thumbExecPath: selfExe) } then {
				Output:line("Installed specthumb Freedesktop MIME and thumbnailer ({{selfExe}})");
			} else {
				Stderr:line('specthumb: failed to install Freedesktop MIME/thumbnailer entries');
				Process:exit(status: 1);
			}
			return;
		}
		if { arg1 == '--uninstall' } then {
			if { DesktopInstaller:uninstall() } then {
				Output:line('Uninstalled specthumb Freedesktop MIME and thumbnailer');
			} else {
				Stderr:line('specthumb: failed to uninstall Freedesktop MIME/thumbnailer entries');
				Process:exit(status: 1);
			}
			return;
		}
		if { argc < 2 } then {
			SpecThumb:printUsage();
			Process:exit(status: 1);
			return;
		}
		local String is outPath: argv:get(index: 1);
		local Int is sz: if({ argc >= 3 }, { SpecThumb:parsePositiveInt(s: argv:get(index: 2), fallback: 128) }, { 128 });
		if { !ThumbRenderer:renderExecutableIcon(inputPath: arg1, outputPath: outPath, sizePx: sz) } then {
			Stderr:line("specthumb: could not render bundled icon from '{{arg1}}'");
			Process:exit(status: 1);
		}
	}
}
