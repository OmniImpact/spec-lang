#! Package base:stitch
#! Shared reactive property-unwrapping helpers for union-typed `base:stitch` widget parameters.

Class is StitchBind{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', [ChartAnnotation, ChartSeries]],
		['base', 'sys', Conditional],
		['base', 'struct', Array],
		['base', 'fabric', [Color, StrokeStyle, TextStyle]],
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', 'layout', Axis],
		['base', 'scrap', TabEdge],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, ListEmitter, SignalBag, StringListEmitter, TextEmitter]]
	];

	## No-op sentinel [SignalBag] used when a caller does not supply a tracking bag.
	held SignalBag is UNTRACKED: (enabled: false);

	## Subscribes [onUpdate] to [emitter] emissions (converting `[String]` to `Array of String`)
	## and returns the initial items as an `Array of String`.
	held Function of Array of String is stringList(StringListEmitter is emitter, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		bag:add(emitter: emitter, collector: emitter:collect(onEmit: local Function([String] is next){
			onUpdate(Array(next));
		}));
		return Array(emitter:current());
	}

	## Returns the initial [Color] from [prop]; when [prop] is an [IntEmitter] (ARGB8888),
	## subscribes [onUpdate] to future emissions.
	held Function of Color is color(Color | IntEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			Color: local Function of Color(Color is c){ return c; },
			IntEmitter: local Function of Color(IntEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(Int is next){ onUpdate(Color:fromArgb(argb: next)); }));
				return Color:fromArgb(argb: em:current());
			}
		]);
	}

	## Returns the initial [String] from [prop]; when [prop] is a [TextEmitter],
	## subscribes [onUpdate] to future emissions.
	held Function of String is text(String | TextEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			String: local Function of String(String is s){ return s; },
			TextEmitter: local Function of String(TextEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(String is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [SvgAsset] from [prop]; when [prop] is a [TextEmitter],
	## subscribes [onUpdate] to future emissions.
	held Function of SvgAsset is svg(String | SvgAsset | TextEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			String: local Function of SvgAsset(String is s){ return SvgAsset(svgSrc: s); },
			SvgAsset: local Function of SvgAsset(SvgAsset is a){ return a; },
			TextEmitter: local Function of SvgAsset(TextEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(String is next){ onUpdate(next); }));
				return SvgAsset(svgSrc: em:current());
			}
		]);
	}

	## Returns the initial [Boolean] from [prop]; when [prop] is a [BoolEmitter],
	## subscribes [onUpdate] to future emissions.
	held Function of Boolean is bool(Boolean | BoolEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			Boolean: local Function of Boolean(Boolean is b){ return b; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [Int] from [prop]; when [prop] is an [IntEmitter],
	## subscribes [onUpdate] to future emissions.
	held Function of Int is int(Int | IntEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			Int: local Function of Int(Int is n){ return n; },
			IntEmitter: local Function of Int(IntEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(Int is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [Float] from [prop]; when [prop] is a [FloatEmitter],
	## subscribes [onUpdate] to future emissions.
	held Function of Float is float(Float | FloatEmitter is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			Float: local Function of Float(Float is f){ return f; },
			FloatEmitter: local Function of Float(FloatEmitter is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(Float is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [Axis] from [prop]; when [prop] is an [EnumEmitter] of [Axis],
	## subscribes [onUpdate] to future emissions.
	held Function of Axis is axis(Axis | EnumEmitter of Axis is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			Axis: local Function of Axis(Axis is a){ return a; },
			EnumEmitter: local Function of Axis(EnumEmitter of Axis is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(Axis is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [TabEdge] from [prop]; when [prop] is an [EnumEmitter] of [TabEdge],
	## subscribes [onUpdate] to future emissions.
	held Function of TabEdge is tabEdge(TabEdge | EnumEmitter of TabEdge is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			TabEdge: local Function of TabEdge(TabEdge is e){ return e; },
			EnumEmitter: local Function of TabEdge(EnumEmitter of TabEdge is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(TabEdge is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [TextStyle] from [prop]; when [prop] is an [EnumEmitter] of [TextStyle],
	## subscribes [onUpdate] to future emissions.
	held Function of TextStyle is textStyle(TextStyle | EnumEmitter of TextStyle is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			TextStyle: local Function of TextStyle(TextStyle is s){ return s; },
			EnumEmitter: local Function of TextStyle(EnumEmitter of TextStyle is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(TextStyle is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial [StrokeStyle] from [prop]; when [prop] is an [EnumEmitter] of [StrokeStyle],
	## subscribes [onUpdate] to future emissions.
	held Function of StrokeStyle is strokeStyle(StrokeStyle | EnumEmitter of StrokeStyle is prop, Function is onUpdate, SignalBag is bag: StitchBind:UNTRACKED){
		return Conditional:match(on: prop, when: [
			StrokeStyle: local Function of StrokeStyle(StrokeStyle is s){ return s; },
			EnumEmitter: local Function of StrokeStyle(EnumEmitter of StrokeStyle is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function(StrokeStyle is next){ onUpdate(next); }));
				return em:current();
			}
		]);
	}

	## Returns the initial `Array of ChartSeries` from [prop]; when [prop] is a `ListEmitter of ChartSeries`,
	## subscribes [onUpdate] (receiving `Array of ChartSeries`) to future emissions.
	held Function of Array of ChartSeries is chartSeriesList(
		Array of ChartSeries | ListEmitter of ChartSeries is prop,
		Function is onUpdate,
		SignalBag is bag: StitchBind:UNTRACKED
	){
		return Conditional:match(on: prop, when: [
			Array: local Function of Array of ChartSeries(Array of ChartSeries is arr){ return arr; },
			ListEmitter: local Function of Array of ChartSeries(ListEmitter of ChartSeries is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function([ChartSeries] is next){ onUpdate(Array(next)); }));
				return Array(em:current());
			}
		]);
	}

	## Returns the initial `Array of ChartAnnotation` from [prop]; when [prop] is a `ListEmitter of ChartAnnotation`,
	## subscribes [onUpdate] (receiving `Array of ChartAnnotation`) to future emissions.
	held Function of Array of ChartAnnotation is chartAnnotationList(
		Array of ChartAnnotation | ListEmitter of ChartAnnotation is prop,
		Function is onUpdate,
		SignalBag is bag: StitchBind:UNTRACKED
	){
		return Conditional:match(on: prop, when: [
			Array: local Function of Array of ChartAnnotation(Array of ChartAnnotation is arr){ return arr; },
			ListEmitter: local Function of Array of ChartAnnotation(ListEmitter of ChartAnnotation is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function([ChartAnnotation] is next){ onUpdate(Array(next)); }));
				return Array(em:current());
			}
		]);
	}

	## Returns the initial `Array of Float` from [prop]; when [prop] is a `ListEmitter of Float`,
	## subscribes [onUpdate] (receiving `Array of Float`) to future emissions.
	held Function of Array of Float is floatList(
		Array of Float | ListEmitter of Float is prop,
		Function is onUpdate,
		SignalBag is bag: StitchBind:UNTRACKED
	){
		return Conditional:match(on: prop, when: [
			Array: local Function of Array of Float(Array of Float is arr){ return arr; },
			ListEmitter: local Function of Array of Float(ListEmitter of Float is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function([Float] is next){ onUpdate(Array(next)); }));
				return Array(em:current());
			}
		]);
	}

	## Returns the initial `Array of String` from [prop]; when [prop] is a `ListEmitter of String`,
	## subscribes [onUpdate] (receiving `Array of String`) to future emissions.
	held Function of Array of String is stringArrayList(
		Array of String | ListEmitter of String is prop,
		Function is onUpdate,
		SignalBag is bag: StitchBind:UNTRACKED
	){
		return Conditional:match(on: prop, when: [
			Array: local Function of Array of String(Array of String is arr){ return arr; },
			ListEmitter: local Function of Array of String(ListEmitter of String is em){
				bag:add(emitter: em, collector: em:collect(onEmit: local Function([String] is next){ onUpdate(Array(next)); }));
				return Array(em:current());
			}
		]);
	}
}
