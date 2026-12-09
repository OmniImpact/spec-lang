# ARCHITECTURE-SPEC.md — The MVIVM Application Architecture Standard

**MVIVM (Model–View–Interface–ViewModel)** is Spec's official standard for building desktop GUI (`base:suit`, `base:scrap`, `base:stitch`, `base:wardrobe`) and terminal UI (`base:theo`, `base:cleo`) applications.

MVIVM extends classic MVVM with two non-negotiable rules tailored to Spec's language model:
1. **Interface hoisting over field hoisting**: Views never depend on concrete ViewModels and never take dozens of loose field/callback parameters. Instead, Views take cohesive **Interfaces** that group related reactive `Emitter`s and user-intent methods.
2. **Strict View purity**: Views are pure declarative composition trees. They **never** contain business logic, state branching, collection transforms, or mutable state.

---

## 1. The Four Layers & Unidirectional Ownership

```mermaid
flowchart LR
    View["View (view/)<br/>Pure declarative tree<br/>Zero logic, zero I/O"]
    Iface["Interface (viewmodel/interfaces/)<br/>Cohesive capability contracts<br/>Emitters + intent methods"]
    VM["ViewModel (viewmodel/)<br/>State, Emitters, coordination<br/>All interaction logic"]
    Model["Model (model/)<br/>Pure domain state & rules<br/>Zero UI, zero I/O"]

    View -->|"binds to"| Iface
    VM -.->|"implements / exposes"| Iface
    VM -->|"mutates & queries"| Model
    Iface -.->|"reactive Emitter updates"| View
```

| Layer | Directory | Owns | Forbidden |
|---|---|---|---|
| **Model** | `model/` | Domain entities, invariants, pure domain operations | UI imports (`suit`/`scrap`/`stitch`/`theo`), filesystem/network I/O |
| **Interface** | `viewmodel/interfaces/` | Cohesive groups of reactive `Emitter`s and action methods (`ITabsViewModel`, `IFindReplaceViewModel`) | Implementation logic, concrete widget types |
| **ViewModel** | `viewmodel/` | Application/feature state, `base:signal` emitters, user-intent handlers, lifecycle coordination, persistence calls | Direct `SuitView` / `Node` / widget references |
| **View** | `view/` | Declarative widget tree composition, theme/layout tokens, binding widgets to Interface emitters & method references | `if`/`match` on app state, loops over domain data, mutable fields, inline logic closures, direct I/O |
| **Utilities** | `util/` | Stateless helpers, `Enum`s, `held` string/numeric constants, persistence/host adapters | Mixing UI layout with domain mutations |

### Unidirectional Ownership (ARC-Safe by Construction)

Spec uses pure-Spec Automatic Reference Counting (`base:sysinternal:Arc`) with no tracing GC. MVIVM's dependency direction guarantees cycle-free ownership:
- **View → Interface (ViewModel) → Model**.
- A **ViewModel or Model never holds a reference to a View**. All ViewModel-to-View updates flow exclusively through reactive `Emitter`s (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `StringListEmitter`, `ListEmitter`, `Emitter of T`).
- When a ViewModel must trigger a platform/window action (such as setting window title, opening a clipboard, or triggering host focus), it depends on a narrow **host interface** (e.g., `IEditorHost`) implemented by a thin adapter — never on a concrete `SuitView`.

---

## 2. Interface Hoisting vs. Field Hoisting

In traditional MVVM or state-hoisting frameworks, Views either:
- accept the entire concrete `ViewModel` (breaking reuse, previewing, and isolation), or
- hoist 10–25 individual state values and callbacks (parameter explosion / prop-drilling).

In **MVIVM**, you **hoist Interfaces**, not individual fields. Each Interface represents one cohesive capability group — the emitters a View observes and the intent methods it invokes.

### Example: Interface, ViewModel, and Pure View

```spec
#! Interface: cohesive capability group for a Find & Replace bar
Interface is IFindReplaceViewModel{
	Function of BoolEmitter is isOpen();
	Function of TextEmitter is query();
	Function of TextEmitter is matchSummary();

	Function is onQueryChanged(String is text);
	Function is findNext();
	Function is findPrev();
	Function is close();
}
```

With Spec's **typed `Function(...)` signatures** and **first-class method references**, the View wires widgets directly to the Interface with zero wrapper closures and zero logic:

```spec
Class of SuitView is FindReplaceBarView{
	merge [[String]] is using: [
		['base', 'suit', [SuitView, Node]],
		['base', 'suit', 'layout', [Row, Padding]],
		['base', 'stitch', [TextInput, Label, Button]],
		['app', 'viewmodel', 'interfaces', IFindReplaceViewModel]
	];

	IFindReplaceViewModel is vm;

	replace Function is init(IFindReplaceViewModel is vm){
		:vm: vm;
	}

	replace Function of Node is onCreate(){
		Padding(padPt: 6, visible: vm:isOpen(), child:
			Row(gapPt: 6, children: [
				TextInput(text: vm:query(), onChange: vm:onQueryChanged),
				Label(text: vm:matchSummary()),
				Button(label: 'Prev', onClick: vm:findPrev),
				Button(label: 'Next', onClick: vm:findNext),
				Button(label: 'Close', onClick: vm:close)
			])
		)
	}
}
```

Notice what is *absent* from `FindReplaceBarView`:
- No `if` statements, no `while`/`each` loops, no mutable fields.
- No `local Function(String is t){ vm:onQueryChanged(text: t); }` wrapper boilerplate — `vm:onQueryChanged`, `vm:findNext`, and `vm:close` are first-class bound method references resolved at bind time.
- The View does not know or care which concrete ViewModel implements `IFindReplaceViewModel`.

