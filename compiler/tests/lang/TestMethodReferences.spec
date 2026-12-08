#! specunit: suite
#! Tests first-class method references: bound instance methods (obj:m, :m, expr():m),
#! bind-time vtable dispatch on interfaces/subclasses, held method references,
#! overload disambiguation via typed Function signatures, default-arg thunks,
#! ARC retention of bound receivers, and negative diagnostics.

Class of SpecUnitTest is TestMethodReferences{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'closures'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Int is selfHits: 0;

	Function is bumpSelf(Int is delta){
		selfHits: selfHits + delta;
	}

	Function of Int is invokeIntFn(Function of Int(Int) is fn, Int is v){
		return fn(v);
	}

	Function of String is invokeStrFn(Function of String(String) is fn, String is s){
		return fn(s);
	}

	Function of Function of Int() is makeCounterClosure(){
		local MethodRefCounter is c: ();
		c:add(delta: 40);
		return c:current;
	}

	Function is testBoundInstanceAndSelfMethodRefs(){
		local MethodRefCounter is counter: ();
		local Function(Int) is addFn: counter:add;
		local Function of Int() is getFn: counter:current;
		addFn(10);
		addFn(32);
		Assert:areEqualInt(42, getFn());

		# Bare self method reference
		local Function(Int) is selfFn: bumpSelf;
		selfFn(3);
		selfFn(4);
		Assert:areEqualInt(7, selfHits);

		# Chained path receiver: holder:counter:add
		local MethodRefHolder is holder: ();
		local Function(Int) is chainedAdd: holder:counter:add;
		chainedAdd(15);
		Assert:areEqualInt(15, holder:counter:current());

		# FieldAccess on call expression: receiver evaluated once at bind time
		local MethodRefFactory is fac: ();
		local Function of Int() is onceFn: fac:nextCounter():current;
		Assert:areEqualInt(1, fac:calls);
		Assert:areEqualInt(100, onceFn());
		Assert:areEqualInt(100, onceFn());
		Assert:areEqualInt(1, fac:calls);

		# ARC retention: receiver survives after creating scope returns
		local Function of Int() is escaped: :makeCounterClosure();
		Assert:areEqualInt(40, escaped());
	}

	Function is testBindTimeVtableDispatch(){
		local IMethodRefGreeter is greeter: MethodRefFancyGreeter();
		local Function of String(String) is greetFn: greeter:greet;
		Assert:areEqualString('Hello, Spec!', greetFn('Spec'));

		local MethodRefBase is b: MethodRefSub();
		local Function of Int(Int) is scoreFn: b:score;
		Assert:areEqualInt(25, scoreFn(5));
	}

	Function is testHeldMethodReferences(){
		local Function of Int(Int, Int) is addFn: MethodRefMath:add;
		Assert:areEqualInt(17, addFn(8, 9));

		local Function of Int(Int) is scaleDefault: MethodRefMath:scale;
		Assert:areEqualInt(30, scaleDefault(3));

		local Function of Int(Int, Int) is scaleExplicit: MethodRefMath:scale;
		Assert:areEqualInt(12, scaleExplicit(3, 4));
	}

	Function is testOverloadsAndDefaultParameters(){
		local MethodRefOverloaded is ov: ();
		local Function of Int(Int) is intPick: ov:transform;
		local Function of String(String) is strPick: ov:transform;
		Assert:areEqualInt(14, intPick(7));
		Assert:areEqualString('hi!', strPick('hi'));

		# Disambiguated via typed Function parameter
		Assert:areEqualInt(20, :invokeIntFn(fn: ov:transform, v: 10));
		Assert:areEqualString('ok!', :invokeStrFn(fn: ov:transform, s: 'ok'));

		# Instance method with default parameter bound at shorter and full arity
		local MethodRefCounter is c: ();
		local Function of Int(Int) is mulDef: c:multiply;
		local Function of Int(Int, Int) is mulFull: c:multiply;
		Assert:areEqualInt(50, mulDef(5));
		Assert:areEqualInt(15, mulFull(5, 3));
	}

	Function of MethodRefPoint is buildPoint(Function of MethodRefPoint(Int, Int) is factory, Int is x, Int is y){
		return factory(x, y);
	}

	Function is testConstructorFactoryReferences(){
		# Implicit default 0-arg constructor
		local Function of MethodRefCounter() is makeCounter: MethodRefCounter:init;
		local MethodRefCounter is c: makeCounter();
		c:add(delta: 5);
		Assert:areEqualInt(5, c:current());

		# Explicit multi-arg constructor passed as first-class factory
		local Function of MethodRefPoint(Int, Int) is mkPt: MethodRefPoint:init;
		local MethodRefPoint is p1: mkPt(3, 4);
		Assert:areEqualInt(3, p1:x);
		Assert:areEqualInt(4, p1:y);
		local MethodRefPoint is p2: :buildPoint(factory: MethodRefPoint:init, x: 7, y: 8);
		Assert:areEqualInt(15, p2:x + p2:y);

		# Constructor with default parameter at shorter and full arity
		local Function of MethodRefScaled(Int) is mkDefScale: MethodRefScaled:init;
		local Function of MethodRefScaled(Int, Int) is mkFullScale: MethodRefScaled:init;
		Assert:areEqualInt(60, mkDefScale(6):val);
		Assert:areEqualInt(18, mkFullScale(6, 3):val);

		# Overloaded constructors disambiguated by expected Function signature
		local Function of MethodRefMultiCtor(Int) is fromInt: MethodRefMultiCtor:init;
		local Function of MethodRefMultiCtor(String) is fromStr: MethodRefMultiCtor:init;
		Assert:areEqualString('int:9', fromInt(9):tag);
		Assert:areEqualString('str:hi', fromStr('hi'):tag);

		# Inherited constructor on subclass
		local Function of MethodRefSubPoint(Int, Int) is mkSub: MethodRefSubPoint:init;
		local MethodRefSubPoint is sp: mkSub(10, 20);
		Assert:areEqualInt(30, sp:x + sp:y);
		Assert:areEqualString('sub', sp:kind);
	}

	Function is testNegativeMethodReferenceErrors(){
		# Ambiguous overloaded method without expected Function signature
		Assert:compilerRejects(
			source: '''
Class is OvCls{
	Function of Int is f(Int is a){ return a; }
	Function of String is f(String is s){ return s; }
}
Class is BadAmbig{
	replace Function is init(){
		local OvCls is o: ();
		local Function is fn: o:f;
	}
}
''',
			expect: 'is overloaded'
		);

		# No overload matches expected Function signature
		Assert:compilerRejects(
			source: '''
Class is OvCls{
	Function of Int is f(Int is a){ return a; }
}
Class is BadNoMatch{
	replace Function is init(){
		local OvCls is o: ();
		local Function of Int(String) is fn: o:f;
	}
}
''',
			expect: 'No overload of'
		);

		# Held method reached via instance
		Assert:compilerRejects(
			source: '''
Class is HeldCls{
	held Function of Int is h(Int is a){ return a; }
}
Class is BadHeldInst{
	replace Function is init(){
		local HeldCls is c: ();
		local Function of Int(Int) is fn: c:h;
	}
}
''',
			expect: 'is class-scoped'
		);

		# Instance method reached via class name
		Assert:compilerRejects(
			source: '''
Class is InstCls{
	Function of Int is m(Int is a){ return a; }
}
Class is BadClsInst{
	replace Function is init(){
		local Function of Int(Int) is fn: InstCls:m;
	}
}
''',
			expect: 'only held members are'
		);

		# Never-null: union receiver (T | Nothing) must be narrowed before method ref
		Assert:compilerRejects(
			source: '''
Class is TargetCls{
	Function is ping(){}
}
Class is BadUnionRecv{
	replace Function is init(){
		local TargetCls | Nothing is maybe: Nothing;
		local Function() is fn: maybe:ping;
	}
}
''',
			expect: 'Cannot access member'
		);

		# Private (local) method cannot be referenced from outside its class
		Assert:compilerRejects(
			source: '''
Class is SecretCls{
	local Function is hidden(){}
}
Class is BadVisRef{
	replace Function is init(){
		local SecretCls is s: ();
		local Function() is fn: s:hidden;
	}
}
''',
			expect: 'local'
		);

		# Interface constructor reference is rejected
		Assert:compilerRejects(
			source: '''
Interface is IFoo{
	Function is bar();
}
Class is BadIfaceCtor{
	replace Function is init(){
		local Function of IFoo() is fn: IFoo:init;
	}
}
''',
			expect: 'on interface'
		);

		# Ambiguous overloaded constructor without expected Function signature
		Assert:compilerRejects(
			source: '''
Class is DualCtor{
	replace Function is init(Int is a){}
	replace Function is init(String is s){}
}
Class is BadAmbigCtor{
	replace Function is init(){
		local Function is fn: DualCtor:init;
	}
}
''',
			expect: 'is overloaded'
		);
	}
}

