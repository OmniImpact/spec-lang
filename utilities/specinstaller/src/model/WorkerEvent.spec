#! Package specinstaller:model
#! JSON-serialized worker-to-UI event queued over [SyncQueue] (avoids delimiter collisions).

## Thread-safe progress/completion message sent from local or IPC workers to the UI thread.
Class of JsonModel is WorkerEvent{
	replace [String] is namespace: ['specinstaller', 'model'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is kind: '';
	String is id: '';
	String is status: '';
	String is label: '';
	String is detail: '';
	String is action: '';
	String is installPath: '';
	String is error: '';
	Boolean is ok: false;
}
