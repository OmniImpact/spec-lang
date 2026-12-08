#! specunit: suite

Class of SpecUnitTest is TestSuitHelloWorld{
	replace [String] is namespace: ['suithelloworld', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout', Node],
		['base', 'stitch', Button],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', [AppConsts, AppIcons]]
	];

	replace [Str] is testGroup: ['examples', 'suithelloworld'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testModelDefaultsToZero(){
		local ClickCounterModel is model: ();
		Assert:areEqualInt(0, model:clickCount);
	}

	Function is testViewModelClickUpdatesLabel(){
		local ClickCounterViewModel is vm: ();
		Assert:areEqualString('You have Clicked me 0 times.', vm:buttonLabel:current());

		vm:onClick();
		Assert:areEqualString('You have Clicked me 1 times.', vm:buttonLabel:current());

		vm:onClick();
		Assert:areEqualString('You have Clicked me 2 times.', vm:buttonLabel:current());
	}

	Function is testUnbundledIconReturnsEmpty(){
		Assert:areEqualString('', AppIcons:appIcon());
	}

	Function is testStitchButtonAutoBindsEmitter(){
		local ClickCounterViewModel is vm: ();
		local ClickCounterView is view: (vm: vm);
		local Node is root: view:onCreate();
		local Button is btn: root:children:get(index: 0):children:get(index: 0) as Button;
		Assert:areEqualString('You have Clicked me 0 times.', btn:label);

		vm:onClick();
		Assert:areEqualString('You have Clicked me 1 times.', btn:label);
	}

	Function is testHeadlessAppRendersFrames(){
		local Int is frames: SuitApp(title: AppConsts:APP_TITLE):setRootView(
			view: ClickCounterView(vm: ClickCounterViewModel())
		):runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
