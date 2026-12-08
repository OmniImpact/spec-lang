#! specunit: suite

Class of SpecUnitTest is TestHelloWorld{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		[Greeter]
	];

	replace [Str] is testGroup: ['examples', 'helloworld'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testGreet(){
		local Greeter is g: ();
		Assert:areEqualString('Hello World', g:greet(greeting: 'Hello', name: 'World'));
		Assert:areEqualString('Hi User', g:greet(greeting: 'Hi', name: 'User'));
	}

}
