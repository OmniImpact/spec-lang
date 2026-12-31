#! specunit: suite
#! Unit tests for `specthumb` icon extraction, PNG rendering, and ELF `SPEC` header stamping.

Class of SpecUnitTest is SpecThumbTest{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', [Array, List]],
		['base', 'sys', [Bundle, as File(), FileStream, as Process()]],
		['specthumb', [DesktopInstaller, ThumbRenderer]]
	];

	replace [Str] is testGroup: ['utilities', 'specthumb'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testElfStampAndIconThumbnailRender(){
		local String is tmpBin: "/tmp/specthumb_test_{{Process:getPid()}}.bin";
		local String is tmpPng: "/tmp/specthumb_test_{{Process:getPid()}}.png";
		local FileStream is fs: ();
		Assert:isTrue(fs:open(path: tmpBin, mode: 'wb'));
		local List of Byte is elfHdr: [
			127 as Byte, 69 as Byte, 76 as Byte, 70 as Byte,
			2 as Byte, 1 as Byte, 1 as Byte, 0 as Byte,
			0 as Byte, 0 as Byte, 0 as Byte, 0 as Byte,
			0 as Byte, 0 as Byte, 0 as Byte, 0 as Byte
		];
		fs:writeBytes(data: elfHdr);
		local String is svg: "<svg viewBox=\"0 0 32 32\"><rect x=\"4\" y=\"4\" width=\"24\" height=\"24\" fill=\"#4682d4\"/></svg>";
		local Array of String is dests: Array([ThumbRenderer:BUNDLED_ICON_PATH]);
		local Array of String is payloads: Array([svg]);
		local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
		fs:writeString(text: blob);
		fs:close();
		Assert:isTrue(Bundle:stampElfHeader(path: tmpBin));

		local String is rawBin: File:fileReadResult(path: tmpBin):unwrapOr(default: '');
		Assert:areEqualInt(83, rawBin:byteAt(index: 9));
		Assert:areEqualInt(80, rawBin:byteAt(index: 10));
		Assert:areEqualInt(69, rawBin:byteAt(index: 11));
		Assert:areEqualInt(67, rawBin:byteAt(index: 12));

		Assert:isTrue(ThumbRenderer:renderExecutableIcon(inputPath: tmpBin, outputPath: tmpPng, sizePx: 64));
		local String is pngBytes: File:fileReadResult(path: tmpPng):unwrapOr(default: '');
		Assert:isTrue(pngBytes:byteLength() > 32);
		Assert:areEqualInt(137, pngBytes:byteAt(index: 0));
		Assert:areEqualInt(80, pngBytes:byteAt(index: 1));
		Assert:areEqualInt(78, pngBytes:byteAt(index: 2));
		Assert:areEqualInt(71, pngBytes:byteAt(index: 3));

		File:fileRemove(path: tmpBin);
		File:fileRemove(path: tmpPng);
	}

	Function is testDesktopTemplates(){
		local String is xml: DesktopInstaller:buildMimeXml();
		Assert:isTrue(xml:contains(needle: 'application/x-spec-bundle'));
		Assert:isTrue(xml:contains(needle: 'offset="9" value="SPEC"'));
		local String is entry: DesktopInstaller:buildThumbnailerEntry(thumbExecPath: '/usr/local/bin/specthumb');
		Assert:isTrue(entry:contains(needle: 'Exec=/usr/local/bin/specthumb %i %o %s'));
	}
}
