#! Package specunit:model
#! Compiled test binary ready to be executed by a SpecUnit worker.

Class is ReadyRunItem{
	replace [String] is namespace: ['specunit', 'model'];

	merge [[String]] is using: [
		['specunit', 'model', WorkItem]
	];

	WorkItem is item: ();
	Int is idx: -1;
	String is binPath: '';
	Int is compileCpuUs: 0;
	Int is compileRssKb: 0;

	## Initializes a [ReadyRunItem] for a compiled [item] at [binPath].
	replace Function is init(
		WorkItem is item: (),
		Int is idx: -1,
		String is binPath: '',
		Int is compileCpuUs: 0,
		Int is compileRssKb: 0
	){
		:item: item;
		:idx: idx;
		:binPath: binPath;
		:compileCpuUs: compileCpuUs;
		:compileRssKb: compileRssKb;
	}
}
