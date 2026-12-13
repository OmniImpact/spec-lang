#! Package base:scrap
#! Dockable toolbar/panel descriptor held inside a [TabToolbarContainer] and coordinated by [TabToolbarGroup].

Class is TabToolbar{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node]
	];

	String is id: '';
	String is title: '';
	Node is content: ();
	String is defaultContainerId: '';

	## Initializes a new [TabToolbar] with stable [id], tab [title], [content] node, and [defaultContainerId].
	replace Function is init(
		String is id: '',
		String is title: '',
		Node is content: (),
		String is defaultContainerId: ''
	){
		:id: id;
		:title: title;
		:content: content;
		:defaultContainerId: defaultContainerId;
	}
}
