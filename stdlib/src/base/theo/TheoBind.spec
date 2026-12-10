#! Package base:theo
#! Shared reactive property-unwrapping helpers for union-typed `base:theo` widget parameters.

## Unwraps static values or subscribes to reactive `base:signal` emitters on a [Widget],
## tracking every subscription in the widget's [SignalBag] for automatic cleanup on [Widget:dispose].
Class is TheoBind{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'theo', Widget]
	];

	## Returns the initial [String] from [prop]; when [prop] is a [TextEmitter],
	## tracks [slot] on [owner] and invokes [onUpdate] on future emissions.
	held Function of String is text(Widget is owner, String | TextEmitter is prop, String is slot, Function is onUpdate){
		return Conditional:match(on: prop, when: [
			String: local Function of String(String is s){ return s; },
			TextEmitter: local Function of String(TextEmitter is em){
				owner:trackBinding(slot: slot, emitter: em, collector: em:collect(onEmit: local Function(String is next){
					Conditional:if({ !owner:isMuted() }, {
						onUpdate(next);
					});
				}));
				return em:current();
			}
		]);
	}

	## Returns the initial [Boolean] from [prop]; when [prop] is a [BoolEmitter],
	## tracks [slot] on [owner] and invokes [onUpdate] on future emissions.
	held Function of Boolean is bool(Widget is owner, Boolean | BoolEmitter is prop, String is slot, Function is onUpdate){
		return Conditional:match(on: prop, when: [
			Boolean: local Function of Boolean(Boolean is b){ return b; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){
				owner:trackBinding(slot: slot, emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					Conditional:if({ !owner:isMuted() }, {
						onUpdate(next);
					});
				}));
				return em:current();
			}
		]);
	}

	## Returns the initial [Int] from [prop]; when [prop] is an [IntEmitter],
	## tracks [slot] on [owner] and invokes [onUpdate] on future emissions.
	held Function of Int is int(Widget is owner, Int | IntEmitter is prop, String is slot, Function is onUpdate){
		return Conditional:match(on: prop, when: [
			Int: local Function of Int(Int is n){ return n; },
			IntEmitter: local Function of Int(IntEmitter is em){
				owner:trackBinding(slot: slot, emitter: em, collector: em:collect(onEmit: local Function(Int is next){
					Conditional:if({ !owner:isMuted() }, {
						onUpdate(next);
					});
				}));
				return em:current();
			}
		]);
	}

	## Returns the initial [Float] from [prop]; when [prop] is a [FloatEmitter],
	## tracks [slot] on [owner] and invokes [onUpdate] on future emissions.
	held Function of Float is float(Widget is owner, Float | FloatEmitter is prop, String is slot, Function is onUpdate){
		return Conditional:match(on: prop, when: [
			Float: local Function of Float(Float is f){ return f; },
			FloatEmitter: local Function of Float(FloatEmitter is em){
				owner:trackBinding(slot: slot, emitter: em, collector: em:collect(onEmit: local Function(Float is next){
					Conditional:if({ !owner:isMuted() }, {
						onUpdate(next);
					});
				}));
				return em:current();
			}
		]);
	}

	## Returns the initial `[String]` from [prop]; when [prop] is a [StringListEmitter],
	## tracks [slot] on [owner] and invokes [onUpdate] with `[String]` on future emissions.
	held Function of [String] is stringList(Widget is owner, [String] | StringListEmitter is prop, String is slot, Function is onUpdate){
		return Conditional:match(on: prop, when: [
			List: local Function of [String]([String] is items){ return items; },
			StringListEmitter: local Function of [String](StringListEmitter is em){
				owner:trackBinding(slot: slot, emitter: em, collector: em:collect(onEmit: {
					Conditional:if({ !owner:isMuted() }, {
						onUpdate(em:current());
					});
				}));
				return em:current();
			}
		]);
	}
}
