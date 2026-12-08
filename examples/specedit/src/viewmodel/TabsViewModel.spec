#! Package specedit:viewmodel
#! ViewModel owning the reactive tab strip state ([ListEmitter] of titles and [IntEmitter] active index).

Class of BaseViewModel, ITabsViewModel is TabsViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, StringListEmitter]],
		['specedit', 'model', EditorModel],
		['specedit', 'viewmodel', BaseViewModel],
		['specedit', 'viewmodel', 'interfaces', ITabsViewModel]
	];

	StringListEmitter is tabTitles: (initial: []);
	IntEmitter is selectedIndex: (initial: -1);

	Function is selectHandler: local Function(Int is _idx){};
	Function is reorderHandler: local Function(Int is _from, Int is _to){};
	Function is closeHandler: local Function(Int is _idx){};
	Function is contextMenuHandler: local Function(Int is _idx, Int is _x, Int is _y){};

	replace Function is init(
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is _from, Int is _to){},
		Function is onClose: local Function(Int is _idx){},
		Function is onContextMenu: local Function(Int is _idx, Int is _x, Int is _y){}
	){
		selectHandler: onSelect;
		reorderHandler: onReorder;
		closeHandler: onClose;
		contextMenuHandler: onContextMenu;
	}

	replace Function of StringListEmitter is getTabTitles(){ tabTitles }
	replace Function of IntEmitter is getSelectedIndex(){ selectedIndex }

	## Rebuilds and emits tab labels and active selection from [documents] and [activeIdx].
	Function is sync(Array of EditorModel is documents, Int is activeIdx){
		local [String] is labels: [];
		times documents:length() { (Int is i)
			local EditorModel is d: documents:get(index: i);
			local String is lbl: if({ d:dirty }, { "{{String:fromCodePoint(code: 8226)}} {{d:documentName}}" }, { d:documentName });
			labels:push(item: lbl);
		}
		tabTitles:emit(value: labels);
		selectedIndex:emit(value: activeIdx);
	}

	replace Function is selectTab(Int is index){ selectHandler(index); }
	replace Function is reorderTab(Int is fromIdx, Int is toIdx){ reorderHandler(fromIdx, toIdx); }
	replace Function is closeTab(Int is index){ closeHandler(index); }
	replace Function is showTabContextMenu(Int is index, Int is x, Int is y){ contextMenuHandler(index, x, y); }
}
