#! Package suithelloworld:model
#! Domain model holding the click count.

Class is ClickCounterModel{
	replace [String] is namespace: ['suithelloworld', 'model'];

	Int is clickCount: 0;

	## Increments [clickCount] by 1 and returns the new total.
	Function of Int is increment(){
		:clickCount++;
		return :clickCount;
	}
}
