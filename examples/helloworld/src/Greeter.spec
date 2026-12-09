#! Package helloworld
#! Greeting helper for HelloWorld.

## Formats personalized greeting strings.
Class is Greeter{
	replace [String] is namespace: ['helloworld'];

	## Returns `"[greeting] [name]"`.
	##
	## @param greeting: Greeting prefix (e.g. `'Hello'`).
	## @param name: Recipient name.
	## @return: Formatted greeting string.
	Function of String is greet(Str is greeting, Str is name){
		"{{greeting}} {{name}}"
	}
}
