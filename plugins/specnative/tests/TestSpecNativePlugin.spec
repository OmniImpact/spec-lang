#! specunit: suite
#! Unit tests for [SpecNativePlugin] placeholder capability checks and fallback to [SpecLlvmPlugin].

Class of SpecUnitTest is TestSpecNativePlugin{
	replace [String] is namespace: ['tests', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'plugin', BackendRegistry],
		['base', 'plugin', 'specllvm', SpecLlvmPlugin],
		['base', 'plugin', 'specnative', SpecNativePlugin],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['plugins', 'specnative'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testSupportsNoOsAndNoBuildMode(){
		local SpecNativePlugin is native: ();
		Assert:areEqualString('specnative', native:name());
		Assert:isTrue(native:description():length() > 0);
		local Array of String is oses: Array(['linux', 'macos', 'windows']);
		local Array of String is modes: Array(['debug', 'dev', 'release']);
		times oses:length() { (Int is oi)
			local String is os: oses:get(index: oi);
			times modes:length() { (Int is mi)
				local String is mode: modes:get(index: mi);
				Assert:isFalse(native:supports(targetOs: os, buildMode: mode));
			}
		}
	}

	Function is testFallbackToSpecLlvm(){
		local BackendRegistry is reg: BackendRegistry:empty();
		reg:register(plugin: SpecNativePlugin());
		reg:register(plugin: SpecLlvmPlugin());

		local Array of String is order: Array(['specnative', 'specllvm']);
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'dev'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'macos', buildMode: 'release'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'windows', buildMode: 'debug'));

		local Array of String is onlyNative: Array(['specnative']);
		Assert:areEqualInt(-1, reg:findFirstSupportedIndex(order: onlyNative, targetOs: 'linux', buildMode: 'release'));
	}
}
