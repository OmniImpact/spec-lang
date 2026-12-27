#! Package base:core
#! The enum root: every `Enum of <type> is Name` declaration inherits
#! the Loadable machinery through this root. The full enum contract
#! (`name`, `ordinal`, `value`, `toString`, `values`, `of`) is written
#! directly here in Spec and specialized per value enum at compile time
#! via `:` scope types and `each :variants()`.

## Root of enum DECLARATIONS.
##
## Value enums (payload-less variants) have zero synthesized fields: each
## variant is a `held` singleton instance, and [ScopeSpecializer] unrolls
## `each :variants()` onto each concrete value enum at compile time into
## direct pointer/value comparisons with zero reflection overhead.
## Tagged enums (payload variants) desugar to nested subclasses with
## constant-returning `name()` and `ordinal()` overrides.

Object is Enum{
	replace [String] is namespace: ['base', 'core'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	## The variant name of the receiver.
	##
	## @return: The variant name; '' when the receiver is not a variant.
	Function of String is name(){
		each :variants() { (Any is v)
			if { : == v:ref() } then { return v:name; }
		}
		return '';
	}

	## The declaration-order index of the receiver.
	##
	## @return: The ordinal; -1 when the receiver is not a variant.
	Function of Int is ordinal(){
		each :variants() { (Any is v)
			if { : == v:ref() } then { return v:index; }
		}
		return -1;
	}

	## The backing value associated with the receiver.
	##
	## @return: The variant's backing value.
	Function of BackingType is value(){
		each :variants() { (Any is v)
			if { : == v:ref() } then { return v:tag(); }
		}
		return :firstVariant():tag();
	}

	## Renders the variant's declared name.
	##
	## @return: The variant name.
	replace Function of String is toString(){
		return name();
	}

	## Returns all variant singletons in declaration order.
	##
	## @return: A list of every variant instance.
	held Function of [:] is values(){
		local [:] is all: [];
		each :variants() { (Any is v)
			all:push(item: v:ref());
		}
		return all;
	}

	## Reverse lookup from backing value to variant instance; returns the
	## first variant when [value] does not match any variant.
	##
	## @param value: The backing value to look up.
	## @return: The matching variant, or the first variant on miss.
	held Function of : is of(BackingType is value){
		each :variants() { (Any is v)
			if { value == v:tag() } then { return v:ref(); }
		}
		return :firstVariant();
	}
}
