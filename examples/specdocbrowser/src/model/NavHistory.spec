#! Package specdocbrowser:model
#! Pure back/forward navigation history stack for [BrowserViewModel].

Class is NavHistory{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is currentId: '';
	Array of String is backStack: Array();
	Array of String is forwardStack: Array();

	## Returns `true` when at least one backward entry is available.
	Function of Boolean is canGoBack(){
		return :backStack:length() > 0;
	}

	## Returns `true` when at least one forward entry is available.
	Function of Boolean is canGoForward(){
		return :forwardStack:length() > 0;
	}

	## Clears current location and both stacks.
	Function is clear(){
		:currentId: '';
		:backStack:clear();
		:forwardStack:clear();
	}

	## Navigates forward to [nextId], pushing [currentId] onto [backStack] and clearing [forwardStack].
	Function is visit(String is nextId){
		if({ :currentId != '' && :currentId != nextId }, {
			:backStack:add(item: :currentId);
			:forwardStack:clear();
		});
		:currentId: nextId;
	}

	## Pops the previous entry from [backStack], pushes [currentId] onto [forwardStack], and returns the target ID.
	##
	## @return: Target ID to display, or `''` if [backStack] is empty.
	Function of String is goBack(){
		if({ :backStack:length() == 0 }, { return ''; });
		local Int is idx: :backStack:length() - 1;
		local String is prevId: :backStack:get(index: idx);
		:backStack:removeAt(index: idx);
		if({ :currentId != '' }, {
			:forwardStack:add(item: :currentId);
		});
		:currentId: prevId;
		return prevId;
	}

	## Pops the next entry from [forwardStack], pushes [currentId] onto [backStack], and returns the target ID.
	##
	## @return: Target ID to display, or `''` if [forwardStack] is empty.
	Function of String is goForward(){
		if({ :forwardStack:length() == 0 }, { return ''; });
		local Int is idx: :forwardStack:length() - 1;
		local String is nextId: :forwardStack:get(index: idx);
		:forwardStack:removeAt(index: idx);
		if({ :currentId != '' }, {
			:backStack:add(item: :currentId);
		});
		:currentId: nextId;
		return nextId;
	}
}
