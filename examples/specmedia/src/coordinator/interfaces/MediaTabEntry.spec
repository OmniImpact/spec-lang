#! Package specmedia:coordinator:interfaces
#! Descriptor for an opened decoder tab in SpecMedia.

## Descriptor for one opened media decoder tab.
Class is MediaTabEntry{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'media', MediaImage],
		['specmedia', 'model', MediaKind],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, NoOpMediaPlayer]]
	];

	String is title: '';
	MediaKind is kind: MediaKind:IMAGE;
	MediaImage is image: ();
	Boolean is hasPlayer: false;
	IMediaPlayer is player: NoOpMediaPlayer();
}
