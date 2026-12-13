#! specunit: suite
#! Unit tests for SpecMedia coordinator and base:media:MediaRegistry.

Class of SpecUnitTest is TestSpecMedia{
	replace [String] is namespace: ['specmedia', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'media', MediaRegistry],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'coordinator', SpecMediaCoordinator]
	];

	replace [Str] is testGroup: ['examples', 'specmedia'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testMediaRegistryDefaultsAndCoordinatorTree(){
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		Assert:areEqualInt(0, libs:length());
		local Array of String is emptyCodecs: MediaRegistry:shared:supportedCodecs(lib: 'ffmpeg', kind: 'audio', appName: 'specmedia');
		Assert:areEqualInt(0, emptyCodecs:length());

		local SpecMediaCoordinator is coord: ();
		local Array of TreeNode is roots: coord:codecTreeRoots();
		Assert:areEqualInt(1, roots:length());
		Assert:areEqualString('none', roots:get(index: 0):id);
	}
}
