#! specunit: suite
#! Unit tests for base:wardrobe:RecentDocumentsView and base:wardrobe:RecentAction.

Class of SpecUnitTest is TestRecentDocumentsView{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'signal', [ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Constraints, Rect, Size]],
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]]
	];

	replace [Str] is testGroup: ['stdlib', 'wardrobe'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testReactiveItemsLayoutAndDispose(){
		local ListEmitter of String is recents: ();
		local TextEmitter is status: (initial: 'Ready');
		local Int is newClicks: 0;
		local Int is openClicks: 0;
		local Int is selectedIdx: -1;
		local Int is removedIdx: -1;

		local RecentDocumentsView is view: (
			title: 'Demo IDE',
			subtitle: 'Start a project',
			recentHeader: 'Recent Projects',
			emptyText: 'No recent projects.',
			itemsEmitter: recents,
			hasItemsEmitter: true,
			statusText: status,
			showStatus: true,
			allowRemove: true,
			onSelect: local Function(Int is idx){ selectedIdx: idx; },
			onRemove: local Function(Int is idx){ removedIdx: idx; },
			actions: Array([
				RecentAction(label: 'New', primary: true, onClick: local Function(){ newClicks++; }),
				RecentAction(label: 'Open', onClick: local Function(){ openClicks++; })
			])
		);

		Assert:areEqualInt(0, view:itemCount());
		recents:emit(value: ['/tmp/proj-a', '/tmp/proj-b']);
		Assert:areEqualInt(2, view:itemCount());

		local Size is sz: view:measure(c: Constraints(minW: 0, maxW: 600, minH: 0, maxH: 500));
		Assert:isTrue(sz:width > 0 && sz:height > 0);
		view:arrange(bounds: Rect(x: 0, y: 0, width: sz:width, height: sz:height));

		view:setItems(next: Array(['/tmp/proj-c']));
		Assert:areEqualInt(1, view:itemCount());

		view:dispose();
		Assert:areEqualInt(0, newClicks);
		Assert:areEqualInt(0, openClicks);
		Assert:areEqualInt(-1, selectedIdx);
		Assert:areEqualInt(-1, removedIdx);
	}
}
