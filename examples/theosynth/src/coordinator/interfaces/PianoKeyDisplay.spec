#! Package theosynth:coordinator:interfaces
#! Pure display DTO for rendering a single piano key tile without model dependencies.

## Immutable display representation of a piano key for [PianoBoard].
Class is PianoKeyDisplay{
	replace [String] is namespace: ['theosynth', 'coordinator', 'interfaces'];

	Int is row: 0;
	Int is col: 0;
	String is noteName: '';
	String is keyChar: '';
	Boolean is active: false;
}
