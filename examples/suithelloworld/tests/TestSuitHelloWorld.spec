#! specunit: suite

Class of SpecUnitTest is TestSuitHelloWorld{
	replace [String] is namespace: ['suithelloworld', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'suit', SuitApp],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView]
	];

	Function is testModelDefaultsAndIncrement(){
		local ClickCounterModel is model: ClickCounterModel();
		Assert:areEqualString('Suit Hello World', model:appName);
		Assert:areEqualString('0.1.0', model:version);
		Assert:areEqualInt(0, model:clickCount);

		Assert:areEqualInt(1, model:increment());
		Assert:areEqualInt(2, model:increment());
		Assert:areEqualInt(2, model:clickCount);
	}

	Function is testViewModelClickUpdatesLabel(){
		local ClickCounterViewModel is vm: ClickCounterViewModel();
		Assert:areEqualInt(0, vm:clickCount:current());
		Assert:areEqualString('You have Clicked me 0 times.', vm:buttonLabel:current());

		vm:recordClick();
		Assert:areEqualInt(1, vm:clickCount:current());
		Assert:areEqualString('You have Clicked me 1 times.', vm:buttonLabel:current());

		vm:recordClick();
		Assert:areEqualInt(2, vm:clickCount:current());
		Assert:areEqualString('You have Clicked me 2 times.', vm:buttonLabel:current());
	}

	Function is testIconLoads(){
		local String is svg: ClickCounterView():loadAppIcon();
		Assert:isTrue(svg:contains(needle: '<svg'));
	}

	Function is testHeadlessAppRendersFrames(){
		local ClickCounterViewModel is vm: ClickCounterViewModel();
		local SuitApp is app: ClickCounterView():build(vm: vm);
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
