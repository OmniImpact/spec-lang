# `base:sys:thread` Symbol Guides

<!-- @before base:sys:thread:ThreadScope:open -->
Opens a structured concurrency scope; all tasks spawned inside `body` are joined before `open` returns.
<!-- @after base:sys:thread:ThreadScope:open -->
```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, Channel]]
];

local Channel of Int is results: Channel:bounded(capacity: 2);
ThreadScope:open(body: local Function(ThreadScope is scope){
	scope:spawn(task: local Function(){
		results:send(item: 42);
	});
	local Int is answer: results:receive(default: 0);
});
```

<!-- @before base:sys:thread:Channel:tryReceive -->
Non-blocking receive that returns `default` immediately when the channel is empty, ideal for UI-thread polling.
<!-- @end -->
