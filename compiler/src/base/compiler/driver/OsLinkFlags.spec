#! Package base:compiler:driver
#! OS-specific native linker flags for compiled Spec binaries.

Class of OsDispatch is OsLinkFlags{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'sys', [OsDispatch, as Process()]],
		['base', 'struct', Array]
	];

	Boolean is pieOff: false;

	replace Function is init(){
		return;
	}

	replace Function is init(Boolean is noPie){
		pieOff: noPie;
	}

	replace Function of String is linux(){
		return if({ pieOff }, {
			'-ldl -no-pie'
		}, {
			'-ldl'
		});
	}

	## Default minimum macOS deployment target when `MACOSX_DEPLOYMENT_TARGET` is unset.
	held String is MACOS_MIN_VERSION: '11.0';

	## Returns the effective macOS deployment target (env override or [MACOS_MIN_VERSION]).
	held Function of String is macosMinVersion(){
		local String is env: Process:getEnv(key: 'MACOSX_DEPLOYMENT_TARGET', default: '');
		return if({ env != '' }, { env }, { OsLinkFlags:MACOS_MIN_VERSION });
	}

	## Returns `-mmacosx-version-min=<ver>` when `MACOSX_DEPLOYMENT_TARGET` is unset, else `''`.
	held Function of String is macosMinFlag(){
		if { Process:getEnv(key: 'MACOSX_DEPLOYMENT_TARGET', default: '') != '' } then {
			return '';
		}
		return "-mmacosx-version-min={{OsLinkFlags:MACOS_MIN_VERSION}}";
	}

	replace Function of String is macos(){
		return OsLinkFlags:macosMinFlag();
	}

	replace Function of String is windows(){
		return '-lkernel32';
	}

	Function of Array of String is flags(){
		local String is v: value();
		if { v == '' } then { return Array(); }
		return v:split(delimiter: ' ');
	}
}