Class is MethodRefCounter{
	Int is total: 0;

	Function is add(Int is delta){
		total: total + delta;
	}

	Function of Int is current(){
		return total;
	}

	Function of Int is multiply(Int is x, Int is factor: 10){
		return x * factor;
	}
}

Class is MethodRefHolder{
	MethodRefCounter is counter: ();
}

Class is MethodRefFactory{
	Int is calls: 0;

	Function of MethodRefCounter is nextCounter(){
		calls: calls + 1;
		local MethodRefCounter is c: ();
		c:add(delta: 100);
		return c;
	}
}

Interface is IMethodRefGreeter{
	Function of String is greet(String is who);
}

Class of IMethodRefGreeter is MethodRefFancyGreeter{
	replace Function of String is greet(String is who){
		return "Hello, {{who}}!";
	}
}

Class is MethodRefBase{
	Function of Int is score(Int is x){
		return x;
	}
}

Class of MethodRefBase is MethodRefSub{
	replace Function of Int is score(Int is x){
		return x * x;
	}
}

Class is MethodRefMath{
	held Function of Int is add(Int is a, Int is b){
		return a + b;
	}

	held Function of Int is scale(Int is x, Int is factor: 10){
		return x * factor;
	}
}

Class is MethodRefOverloaded{
	Function of Int is transform(Int is x){
		return x * 2;
	}

	Function of String is transform(String is s){
		return s . '!';
	}
}

Class is MethodRefPoint{
	Int is x: 0;
	Int is y: 0;

	replace Function is init(Int is px, Int is py){
		x: px;
		y: py;
	}
}

Class of MethodRefPoint is MethodRefSubPoint{
	String is kind: 'sub';
}

Class is MethodRefScaled{
	Int is val: 0;

	replace Function is init(Int is n, Int is factor: 10){
		val: n * factor;
	}
}

Class is MethodRefMultiCtor{
	String is tag: '';

	replace Function is init(Int is n){
		tag: "int:{{n}}";
	}

	replace Function is init(String is s){
		tag: "str:{{s}}";
	}
}
