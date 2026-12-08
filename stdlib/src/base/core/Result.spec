#! Package base:core
#! The result-return transport: a value or the error that replaced it.
##
## Jurisdiction (SPECDEV §8): sync operations whose failure is
## EXPECTED and for which no sensible default exists — parsing,
## decoding, lookups that can legitimately miss. "Never Null"
## default-parameter APIs remain the convenience face; this is the
## core they unwrap. Consume via `when` destructuring (construct
## dispatch) or the `try(...)` construct.
##
## The Err variant carries the full error currency — a `SpecError of
## E` with its kind enum, description, and captured stack trace — so
## a result converts to an unwind without information loss:
## `raiseError(try(r))`.

Enum is Result[T, E: Any] {
	[[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Control()]
	];

	replace [String] is namespace: ['base', 'core'];

	Ok(T is value),
	Err(SpecError of E is error),

	## Returns `true` when this result holds an [Ok] value.
	Function of Boolean is isOk(){
		return :ordinal() == 0;
	}

	## Returns `true` when this result holds an [Err] error.
	Function of Boolean is isErr(){
		return :ordinal() == 1;
	}

	## Returns the [Ok] payload, or [default] when this result is [Err].
	Function of T is unwrapOr(T is default){
		return match(on: :, when: [
			Result:Ok: local Function of T(T is v){ return v; },
			Result:Err: local Function of T(SpecError of E is _e){ return default; }
		]);
	}

	## Returns the [Ok] payload, or raises the contained [SpecError] to unwind
	## to the nearest [SpecErrorHandler] or [ThreadScope] supervisor.
	Function of T is unwrapOrRaise(){
		return match(on: :, when: [
			Result:Ok: local Function of T(T is v){ return v; },
			Result:Err: local Function of T(SpecError of E is e){
				return raise(error: e) as T;
			}
		]);
	}

	## Returns the [Ok] payload, or returns `Result:Err(error: e)` directly from
	## the calling function's frame (running the caller's Defer cleanups).
	Function of T is try(){
		return match(on: :, when: [
			Result:Ok: local Function of T(T is v){ return v; },
			Result:Err: local Function of T(SpecError of E is e){
				return returnCaller(value: Result:Err(error: e)) as T;
			}
		]);
	}
}
