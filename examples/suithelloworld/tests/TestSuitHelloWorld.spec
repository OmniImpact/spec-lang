#! specunit: suite

Class of SpecUnitTest is TestSuitHelloWorld{
	replace [String] is namespace: ['suithelloworld', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'suit', SuitApp],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', AppIcons]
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

	Function is testHeadlessAppRendersFrames(){
		local ClickCounterViewModel is vm: ClickCounterViewModel();
		local SuitApp is app: SuitApp(title: 'Suit Hello World');
		local ClickCounterView is view: ClickCounterView(
			vm: vm,
			onInvalidate: { app:requestUiRedraw(); }
		);
		app:setRoot(root: view);

		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
