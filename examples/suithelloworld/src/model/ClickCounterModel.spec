#! Package suithelloworld:model
#! Domain model for SuitHelloWorld holding application metadata and click count.

Class is ClickCounterModel{
	replace [String] is namespace: ['suithelloworld', 'model'];

	String is appName: 'Suit Hello World';
	String is version: '0.1.0';
	Int is clickCount: 0;

	## Initializes a [ClickCounterModel] with optional [appName], [version], and [clickCount].
	replace Function is init(
		String is appName: 'Suit Hello World',
		String is version: '0.1.0',
		Int is clickCount: 0
	){
		:appName: appName;
		:version: version;
		:clickCount: clickCount;
	}

	## Increments [clickCount] by 1 and returns the new total.
	Function of Int is increment(){
		:clickCount++;
		return :clickCount;
	}
}
