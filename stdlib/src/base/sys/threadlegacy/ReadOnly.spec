#! Package base:sys:threadlegacy
#! Immutable read-only sharing wrapper (`ReadOnly of T`) for pre-built values
#! read concurrently across tasks without locking.

Class is ReadOnly of T{
	replace [String] is namespace: ['base', 'sys', 'threadlegacy'];

	local T is value;

	## Initializes a new [ReadOnly] instance with [value].
	replace Function is init(T is value){
		:value: value;
	}

	local Function is invokeAction(Function is action, T is val){
		action(val);
	}

	## Returns the wrapped read-only value.
	Function of T is get(){
		return value;
	}

	## Invokes [action] with the wrapped read-only value.
	Function is with(Function is action){
		invokeAction(action: action, val: value);
	}
}
