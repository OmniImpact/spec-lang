#! Package base:scrap
#! Item kind enum for [MenuEntry] (`ACTION`, `TOGGLE`, `RADIO`, `SEPARATOR`).

Enum is MenuEntryKind{
	replace [String] is namespace: ['base', 'scrap'];

	ACTION,
	TOGGLE,
	RADIO,
	SEPARATOR
}
