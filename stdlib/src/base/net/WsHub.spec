#! Package base:net
#! Thread-safe WebSocket room and broadcast hub for multi-client real-time services.

Class is WsHub{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'net', WebSocket],
		['base', 'struct', [Array, List]],
		['base', 'sys', SpinLock]
	];

	local SpinLock is lock: ();
	local Map of WebSocket is clients: Map();
	local Map of Map of Boolean is rooms: Map();

	## Initializes a new empty [WsHub].
	replace Function is init(){
		lock: SpinLock();
		clients: Map();
		rooms: Map();
	}

	## Registers a [ws] connection under unique [clientId].
	Function is register(String is clientId, WebSocket is ws){
		lock:lock();
		clients:set(key: clientId, value: ws);
		lock:unlock();
	}

	## Unregisters [clientId] from the hub and removes it from all rooms.
	Function is unregister(String is clientId){
		lock:lock();
		clients:remove(key: clientId);
		local Array of String is rNames: rooms:keys();
		local Int is i: 0;
		while { i < rNames:length() } {
			local String is r: rNames:get(index: i, default: '');
			local Map of Boolean is members: rooms:get(key: r, default: Map());
			members:remove(key: clientId);
			i: i + 1;
		}
		lock:unlock();
	}

	## Adds [clientId] to [room].
	Function is join(String is clientId, String is room){
		lock:lock();
		if { !rooms:has(key: room) } then {
			local Map of Boolean is emptyRoom: Map();
			rooms:set(key: room, value: emptyRoom);
		}
		local Map of Boolean is members: rooms:get(key: room, default: Map());
		members:set(key: clientId, value: true);
		lock:unlock();
	}

	## Removes [clientId] from [room].
	Function is leave(String is clientId, String is room){
		lock:lock();
		if { rooms:has(key: room) } then {
			local Map of Boolean is members: rooms:get(key: room, default: Map());
			members:remove(key: clientId);
		}
		lock:unlock();
	}

	## Returns the number of currently registered clients.
	Function of Int is clientCount(){
		lock:lock();
		local Int is n: clients:keys():length();
		lock:unlock();
		return n;
	}

	## Returns the number of clients currently in [room].
	Function of Int is roomSize(String is room){
		lock:lock();
		local Int is n: 0;
		if { rooms:has(key: room) } then {
			n: rooms:get(key: room, default: Map()):keys():length();
		}
		lock:unlock();
		return n;
	}

	## Sends UTF-8 [text] to a single [clientId], returning `true` on success.
	Function of Boolean is sendTo(String is clientId, String is text){
		lock:lock();
		local Boolean is found: clients:has(key: clientId);
		local WebSocket is target: clients:get(key: clientId, default: WebSocket());
		lock:unlock();
		if { !found } then { return false; }
		return target:sendText(text: text);
	}

	local Function of Array of WebSocket is snapshotAll(String is excludeId){
		local Array of WebSocket is targets: Array();
		lock:lock();
		local Array of String is ids: clients:keys();
		local Int is i: 0;
		while { i < ids:length() } {
			local String is id: ids:get(index: i, default: '');
			if { id != excludeId } then {
				targets:add(item: clients:get(key: id, default: WebSocket()));
			}
			i: i + 1;
		}
		lock:unlock();
		return targets;
	}

	local Function of Array of WebSocket is snapshotRoom(String is room, String is excludeId){
		local Array of WebSocket is targets: Array();
		lock:lock();
		if { rooms:has(key: room) } then {
			local Map of Boolean is members: rooms:get(key: room, default: Map());
			local Array of String is ids: members:keys();
			local Int is i: 0;
			while { i < ids:length() } {
				local String is id: ids:get(index: i, default: '');
				if { id != excludeId && clients:has(key: id) } then {
					targets:add(item: clients:get(key: id, default: WebSocket()));
				}
				i: i + 1;
			}
		}
		lock:unlock();
		return targets;
	}

	## Broadcasts UTF-8 [text] to all registered clients (optionally skipping [excludeId]),
	## returning the number of clients delivered to.
	Function of Int is broadcast(String is text, String is excludeId: ''){
		local Array of WebSocket is targets: snapshotAll(excludeId: excludeId);
		local Int is sent: 0;
		local Int is i: 0;
		while { i < targets:length() } {
			if { targets:get(index: i, default: WebSocket()):sendText(text: text) } then {
				sent: sent + 1;
			}
			i: i + 1;
		}
		return sent;
	}

	## Broadcasts UTF-8 [text] to all clients in [room] (optionally skipping [excludeId]),
	## returning the number of clients delivered to.
	Function of Int is broadcastRoom(String is room, String is text, String is excludeId: ''){
		local Array of WebSocket is targets: snapshotRoom(room: room, excludeId: excludeId);
		local Int is sent: 0;
		local Int is i: 0;
		while { i < targets:length() } {
			if { targets:get(index: i, default: WebSocket()):sendText(text: text) } then {
				sent: sent + 1;
			}
			i: i + 1;
		}
		return sent;
	}

	## Broadcasts binary [data] to all clients in [room] (optionally skipping [excludeId]),
	## returning the number of clients delivered to.
	Function of Int is broadcastRoomBinary(String is room, List of Byte is data, String is excludeId: ''){
		local Array of WebSocket is targets: snapshotRoom(room: room, excludeId: excludeId);
		local Int is sent: 0;
		local Int is i: 0;
		while { i < targets:length() } {
			if { targets:get(index: i, default: WebSocket()):sendBinary(data: data) } then {
				sent: sent + 1;
			}
			i: i + 1;
		}
		return sent;
	}
}
