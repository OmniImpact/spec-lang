#! Package base:plugin:specnative
#! Per-function analysis and code-generation plan populated by [INativePass]
#! passes in [NativePipeline] and consumed read-only by function lowering.

Class is NativeFnPlan{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]]
	];

	## Maps non-address-taken scalar `Alloca` slot name -> callee-saved GP register (`RBX`, `R12`..`R15`).
	Map of Int is allocaRegs: Map();
	## Maps read-only integer `IrParam` name -> callee-saved GP register.
	Map of Int is paramRegs: Map();
	## Maps hot multi-use integer SSA value name -> callee-saved GP register.
	Map of Int is ssaRegs: Map();
	## Ordered list of callee-saved GP registers used by the function.
	Array of Int is usedRegs: Array();
	## Set of volatile scratch registers (`R8`, `R9`, `R11`) reserved function-wide for leaf GP values.
	Map of Boolean is leafScratchReserved: Map();
	## Maps hot call-free float `Alloca` / SSA value name -> XMM register (`XMM2`..`XMM15`).
	Map of Int is xmmRegs: Map();
	## Total operand use count of every `%name` across the function.
	Map of Int is useCounts: Map();
	## Set of `%name` slots whose address escaped beyond direct `Load`/`Store`.
	Map of Boolean is addrTaken: Map();
	## Set of `%name` slots created by scalar `Alloca`.
	Map of Boolean is scalarAllocas: Map();
	## Set of `Alloca` slots unconditionally written in block 0 before any read (skip zero-init).
	Map of Boolean is skipZeroInit: Map();
	## Per-block loop nesting depth indexed by block index (`0` = outside loops).
	Array of Int is blockLoopDepths: Array();
	## Per-block cold-path marker indexed by block index (e.g., panic / error unwind blocks).
	Array of Boolean is blockIsCold: Array();
	## Ordered block indices for emission (hot path first, cold blocks moved to tail).
	Array of Int is blockOrder: Array();
	## True when the function contains zero returning calls (eligible for cross-block XMM / leaf GP regs).
	Boolean is isLeaf: false;
	## True when the function contains any non-inlined call (including noreturn panic traps).
	Boolean is hasAnyCall: false;
	## True when the function can skip frame setup (`!debugMode && isLeaf && !hasAnyCall && usedRegs == 0`).
	Boolean is isFramelessLeaf: false;

	replace Function is init(){
	}
}
