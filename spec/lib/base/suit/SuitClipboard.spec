#! Package base:suit
#! Toolkit-level clipboard bridge automatically wired by [SuitApp] so text widgets
#! across `base:scrap` and `base:wardrobe` share OS clipboard access without app boilerplate.

Class is SuitClipboard{
	replace [String] is namespace: ['base', 'suit'];

	held SuitClipboard is shared: SuitClipboard();

	Function is osWrite: local Function(String is _text){};
	Function of String is osRead: local Function of String(){ return ''; };
}
