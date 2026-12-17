#! Package theojack:coordinator:interfaces
#! Pure display DTO for rendering a playing card without model dependencies.

## Immutable display representation of a single playing card for [CardView] and [HandView].
Class is CardDisplay{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	String is rankText: '';
	String is suitText: '';
	Boolean is faceDown: false;
	Int is fgCode: 255;
	Int is bgCode: -1;
}
