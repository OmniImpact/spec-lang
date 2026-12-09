#! specunit: suite
#! Unit tests for [Greeter] and [HelloWorld].

Class of SpecUnitTest is TestHelloWorld{
	replace [String] is namespace: ['helloworld', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['helloworld', Greeter]
	];

	replace [Str] is testGroup: ['examples', 'helloworld'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testGreet(){
		local Greeter is g: ();
		Assert:areEqualString('Hello World', g:greet(greeting: 'Hello', name: 'World'));
		Assert:areEqualString('Hi User', g:greet(greeting: 'Hi', name: 'User'));
		Assert:areEqualString('Hello ', g:greet(greeting: 'Hello', name: ''));
		Assert:areEqualString('Hola Spec 🚀', g:greet(greeting: 'Hola', name: 'Spec 🚀'));
	}
}
