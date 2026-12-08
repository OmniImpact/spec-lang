#! Tests for base:sys:OsDispatch abstract OS dispatch.

Class of SpecUnitTest is TestOsDispatch{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Process()]
	];

	replace List of Str is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testExplicitDispatch(){
		local SampleOsGreeting is g: ();
		Assert:areEqualString('hello-linux', g:forOs(os: 'linux'));
		Assert:areEqualString('hello-macos', g:forOs(os: 'macos'));
		Assert:areEqualString('hello-windows', g:forOs(os: 'windows'));
	}

	Function is testHostOsDispatch(){
		local SampleOsGreeting is g: ();
		local String is os: Process:osName();
		if { os == 'windows' } then {
			Assert:areEqualString('hello-windows', g:value());
		} else {
			if { os == 'macos' } then {
				Assert:areEqualString('hello-macos', g:value());
			} else {
				Assert:areEqualString('hello-linux', g:value());
			}
		}
	}
}

Class of OsDispatch is SampleOsGreeting{
	replace [[String]] is using: [
		['base', 'sys', OsDispatch]
	];

	replace Function of String is linux(){
		return 'hello-linux';
	}

	replace Function of String is macos(){
		return 'hello-macos';
	}

	replace Function of String is windows(){
		return 'hello-windows';
	}
}
