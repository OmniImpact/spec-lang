# `base:theo` Symbol Guides

<!-- @before base:theo:Frame -->
`Frame` represents a screen/route in a `Theo` terminal UI application, hosting a `Widget` tree, key handlers, and modal overlays.
<!-- @after base:theo:Frame -->
```spec
merge [[String]] is using: [
	['base', 'theo', [Frame, Label, Col, Widget]]
];

Class of Frame is HomeFrame{
	replace Function of Widget is ui(){
		return Col(children: Array([Label(text: 'Hello Theo') as Widget])) as Widget;
	}
}
```
<!-- @end -->

<!-- @before base:theo:TheoApp -->
`TheoApp` is the top-level event loop and screen runner for Spec's legacy terminal UI toolkit (`base:theo`); for new desktop GUI applications, prefer `base:suit:SuitApp`.
<!-- @after base:theo:TheoApp -->
```spec
# Prefer base:suit:SuitApp for desktop GUI apps or base:cleo:Cleo for modern CLI tools.
```

<!-- @before base:theo:TheoScreen -->
`TheoScreen` manages the root terminal viewport dimensions, alternate-screen switching, and double-buffered [TheoBuffer] flushes.
<!-- @after base:theo:TheoScreen -->
```spec
local TheoScreen is scr: TheoScreen();
```

<!-- @before base:theo:TheoBuffer -->
`TheoBuffer` is a 2D grid of [TheoCell]s supporting clipped text, box borders, and half-block [Color32] pixel blitting.
<!-- @after base:theo:TheoBuffer -->
```spec
local TheoBuffer is buf: TheoBuffer();
```

<!-- @before base:theo:TheoCell -->
`TheoCell` stores one terminal character cell (glyph, foreground [TheoColor], background [TheoColor], style attributes).
<!-- @after base:theo:TheoCell -->
```spec
local TheoCell is cell: TheoCell();
```

<!-- @before base:theo:TheoColor -->
`TheoColor` represents a terminal 24-bit RGB or indexed color in `base:theo`.
<!-- @after base:theo:TheoColor -->
```spec
local TheoColor is col: TheoColor();
```

<!-- @before base:theo:Color32 -->
`Color32` packs/unpacks 32-bit `0xAARRGGBB` pixel values for [PixelCanvas] and [TheoBuffer] half-block blits.
<!-- @after base:theo:Color32 -->
```spec
local Color32 is c: Color32();
```

<!-- @before base:theo:TheoTheme -->
`TheoTheme` defines foreground, background, accent, and border colors for `base:theo` widgets.
<!-- @after base:theo:TheoTheme -->
```spec
local TheoTheme is th: TheoTheme();
```

<!-- @before base:theo:TheoRenderer -->
`TheoRenderer` diffs consecutive [TheoBuffer] frames and emits minimal ANSI escape sequences to stdout.
<!-- @after base:theo:TheoRenderer -->
```spec
local TheoRenderer is r: TheoRenderer();
```

<!-- @before base:theo:Widget -->
`Widget` is the base layout/rendering/event node for all `base:theo` terminal UI components.
<!-- @after base:theo:Widget -->
```spec
# Subclass Widget in base:theo; use Node in base:suit:layout.
```

<!-- @before base:theo:FocusTarget -->
`FocusTarget` tracks keyboard focus state and tab-order focusability for `base:theo` [Widget]s.
<!-- @after base:theo:FocusTarget -->
```spec
local FocusTarget is ft: FocusTarget();
```

<!-- @before base:theo:Frame -->
`Frame` renders a bordered rectangular container around a child [Widget] with optional title text.
<!-- @after base:theo:Frame -->
```spec
local Frame is f: Frame();
```

<!-- @before base:theo:Panel -->
`Panel` renders a padded background container in `base:theo`.
<!-- @after base:theo:Panel -->
```spec
local Panel is p: Panel();
```

<!-- @before base:theo:Surface -->
`Surface` provides a scrollable/clippable drawing region for `base:theo` widgets.
<!-- @after base:theo:Surface -->
```spec
local Surface is s: Surface();
```

<!-- @before base:theo:Overlay -->
`Overlay` floats popups, menus, and [Tooltip]s above the main `base:theo` layout tree.
<!-- @after base:theo:Overlay -->
```spec
local Overlay is ov: Overlay();
```

<!-- @before base:theo:Center -->
`Center` centers a child [Widget] inside its allocated `base:theo` bounds.
<!-- @after base:theo:Center -->
```spec
local Center is c: Center();
```

<!-- @before base:theo:Col -->
`Col` arranges child `base:theo` [Widget]s vertically.
<!-- @after base:theo:Col -->
```spec
local Col is col: Col();
```

<!-- @before base:theo:Row -->
`Row` arranges child `base:theo` [Widget]s horizontally.
<!-- @after base:theo:Row -->
```spec
local Row is row: Row();
```

