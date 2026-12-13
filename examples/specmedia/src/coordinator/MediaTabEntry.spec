#! Package specmedia:coordinator
#! Descriptor for an opened decoder tab in [SpecMediaCoordinator].

Class is MediaTabEntry{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'media', MediaImage],
		['specmedia', 'coordinator', MediaPlayerController]
	];

	String is title: '';
	String is kind: '';
	MediaImage is image: ();
	Boolean is hasPlayer: false;
	MediaPlayerController is player: ();
}
