#! Package base:compiler:pal
#! Composes the standalone C runtime source (`spec_runtime.c`) from the real
#! C files in `compiler/runtime/` (no embedded C heredocs).

Class is RuntimePrelude{
	replace [String] is namespace: ['base', 'compiler', 'pal'];

	merge [[String]] is using: [
		['base', 'data', ToolchainConfig],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Path()]
	];

	local Function of String is resolveRuntimeDir(){
		if { fileExists(path: 'compiler/runtime/pal_headers.h') } then {
			return 'compiler/runtime';
		}
		local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '');
		if { compDir != '' } then {
			local String is tcRt: Path:join(a: Path:dirname(path: compDir), b: 'runtime');
			if { fileExists(path: "{{tcRt}}/pal_headers.h") } then {
				return tcRt;
			}
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			local String is sibling: exeDir . '/../compiler/runtime';
			if { fileExists(path: sibling . '/pal_headers.h') } then {
				return sibling;
			}
			local String is localSub: exeDir . '/compiler/runtime';
			if { fileExists(path: localSub . '/pal_headers.h') } then {
				return localSub;
			}
		}
		return '';
	}

	local Function of String is readPart(Str is dir, Str is name){
		return fileRead(path: dir . '/' . name, default: '');
	}

	Function of String is emitHeader(){
		local Str is dir: :resolveRuntimeDir();
		if { dir == '' } then { return ''; }
		return :readPart(dir: dir, name: 'pal_headers.h');
	}

	Function of String is emitBody(){
		local Str is dir: :resolveRuntimeDir();
		if { dir == '' } then { return ''; }
		local [Str] is parts: [
			'pal_core.c',
			'pal_time.c',
			'pal_dir.c',
			'pal_file.c',
			'pal_process.c',
			'pal_console.c',
			'pal_socket.c',
			'pal_audio.c',
			'pal_window.c',
			'pal_window_linux.c',
			'pal_window_windows.c',
			'pal_window_macos.c',
			'pal_font.c',
			'pal_media.c'
		];
		local Array of String is chunks: Array();
		times parts:length() { (Int is i)
			chunks:add(item: :readPart(dir: dir, name: parts:get(index: i)));
		}
		return chunks:join(separator: '');
	}

	Function of String is emitRuntime(){
		local String is dir: :resolveRuntimeDir();
		if { dir != '' } then {
			return :emitHeader() . "\n" . :emitBody();
		}
		if { fileExists(path: 'bootstrap/spec_runtime.c') } then {
			return fileRead(path: 'bootstrap/spec_runtime.c', default: '');
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/../bootstrap/spec_runtime.c') } then {
			return fileRead(path: exeDir . '/../bootstrap/spec_runtime.c', default: '');
		}
		return '';
	}
}
