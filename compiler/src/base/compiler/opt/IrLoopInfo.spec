#! Package base:compiler:opt
#! Metadata for a reducible natural loop discovered by IrLoopAnalysis.

Class is IrLoopInfo{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	Int is headerIdx: -1;
	Int is preheaderIdx: -1;
	[Int] is latches: [];
	[Int] is bodyBlocks: [];
	[Boolean] is inLoop: [];

	replace Function is init(){
	}

	replace Function is init(Int is headerIdx, Int is preheaderIdx, [Int] is latches, [Int] is bodyBlocks, [Boolean] is inLoop){
		:headerIdx: headerIdx;
		:preheaderIdx: preheaderIdx;
		:latches: latches;
		:bodyBlocks: bodyBlocks;
		:inLoop: inLoop;
	}
}
