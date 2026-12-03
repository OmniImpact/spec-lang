#! Package base:sys
#! Abstract base class for OS-specific dispatch.
##
## Subclasses must implement linux(), macos(), and windows(); leaving any of
## them unimplemented is a compile-time type error. Call value() to evaluate
## the implementation for the current host OS, forOs(os:) to test/dispatch
## explicitly, or getOsBlock(separatePosix:) to emit a C preprocessor block.

Class is OsDispatch{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'sys', as Conditional()]
	];

	## Initializes a new [OsDispatch] instance.
	replace Function is init(){
		return;
	}

	## Computes/returns linux (`String`).
	Function of String is linux();
	## Computes/returns macos (`String`).
	Function of String is macos();
	## Computes/returns windows (`String`).
	Function of String is windows();

	## Computes/returns for os (`String`) from [os].
	Function of String is forOs(String is os){
		return if({ os == 'windows' }, {
			:windows()
		}, {
			if({ os == 'macos' }, { :macos() }, { :linux() })
		});
	}

	## Computes/returns value (`String`).
	Function of String is value(){
		return :forOs(os: Process:osName());
	}

	## Returns os block for [separatePosix].
	Function of String is getOsBlock(Boolean is separatePosix: false){
		local String is win: :windows();
		local String is lin: :linux();
		return if({ separatePosix }, {
			local String is mac: :macos();
			"#if defined(_WIN32)\n" . win . "\n#elif defined(__APPLE__) && defined(__MACH__)\n" . mac . "\n#elif defined(__linux__)\n" . lin . "\n#endif"
		}, {
			if({ lin == '' }, {
				"#if defined(_WIN32)\n" . win . "\n#endif"
			}, {
				if({ win == '' }, {
					"#if !defined(_WIN32)\n" . lin . "\n#endif"
				}, {
					"#if defined(_WIN32)\n" . win . "\n#else\n" . lin . "\n#endif"
				})
			})
		});
	}
}