<!-- @before base:theo:Grid -->
`Grid` lays out `base:theo` [Widget]s in a 2D grid of [GridPane] cells.
<!-- @after base:theo:Grid -->
```spec
local Grid is g: Grid();
```

<!-- @before base:theo:GridPane -->
`GridPane` defines one cell's span and alignment inside a `base:theo` [Grid].
<!-- @after base:theo:GridPane -->
```spec
local GridPane is gp: GridPane();
```

<!-- @before base:theo:Spacer -->
`Spacer` inserts flexible or fixed empty space inside `base:theo` [Row] and [Col] layouts.
<!-- @after base:theo:Spacer -->
```spec
local Spacer is sp: Spacer();
```

<!-- @before base:theo:Button -->
`Button` renders a clickable/keyboard-activatable terminal button in `base:theo`.
<!-- @after base:theo:Button -->
```spec
local Button is btn: Button();
```

<!-- @before base:theo:Switch -->
`Switch` renders a boolean toggle control in `base:theo`.
<!-- @after base:theo:Switch -->
```spec
local Switch is sw: Switch();
```

<!-- @before base:theo:Dropdown -->
`Dropdown` renders a terminal select menu in `base:theo`.
<!-- @after base:theo:Dropdown -->
```spec
local Dropdown is dd: Dropdown();
```

<!-- @before base:theo:ListView -->
`ListView` renders a scrollable selectable list of rows in `base:theo`.
<!-- @after base:theo:ListView -->
```spec
local ListView is lv: ListView();
```

<!-- @before base:theo:TextInput -->
`TextInput` provides single-line editable text input in `base:theo`.
<!-- @after base:theo:TextInput -->
```spec
local TextInput is ti: TextInput();
```

<!-- @before base:theo:TextArea -->
`TextArea` provides multi-line editable text input in `base:theo`.
<!-- @after base:theo:TextArea -->
```spec
local TextArea is ta: TextArea();
```

<!-- @before base:theo:CodeTextArea -->
`CodeTextArea` extends `base:theo` [TextArea] with [SyntaxHighlighter] and [SyntaxTheme] support.
<!-- @after base:theo:CodeTextArea -->
```spec
local CodeTextArea is cta: CodeTextArea();
```

<!-- @before base:theo:TextLine -->
`TextLine` renders a single styled text line in `base:theo`.
<!-- @after base:theo:TextLine -->
```spec
local TextLine is tl: TextLine();
```

<!-- @before base:theo:TextGraphic -->
`TextGraphic` renders ASCII/Unicode block-art text graphics in `base:theo`.
<!-- @after base:theo:TextGraphic -->
```spec
local TextGraphic is tg: TextGraphic();
```

<!-- @before base:theo:Tooltip -->
`Tooltip` displays floating help text in a `base:theo` [Overlay].
<!-- @after base:theo:Tooltip -->
```spec
local Tooltip is tt: Tooltip();
```

<!-- @before base:theo:PixelCanvas -->
`PixelCanvas` renders packed [Color32] pixel buffers as half-block (`'▀'`) terminal cells in `base:theo`.
<!-- @after base:theo:PixelCanvas -->
```spec
local PixelCanvas is pc: PixelCanvas();
```

<!-- @before base:theo:KeyReader -->
`KeyReader` reads raw terminal keystrokes and escape sequences into [KeyEvent] and [MouseEvent] objects.
<!-- @after base:theo:KeyReader -->
```spec
local KeyReader is kr: KeyReader();
```

<!-- @before base:theo:KeyEvent -->
`KeyEvent` represents a parsed terminal key press (`key`, `mods`, `char`) in `base:theo`.
<!-- @after base:theo:KeyEvent -->
```spec
local KeyEvent is kev: KeyEvent();
```

<!-- @before base:theo:MouseEvent -->
`MouseEvent` represents an SGR/X10 terminal pointer event (`x`, `y`, `button`, `pressed`) in `base:theo`.
<!-- @after base:theo:MouseEvent -->
```spec
local MouseEvent is mev: MouseEvent();
```

<!-- @before base:theo:ShortcutKey -->
`ShortcutKey` matches keyboard shortcuts (e.g., `Ctrl+S`, `Alt+Q`) against [KeyEvent]s in `base:theo`.
<!-- @after base:theo:ShortcutKey -->
```spec
local ShortcutKey is sk: ShortcutKey();
```

<!-- @before base:theo:SyntaxHighlighter -->
`SyntaxHighlighter` tokenizes source lines for `base:theo` [CodeTextArea].
<!-- @after base:theo:SyntaxHighlighter -->
```spec
local SyntaxHighlighter is sh: SyntaxHighlighter();
```

<!-- @before base:theo:SyntaxTheme -->
`SyntaxTheme` maps token kinds to [TheoColor]s in `base:theo` [CodeTextArea].
<!-- @after base:theo:SyntaxTheme -->
```spec
local SyntaxTheme is st: SyntaxTheme();
```
<!-- @end -->