---

## 3. Two ViewModel Patterns for Exposing Interfaces

ViewModels may expose their interfaces in two ways depending on feature complexity:

### Pattern A: Direct Multiple-Inheritance Implementation
When several capability groups share tightly coupled state, a ViewModel implements the interfaces directly via Spec's multiple inheritance:

```spec
Class of IEditorViewModel, ISyntaxViewModel is EditorViewModel{
	...
}
```

A parent View passes the same instance to child Views typed to their narrower interfaces (`SyntaxPickerView(vm: vm)` where `SyntaxPickerView` only accepts `ISyntaxViewModel`).

### Pattern B: Managed Sub-Objects / Sub-ViewModels
When a feature is self-contained (e.g., tabs, find/replace, file search, undo history, dialogs), the root ViewModel either:
- **delegates to a dedicated sub-ViewModel** (`TabsViewModel`, `FindReplaceViewModel`) that implements its own interface (`ITabsViewModel`, `IFindReplaceViewModel`), or
- **owns and exposes a simple emitter-collection class** implementing the interface — by convention, emitter-collection sub-classes hold **emitters only**; all mutation, validation, and coordination logic lives in the managing ViewModel.

In both patterns, **Views only ever import the Interface**, never the concrete ViewModel or emitter-collection class.

---

## 4. The Pure-View Contract

MVIVM enforces a hard boundary between View and ViewModel:

| Allowed in a View (`view/`) | Forbidden in a View (`view/`) |
|---|---|
| Declarative widget tree construction (`Column`, `Row`, `Stack`, `Grid`, `Padding`, `Panel`) | `if` / `unless` / `match` branching on application state |
| Binding widget properties to Interface `Emitter`s (`text: vm:title()`, `visible: vm:isOpen()`) | `while` / `times` / `each` loops over domain collections |
| Wiring events directly via first-class method references (`onClick: vm:save`, `onInput: vm:onAppInput`) | Inline `local Function(...)` closures containing logic or state manipulation |
| Composing child Views and passing hoisted Interfaces | Mutable state fields or cached domain copies |
| Static layout constants, theme tokens, and icon asset references | Direct file/network/process I/O or Model imports |

If a View appears to need an `if` (e.g., "close whichever overlay is currently open" or "show empty state vs. content"), that decision belongs in the ViewModel and is exposed to the View as a `BoolEmitter` (for visibility) or a single intent method (`vm:closeActiveOverlay`).

---

## 5. Fractal MVIVM Widgets

Complex interactive widgets — such as a virtualized list, tab container, dropdown selector, or code editor — are themselves **self-contained MVIVM units**:

- **External API**: The widget accepts reactive `Emitter`s (for example, a `ListView` receives an `Emitter of Array of T` or `StringListEmitter`, plus an optional selection emitter and `onSelect` callback) — keeping the caller's View 100% pure and loop-free.
- **Internal Structure**: Inside the widget library (`base:scrap`, `base:stitch`, `base:wardrobe`), the widget pairs its own internal ViewModel (managing scroll offset, hover/focus state, virtualization window, keyboard navigation) with its own structural View.

This makes MVIVM **fractal**: an application screen, a dialog panel, and a reusable list widget all follow the exact same separation of concerns at every scale.

---

## 6. Headless Testing Strategy

Because Views contain zero logic, **100% of application behavior is unit-testable without creating a window, GPU context, or terminal**:
- Instantiate the ViewModel (with a mock/fake host interface if needed, e.g., `MockEditorHost` implementing `IEditorHost`).
- Call user-intent methods directly (`vm:openFile(...)`, `findVm:setQuery(...)`, `tabsVm:closeTab(...)`).
- Assert on the resulting `Emitter` values (`Assert:areEqualString(...)`, `Assert:isTrue(findVm:isOpen():current())`).
- Run via `bin/specunit` in milliseconds.

See `examples/specedit/` (`src/viewmodel/interfaces/`, `src/viewmodel/`, `src/view/`, `tests/TestSpecEdit.spec`) for the canonical reference implementation of MVIVM in Spec.

---

## 7. How MVIVM Compares to Other Ecosystems

| Dimension | **Kotlin / Jetpack Compose** | **Rust (Iced / Elm / egui)** | **Spec MVIVM** |
|---|---|---|---|
| **Hoisting Unit** | Individual `state` + `onEvent` parameters (prop drilling at scale) or leaking concrete `ViewModel` | Centralized `Message` enum wrapped/unwrapped at every nesting layer | **Interfaces** grouping related emitters + intent methods |
| **View Purity** | Advisory; `remember`, `LaunchedEffect`, and `if`/`for` routinely mix into `@Composable`s | Mixed in immediate-mode (`egui`); pure in Elm (`Iced`) at the cost of message boilerplate | **Strict**: Views are pure retained trees with zero logic |
| **Rendering Model** | Recomposition (re-runs functions on state change via compiler plugin) | Immediate-mode redraw or Elm virtual-tree diffing | Retained widget tree wired once to reactive `Emitter`s |
| **Callback Wiring** | Lambdas / method refs, often re-allocated across recompositions | Borrow checker pushes toward `Rc<RefCell<...>>` or `Message` enums | ARC + bind-time first-class method references (`vm:onSave`) |
| **Headless Testing** | Often requires Compose UI test runtime when state lives in composables | Good in Elm `update()` tests; harder in immediate-mode | 100% headless in `SpecUnit` against ViewModels & Interfaces |
