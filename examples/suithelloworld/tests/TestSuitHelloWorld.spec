#! specunit: suite

Class of SpecUnitTest is TestSuitHelloWorld{
	replace [String] is namespace: ['suithelloworld', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout', [Center, Node]],
		['base', 'stitch', [SuitView, Button]],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', [AppConsts, AppIcons]]
	];

	Function is testModelIncrements(){
		local ClickCounterModel is model: ClickCounterModel();
		Assert:areEqualInt(0, model:clickCount);
		Assert:areEqualInt(1, model:increment());
		Assert:areEqualInt(2, model:increment());
		Assert:areEqualInt(2, model:clickCount);
	}

	Function is testViewModelClickUpdatesLabel(){
		local ClickCounterViewModel is vm: ClickCounterViewModel();
		Assert:areEqualString('You have Clicked me 0 times.', vm:buttonLabel:current());

		vm:recordClick();
		Assert:areEqualString('You have Clicked me 1 times.', vm:buttonLabel:current());

		vm:recordClick();
		Assert:areEqualString('You have Clicked me 2 times.', vm:buttonLabel:current());
	}

	Function is testUnbundledIconReturnsEmpty(){
		Assert:areEqualString('', AppIcons:appIcon());
	}

	Function is testStitchButtonAutoBindsEmitter(){
		local ClickCounterViewModel is vm: ClickCounterViewModel();
		local ClickCounterView is view: ClickCounterView(vm: vm);
		local Node is root: view:onCreate();
		local Button is btn: root:children:get(index: 0) as Button;
		Assert:areEqualString('You have Clicked me 0 times.', btn:label);

		vm:recordClick();
		Assert:areEqualString('You have Clicked me 1 times.', btn:label);
	}

	Function is testHeadlessAppRendersFrames(){
		local Int is frames: SuitApp(title: AppConsts:APP_TITLE):setRootView(
			view: ClickCounterView(vm: ClickCounterViewModel())
		):runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
