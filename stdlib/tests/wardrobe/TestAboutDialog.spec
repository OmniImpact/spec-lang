#! specunit: suite
#! Unit tests for base:wardrobe:AboutInfo and base:wardrobe:AboutDialog.

Class of SpecUnitTest is TestAboutDialog{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'signal', BoolEmitter],
		['base', 'sys', DateTime],
		['base', 'wardrobe', [AboutDialog, AboutInfo]]
	];

	replace [Str] is testGroup: ['stdlib', 'wardrobe'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testAboutInfoParsesJsonAndFormatsLocalBuildDate(){
		local String is raw: '{"name":"specedit","displayName":"SpecEdit","version":"1.2.3","description":"Text Editor","buildTimestamp":1766500924}';
		local AboutInfo is info: AboutInfo:fromJson(raw: raw);
		Assert:areEqualString('specedit', info:name);
		Assert:areEqualString('SpecEdit', info:displayName);
		Assert:areEqualString('SpecEdit', info:title());
		Assert:areEqualString('1.2.3', info:version);
		Assert:areEqualString('Text Editor', info:description);
		Assert:areEqualInt(1766500924, info:buildTimestamp);

		local DateTime is expectedDt: DateTime():fromLocalEpochMs(epochMs: 1766500924 * 1000);
		local String is expectedStr: "{{expectedDt:formatDate()}} {{expectedDt:formatTime()}}";
		Assert:areEqualString(expectedStr, info:formattedBuildDate());

		local AboutInfo is fallbackInfo: AboutInfo:fromJson(raw: '{"name":"myapp"}');
		Assert:areEqualString('myapp', fallbackInfo:title());
		Assert:areEqualString('', fallbackInfo:formattedBuildDate());
	}

	Function is testAboutDialogBuildsAndSamplesStats(){
		local BoolEmitter is open: (initial: false);
		local String is sampleSvg: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"6\" fill=\"#4a90e2\"/></svg>";
		local AboutDialog is dlg: (
			open: open,
			appName: 'DemoApp',
			version: '2.0.0',
			description: 'Demo application description.',
			iconSvg: sampleSvg,
			buildTimestamp: 1766500924
		);
		Assert:areEqualString('About DemoApp', dlg:title);
		local String is stats: dlg:statsSummary();
		Assert:isTrue(stats:contains(needle: 'PID '));
		Assert:isTrue(stats:contains(needle: 'CPU '));
		Assert:isTrue(stats:contains(needle: 'Mem '));

		dlg:stepStats(nowMs: 10000);
		dlg:stepStats(nowMs: 10300);
		dlg:onTick(10600);
		Assert:isTrue(dlg:statsSummary():contains(needle: 'MB'));
	}
}
