#! specunit: suite
#! Unit tests for `base:sys:Bundle` trailer detection, stripping, and non-destructive entry merging.

Class of SpecUnitTest is TestBundle{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'struct', Array],
		['base', 'sys', Bundle]
	];

	replace [Str] is testGroup: ['sys', 'bundle'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testStripTrailerAndUnbundledBytes(){
		local String is fakeExe: 'MACHO_FAKE_EXE_BYTES_0123456789';
		local Bundle is b: (autoLoad: false);
		Assert:areEqualInt(fakeExe:byteLength(), b:trailerOffset(raw: fakeExe));
		Assert:areEqualString(fakeExe, b:stripTrailer(raw: fakeExe));

		local String is blob: b:pack(
			destPaths: Array(['.specbuild/config.json', 'ui/icon.svg']),
			payloads: Array(['{"name":"demo"}', '<svg/>'])
		);
		local String is stitched: fakeExe . blob;
		Assert:areEqualInt(fakeExe:byteLength(), b:trailerOffset(raw: stitched));
		Assert:areEqualString(fakeExe, b:stripTrailer(raw: stitched));
		Assert:isTrue(b:loadFromBytes(raw: stitched));
		Assert:areEqualString('<svg/>', b:readText(path: 'ui/icon.svg'));
	}

	Function is testMergeMissingPreservesExistingAndLetsCallerWin(){
		local Bundle is orig: (autoLoad: false);
		local String is origBlob: orig:pack(
			destPaths: Array(['.specbuild/config.json', 'installer/theme.json']),
			payloads: Array(['{"name":"specinstaller"}', '{"dark":true}'])
		);
		Assert:isTrue(orig:loadFromBytes(raw: 'EXE' . origBlob));

		local Array of String is dests: Array(['installer/meta.json', './installer/theme.json']);
		local Array of String is payloads: Array(['{"name":"app"}', '{"dark":false}']);
		orig:mergeMissing(dests: dests, payloads: payloads);

		Assert:areEqualInt(3, dests:length());
		Assert:areEqualInt(3, payloads:length());
		local String is mergedBlob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
		local Bundle is merged: (autoLoad: false);
		Assert:isTrue(merged:loadFromBytes(raw: mergedBlob));
		Assert:areEqualString('{"name":"app"}', merged:readText(path: 'installer/meta.json'));
		Assert:areEqualString('{"dark":false}', merged:readText(path: 'installer/theme.json'));
		Assert:areEqualString('{"name":"specinstaller"}', merged:readText(path: '.specbuild/config.json'));
	}
}
