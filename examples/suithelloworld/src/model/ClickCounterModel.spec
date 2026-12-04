#! Package suithelloworld:model
#! Pure data model holding the click count.

Class is ClickCounterModel{
	replace [String] is namespace: ['suithelloworld', 'model'];

	Int is clickCount: 0;
}
