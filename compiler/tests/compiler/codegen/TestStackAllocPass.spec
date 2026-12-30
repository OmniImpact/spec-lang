#! Package teststackalloc
#! SpecUnit tests for Phase 1 StackAllocPass (escape-analyzed stack allocation).

Class of SpecUnitTest is TestStackAllocPass{
	replace [String] is namespace: ['teststackalloc'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['compiler', 'opt'];
	replace TestScope is testScope: TestScope:SURFACE;

	held Function of Float is sumLocalLoop(Int is n){
		local Float is acc: 0.0;
		times n { (Int is i)
			local StackPt is p: (x: i as Float, y: (i * 2) as Float);
			acc: acc + p:x + p:y;
		}
		return acc;
	}

	held Function of StackPt is makeEscaping(Float is x, Float is y){
		local StackPt is p: (x: x, y: y);
		return p;
	}

	Function is testNonEscapingLoopSum(){
		local Float is res: TestStackAllocPass:sumLocalLoop(n: 100);
		Assert:areClose(14850.0, res, 0.0001);
	}

	Function is testEscapingReturnPreserved(){
		local StackPt is a: TestStackAllocPass:makeEscaping(x: 3.0, y: 4.0);
		local StackPt is b: TestStackAllocPass:makeEscaping(x: 10.0, y: 20.0);
		Assert:areClose(3.0, a:x, 0.0001);
		Assert:areClose(4.0, a:y, 0.0001);
		Assert:areClose(10.0, b:x, 0.0001);
		Assert:areClose(20.0, b:y, 0.0001);
	}

	Function is testLoopCarriedPrevNotCorrupted(){
		local StackPt is prev: (x: -1.0, y: -2.0);
		local Float is prevSum: 0.0;
		times 10 { (Int is i)
			local StackPt is cur: (x: i as Float, y: (i + 1) as Float);
			prevSum: prevSum + prev:x;
			prev: cur;
		}
		Assert:areClose(35.0, prevSum, 0.0001);
		Assert:areClose(9.0, prev:x, 0.0001);
		Assert:areClose(10.0, prev:y, 0.0001);
	}

	Function is testEscapingIntoListPreserved(){
		local [StackPt] is pts: [];
		times 5 { (Int is i)
			local StackPt is p: (x: i as Float, y: (i * 10) as Float);
			pts:push(item: p);
		}
		Assert:areEqualInt(5, pts:length());
		Assert:areClose(0.0, pts:get(index: 0):x, 0.0001);
		Assert:areClose(40.0, pts:get(index: 4):y, 0.0001);
	}

	Function is testEmittedIrUsesAllocaForNonEscapingLoop(){
		local String is tmp: Uri:systemTempDir();
		local String is pid: Process:getPid() as String;
		local String is srcPath: "{{tmp}}/spec_stack_alloc_{{pid}}.spec";
		local String is llPath: "{{tmp}}/spec_stack_alloc_{{pid}}.ll";
		local String is binPath: "{{tmp}}/spec_stack_alloc_{{pid}}_bin";
		local String is src: "Class is ProbeApp{\n\treplace [String] is namespace: ['p'];\n\theld Function of Float is go(Int is n){\n\t\tlocal Float is s: 0.0;\n\t\ttimes n { (Int is i)\n\t\t\tlocal P2 is p: (x: i as Float, y: 1.0);\n\t\t\ts: s + p:x + p:y;\n\t\t}\n\t\treturn s;\n\t}\n\treplace Function is init(){ ProbeApp:go(n: 5); }\n}\nClass is P2{\n\treplace [String] is namespace: ['p'];\n\tFloat is x: 0.0;\n\tFloat is y: 0.0;\n}\n";
		Assert:isTrue(File:fileWriteResult(path: srcPath, content: src):isOk());
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '-i', srcPath, '-o', binPath, '-s', 'stdlib/src', '-s', 'plugins/specobj/src', '-s', 'plugins/specstruct/src', '--emit-llvm', llPath, '--quiet'])
		);
		Assert:areEqualInt(0, rc);
		local String is ll: File:fileRead(path: llPath, default: '');
		Assert:isTrue(ll:contains(needle: 'alloca %struct.P2, align 8'));
		File:fileRemove(path: srcPath);
		File:fileRemove(path: llPath);
		File:fileRemove(path: binPath);
	}
}

Class is StackPt{
	replace [String] is namespace: ['teststackalloc'];

	Float is x: 0.0;
	Float is y: 0.0;
}
