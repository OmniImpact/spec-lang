#! Package base:data
#! Representation of JSON boolean value.

Class is JsonBool{
	replace [String] is namespace: ['base', 'data'];

	local Boolean is val: false;

	## Initializes a new [JsonBool] instance with [value].
	replace Function is init(Boolean is value){
		:val: value;
	}

	## Performs value, returning `true` on success.
	Function of Boolean is value(){
		return :val;
	}

	## Returns a string representation of this [JsonBool].
	replace Function of String is toString(){
		return if({ :val }, { 'true' }, { 'false' });
	}
}
