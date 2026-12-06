#! Fixture target compiled with `spec --debug` for [TestSpecDbg].

Class is DebugTarget{
	replace [String] is namespace: ['specdbg', 'fixture'];

	merge [[String]] is using: [
		['base', 'sys', as Output()],
		['base', 'struct', Array]
	];

	replace Function is init(){
		local Int is answer: 42;
		local String is greeting: 'Hello SpecDbg';
		local Array of Int is items: Array([10, 20, 30]);
		local Int is total: answer + items:length();
		Output:line("{{greeting}}: {{total}}");
	}
}
