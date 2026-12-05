#! Package suitshowcase:view
#! Overlays & Feedback showcase view: Wardrobe Toast banners and Popover overlays.

Class of SuitView is OverlaysView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [Toast, ToastKind, Popover]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is _vm){
		local TextEmitter is toastStatusEm: TextEmitter(initial: 'Click a button to trigger a live Toast banner.');
		local Toast is liveToast: Toast(
			title: 'Ready',
			message: 'This toast auto-hides after 4 seconds or when dismissed.',
			kind: ToastKind:INFO,
			autoHideMs: 4000,
			onDismiss: { toastStatusEm:emit(value: 'Toast dismissed.'); }
		);
		local TextEmitter is popStatusEm: TextEmitter(initial: 'Popover state: closed');

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Toasts & Popovers', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Wardrobe Toast notification banners (severity stripes, dismiss, auto-hide) and floating Popover overlays.', muted: true),
						Label(text: 'Toast Notifications', bold: true),
						FlowH(
							mainGapPt: 8.0,
							crossGapPt: 6.0,
							children: Array([
								Button(label: 'Show Info', onClick: {
									liveToast:show(title: 'Information', message: 'Build completed in 1.2s.', kind: ToastKind:INFO);
									toastStatusEm:emit(value: 'Showing INFO toast');
								}),
								Button(label: 'Show Success', onClick: {
									liveToast:show(title: 'Saved', message: 'All 44 unit tests passed.', kind: ToastKind:SUCCESS);
									toastStatusEm:emit(value: 'Showing SUCCESS toast');
								}),
								Button(label: 'Show Warning', onClick: {
									liveToast:show(title: 'Warning', message: 'Disk space is running low.', kind: ToastKind:WARNING);
									toastStatusEm:emit(value: 'Showing WARNING toast');
								}),
								Button(label: 'Show Error', onClick: {
									liveToast:show(title: 'Connection Failed', message: 'Could not reach remote host.', kind: ToastKind:ERROR);
									toastStatusEm:emit(value: 'Showing ERROR toast');
								})
							])
						),
						liveToast,
						Label(text: toastStatusEm, muted: true),
						Label(text: 'Action Toast (No Close X)', bold: true),
						Toast(
							title: 'Unsaved Changes',
							message: 'Save your changes before closing?',
							kind: ToastKind:WARNING,
							showCloseButton: false,
							actions: Array([
								Button(label: 'Save', onClick: { toastStatusEm:emit(value: 'Action Toast: Saved!'); }),
								Button(label: 'Cancel', onClick: { toastStatusEm:emit(value: 'Action Toast: Cancelled'); }),
								Button(label: 'Dismiss', onClick: { toastStatusEm:emit(value: 'Action Toast: Dismissed'); })
							])
						),
						Label(text: 'Severity Variants', bold: true),
						FlowH(
							mainGapPt: 10.0,
							crossGapPt: 8.0,
							children: Array([
								Toast(title: 'Info', message: 'Neutral status update', kind: ToastKind:INFO, minWidthPt: 200.0),
								Toast(title: 'Success', message: 'Operation succeeded', kind: ToastKind:SUCCESS, minWidthPt: 200.0),
								Toast(title: 'Warning', message: 'Check configuration', kind: ToastKind:WARNING, minWidthPt: 200.0),
								Toast(title: 'Error', message: 'Action could not complete', kind: ToastKind:ERROR, minWidthPt: 200.0)
							])
						),
						Label(text: 'Popovers', bold: true),
						Panel(
							paddingPt: 10.0,
							child: FlowH(
								mainGapPt: 12.0,
								crossGapPt: 8.0,
								children: Array([
									Popover(
										anchor: Button(label: 'Info Popover'),
										content: Column(
											gapPt: 6.0,
											children: Array([
												Label(text: 'Quick Summary', bold: true),
												Label(text: 'Popovers render on the overlay pass using theme:layer and close on ESC or outside click.', sizeMultiplier: 0.9, muted: true)
											])
										),
										scrollable: false,
										maxWidthPt: 260.0,
										onOpenChange: local Function(Boolean is open){
											popStatusEm:emit(value: Conditional:if({ open }, { 'Info Popover: open' }, { 'Info Popover: closed' }));
										}
									),
									Popover(
										anchor: Button(label: 'Settings Popover'),
										content: Column(
											gapPt: 8.0,
											children: Array([
												Label(text: 'Scrollable Settings Popover', bold: true),
												Row(children: Array([Label(text: 'Auto-save'), Switch(checked: true)]), gapPt: 8.0, flexFlags: Array([true, false])),
												Row(children: Array([Label(text: 'Show grid'), Switch(checked: false)]), gapPt: 8.0, flexFlags: Array([true, false])),
												Row(children: Array([Label(text: 'Snap to pixels'), Switch(checked: true)]), gapPt: 8.0, flexFlags: Array([true, false])),
												Label(text: 'Extra scrollable content below...', sizeMultiplier: 0.85, muted: true),
												Label(text: 'Item 4: Hardware acceleration', sizeMultiplier: 0.85),
												Label(text: 'Item 5: High-DPI scaling', sizeMultiplier: 0.85)
											])
										),
										scrollable: true,
										maxWidthPt: 240.0,
										maxHeightPt: 140.0,
										onOpenChange: local Function(Boolean is open){
											popStatusEm:emit(value: Conditional:if({ open }, { 'Settings Popover: open' }, { 'Settings Popover: closed' }));
										}
									),
									Popover(
										anchor: Button(label: 'Resizable Popover'),
										content: Column(
											gapPt: 6.0,
											children: Array([
												Label(text: 'Resizable & Draggable Popover', bold: true),
												Label(text: 'Drag the top gripper to move, or drag the right/bottom edges to resize.', sizeMultiplier: 0.9, muted: true),
												Label(text: 'Line 1: Compact scrollbar sits flush at edge', sizeMultiplier: 0.85),
												Label(text: 'Line 2: Content keeps its padding', sizeMultiplier: 0.85),
												Label(text: 'Line 3: Position & size persist on toggle', sizeMultiplier: 0.85),
												Label(text: 'Line 4: Extra scrollable content', sizeMultiplier: 0.85),
												Label(text: 'Line 5: Bottom item', sizeMultiplier: 0.85)
											])
										),
										scrollable: true,
										resizable: true,
										maxWidthPt: 260.0,
										maxHeightPt: 150.0,
										onOpenChange: local Function(Boolean is open){
											popStatusEm:emit(value: Conditional:if({ open }, { 'Resizable Popover: open' }, { 'Resizable Popover: closed' }));
										}
									)
								])
							)
						),
						Label(text: popStatusEm, muted: true)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
