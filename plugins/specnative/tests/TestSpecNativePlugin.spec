#! specunit: suite
#! Unit tests for [SpecNativePlugin] capability checks, fallback to [SpecLlvmPlugin],
#! [ByteBuf], and [Elf64Writer] ELF64 executable header generation.

Class of SpecUnitTest is TestSpecNativePlugin{
	replace [String] is namespace: ['tests', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'plugin', BackendRegistry],
		['base', 'plugin', 'specllvm', SpecLlvmPlugin],
		['base', 'plugin', 'specnative', [ByteBuf, Elf64Writer, SpecNativePlugin]],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['plugins', 'specnative'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testSupportsLinuxDevOnly(){
		local SpecNativePlugin is native: ();
		Assert:areEqualString('specnative', native:name());
		Assert:isTrue(native:description():length() > 0);
		Assert:isTrue(native:supports(targetOs: 'linux', buildMode: 'dev'));
		Assert:isFalse(native:supports(targetOs: 'linux', buildMode: 'release'));
		Assert:isFalse(native:supports(targetOs: 'linux', buildMode: 'debug'));
		Assert:isFalse(native:supports(targetOs: 'macos', buildMode: 'dev'));
		Assert:isFalse(native:supports(targetOs: 'windows', buildMode: 'dev'));
	}

	Function is testFallbackToSpecLlvmForUnsupportedTargets(){
		local BackendRegistry is reg: BackendRegistry:empty();
		reg:register(plugin: SpecNativePlugin());
		reg:register(plugin: SpecLlvmPlugin());

		local Array of String is order: Array(['specnative', 'specllvm']);
		Assert:areEqualInt(0, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'dev'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'macos', buildMode: 'dev'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'release'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'windows', buildMode: 'debug'));

		local Array of String is onlyNative: Array(['specnative']);
		Assert:areEqualInt(-1, reg:findFirstSupportedIndex(order: onlyNative, targetOs: 'linux', buildMode: 'release'));
	}

	Function is testElf64ExecutableMagicAndHeader(){
		local ByteBuf is text: ();
		text:writeU8(v: 0xC3); # ret
		local Elf64Writer is writer: ();
		local ByteBuf is exe: writer:buildExecutable(textBuf: text, entryCodeOffset: 0);
		Assert:isTrue(exe:length() >= 129);
		Assert:areEqualInt(0x7F, exe:byteAt(index: 0));
		Assert:areEqualInt(69, exe:byteAt(index: 1)); # 'E'
		Assert:areEqualInt(76, exe:byteAt(index: 2)); # 'L'
		Assert:areEqualInt(70, exe:byteAt(index: 3)); # 'F'
		Assert:areEqualInt(2, exe:byteAt(index: 4)); # ELFCLASS64
		Assert:areEqualInt(2, exe:byteAt(index: 16)); # ET_EXEC
		Assert:areEqualInt(62, exe:byteAt(index: 18)); # EM_X86_64
	}
}
