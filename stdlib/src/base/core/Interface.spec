#! Package base:core
#! Root of pure interface declarations.
#! An `Interface` declares bodyless method signatures only (no method bodies,
#! no instance fields) and cannot be instantiated directly.

Object is Interface{
	replace [String] is namespace: ['base', 'core'];
}
