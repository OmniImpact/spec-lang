#! Package base:compiler:ast
#! One class definition: identity, inheritance, and members.

Class is ClassInfo{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ast', [Member, MemberKind, Expression, Type]]
	];

	## Shared empty sentinel for read-only default/fallback returns.
	held ClassInfo is EMPTY: (name: '', baseClass: '', members: []);

	## Class identifier.
	String is name: '';

	## Declaration header token that introduced this type ('Class', 'Partial', 'Interface', 'Enum', etc.).
	String is declKind: 'Class';

	## True when the plugin that registered [declKind] marks it as a value type
	## (copy-by-value, read-only methods, structural equality).
	Boolean is isValueType: false;

	## the qualified enclosing-class chain for a
	## nested (inner) class — 'Outer' or 'Outer:Mid'; '' for top-level
	## classes. The parent link rides baseClasses (the outer's bare name is
	## appended at parse time), so the standard lattice walks — the bare
	## scope, the §I.6 gating, the member lookup — serve inner classes
	## without special cases.
	String is outerName: '';

	## Package namespace inherited from the enclosing class for nested classes
	## and desugared enum variants (e.g. 'base:error'); '' for top-level classes
	## or classes in the default namespace.
	String is outerNamespace: '';

	## One-based source line where the class was declared.
	Int is line: 0;

	## Source file where the class was declared.
	String is sourceFile: '';
	local String is cachedNsJoined: '';
	local Boolean is hasCachedNs: false;

	## Primary parent class name (empty when none).
	String is baseClass: '';

	## All parent class names (multiple inheritance).
	[String] is baseClasses: [];

	## Structured parent [Type] nodes parallel to [baseClasses] (carries generic arguments such as `TaskWorker of Int`).
	[Type] is baseTypeNodes: [];

	## True when this class was synthesized from an anonymous `Class of ... { (...) ... }` expression.
	Boolean is isAnonymous: false;

	## True when this type declaration is `contained` (package-private to its exact declaring namespace).
	Boolean is isContained: false;

	## True when this class was monomorphized from a generic class template by `GenericSpecializer`.
	Boolean is isSpecializedGeneric: false;

	## In-memory flag: true when this class belongs to a cached library tier whose
	## typecheck and object cache are already valid (not serialized).
	Boolean is skipBodyCheck: false;

	## True when this class was decoded from an interface-only `.speci` blob with
	## concrete method bodies omitted.
	Boolean is bodiesOmitted: false;

	## True when [surfaceDeps] was recorded in `.speci` for demand-driven lazy loading.
	Boolean is hasSurfaceDeps: false;

	## Bare class names referenced by this class's public surface (base classes,
	## field/method signatures, defaults, `as` providers, nested surfaces).
	[String] is surfaceDeps: [];

	## True when this class declared method-level generic templates (preserved
	## after `GenericSpecializer` strips generic method templates from `members`).
	Boolean is hasGenericMethods: false;

	## True when this class declares scope-specialized template methods (`:`, `:variants()`, `:fields()`).
	Boolean is hasScopeTemplate: false;

	## In-memory preserved template methods so repeated `--compile-batch` runs
	## reusing cached stdlib [ClassInfo] instances can still specialize subclasses
	## after [ScopeSpecializer] finalizes [members].
	[Member] is scopeTemplates: [];

	## Backing type name for value enums (e.g. `'Int'`, `'String'`), or `''` for non-value enums/classes.
	String is enumBackingType: '';

	## Declaration-order variant names for value enums (used by compile-time `:variants()`).
	[String] is enumVariantNames: [];

	## Declaration-order variant tag expressions parallel to [enumVariantNames].
	[Expression] is enumVariantTags: [];

	## Generic type parameter names declared on the class (e.g. T).
	[String] is typeParams: [];

	## Optional default type bindings parallel to [typeParams] (`Type:EMPTY` when required;
	## empty list when no type parameter declares a default).
	[Type] is typeParamDefaults: [];

	## Class members (methods, fields, nested classes).
	[Member] is members: [];

	## Initializes a class definition with single inheritance.
	##
	## @param name: Class identifier.
	## @param baseClass: Parent class name (empty when none).
	## @param members: The class members.
	replace Function is init(String is name, String is baseClass, [Member] is members){
		:name: name;
		:baseClass: baseClass;
		baseClasses: if({ baseClass != '' }, { [baseClass] }, { [] });
		:members: members;
	}

	## Initializes a class definition with multiple inheritance.
	##
	## @param name: Class identifier.
	## @param baseClasses: Parent class names.
	## @param members: The class members.
	## True when this class's using declaration instance-imports [name]
	## via the as-form (§2.1): a using entry terminating in
	## `as Name()` materializes an owned instance whose members answer to
	## the class-name prefix.
	##
	## @param name: Class name to test.
	## @return: true when an as-form entry names [name].
	Function of Boolean is instanceImportsAs(String is name){
		local Boolean is found: false;
		local Int is mi: 0;
		while { !found && mi < members:length() } {
			local Member is m: members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { !found && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is subItems){
									local Int is si: 0;
									while { !found && si < subItems:length() } {
										local Expression is seg: subItems:get(index: si);
										match seg when [
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												if { className == name && seg:usingAsAlias == '' } then {
													found: true;
												}
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												local Int is gi: 0;
												while { !found && gi < grpItems:length() } {
													local Expression is g: grpItems:get(index: gi);
													match g when [
														Expression:UsingAs: local Function(String is gClassName, [NamedArg] is _gargs){
															if { gClassName == name && g:usingAsAlias == '' } then {
																found: true;
															}
														},
														else: {}
													]
													gi++;
												}
											},
											else: {}
										]
										si++;
									}
								},
								else: {}
							]
							ii++;
						}
					},
					else: {}
				]
			}
			mi++;
		}
		return found;
	}

	## The class's declared namespace, joined with ':' ('' when undeclared).
	##
	## @return: The namespace path, e.g. 'base:sysinternal'.
	## Precomputes read-only namespace metadata before parallel checker/IR passes.
	Function is precomputeCaches(){
		hasCachedNs: false;
		cachedNsJoined: namespaceJoined();
		hasCachedNs: true;
	}

	## The class's declared namespace joined with `:` (empty when undeclared).
	Function of String is namespaceJoined(){
		if { hasCachedNs } then { return cachedNsJoined; }
		local String is joined: '';
		local Int is count: members:length();
		local Int is idx: 0;
		while { joined == '' && idx < count } {
			local Member is m: members:get(index: idx);
			idx++;
			if { m:name == 'namespace' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							local Expression is seg: items:get(index: ii);
							local String is segText: match(on: seg, when: [
								Expression:StringLit: local Function of String(String is value){ return value; },
								Expression:Ident: local Function of String(String is name){ return name; },
								else: { '' }
							]);
							if { joined == '' } then {
								joined: segText;
							} else {
								joined: joined . ':' . segText;
							}
							ii++;
						}
					},
					else: {}
				]
			}
		}
		if { joined == '' && outerNamespace != '' } then {
			return outerNamespace:copy();
		}
		return joined:copy();
	}

	## The class's declared namespace as its segment array (empty when
	## undeclared) — the structural form the discipline checks compare.
	## Segment comparison separates `base:sys` (and its sub-packages)
	## from `base:sysinternal` exactly; a prefix test on the joined
	## string conflates them.
	##
	## @return: The namespace segments, e.g. ['base', 'sysinternal'].
	Function of Array of String is namespaceSegments(){
		local Array of String is segs: Array();
		local Int is count: members:length();
		local Int is idx: 0;
		while { segs:length() == 0 && idx < count } {
			local Member is m: members:get(index: idx);
			idx++;
			if { m:name == 'namespace' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							local Expression is seg: items:get(index: ii);
							local String is segText: match(on: seg, when: [
								Expression:StringLit: local Function of String(String is value){ return value; },
								Expression:Ident: local Function of String(String is name){ return name; },
								else: { '' }
							]);
							segs:add(item: segText);
							ii++;
						}
					},
					else: {}
				]
			}
		}
		if { segs:length() == 0 && outerNamespace != '' } then {
			local Array of String is parts: outerNamespace:split(delimiter: ':');
			times parts:length() { (Int is pi)
				segs:add(item: parts:get(index: pi, default: ''));
			}
		}
		return segs;
	}

	## records the qualified enclosing chain.
	##
	## @param name: 'Outer' or 'Outer:Mid'.
	## true when [member] is declared directly
	## by THIS class (identity compare) — as opposed to inherited through
	## the base lattice. The constructor emission uses it to run the
	## construction expressions for own fields only; inherited fields
	## start empty on inner instances.
	##
	## @param member: The flattened-field member.
	## @return: true when declared by this class.
	Function of Boolean is declaresMember(Member is member){
		local Boolean is found: false;
		local Int is mi: 0;
		while { !found && mi < members:length() } {
			if { members:get(index: mi) == member } then {
				found: true;
			}
			mi++;
		}
		return found;
	}

	## the qualified identity — the outer chain
	## + the bare name ('Outer:Helper'); the bare name for top-level
	## classes. The C symbol base and the registry key derive from this.
	##
	## @return: The qualified class name.
	Function of String is qualifiedName(){
		if { outerName != '' } then {
			return outerName . ':' . name;
		}
		return name;
	}

	## True when this class lives in a `sysinternal` namespace (e.g. `base:sysinternal`).
	Function of Boolean is isSysinternal(){
		local Array of String is segs: namespaceSegments();
		return segs:length() > 0 && segs:get(index: segs:length() - 1) == 'sysinternal';
	}

	## Full package-qualified identity (`pkg:Outer:Inner` when namespaced,
	## `Outer:Inner` or `Name` when in the default namespace).
	Function of String is fullQualifiedName(){
		local String is ns: namespaceJoined();
		local String is q: qualifiedName();
		if { ns != '' } then {
			return "{{ns}}:{{q}}";
		}
		return q;
	}

	Function is setOuter(String is name){
		outerName: name;
	}

	Function is setOuterNamespace(String is ns){
		outerNamespace: ns;
		hasCachedNs: false;
	}

	Function is withBaseClasses(String is name, [String] is baseClasses, [Member] is members){
		:name: name;
		:baseClasses: baseClasses;
		baseClass: if({ baseClasses:length() > 0 }, { baseClasses:get(index: 0) }, { '' });
		:members: members;
		hasCachedNs: false;
	}

	## Sets the generic type parameter names.
	##
	## @param params: Generic parameter identifiers.
	Function is setTypeParams([String] is params){
		typeParams: params;
	}

	## Sets the parallel default type bindings for generic type parameters.
	Function is setTypeParamDefaults([Type] is defaults){
		typeParamDefaults: defaults;
	}

	## Expands [supplied] type arguments to full [typeParams] length by filling
	## omitted defaulted slots (supports both leading defaults like `Map[K: String, V]`
	## and trailing defaults like `Result[T, E: Any]`).
	Function of [Type] is expandTypeArgs([Type] is supplied){
		local Int is total: typeParams:length();
		local Int is supLen: supplied:length();
		if { supLen == total || supLen == 0 || supLen > total || typeParamDefaults:length() != total } then {
			return supplied;
		}
		local Int is reqCount: 0;
		times total { (Int is i)
			if { typeParamDefaults:get(index: i):isEmpty() } then {
				reqCount: reqCount + 1;
			}
		}
		if { supLen < reqCount } then {
			return supplied;
		}
		local Int is extra: supLen - reqCount;
		local [Type] is out: [];
		local Int is si: 0;
		times total { (Int is i)
			local Type is defT: typeParamDefaults:get(index: i);
			if { !defT:isEmpty() } then {
				if { extra > 0 } then {
					out:push(item: supplied:get(index: si));
					si: si + 1;
					extra: extra - 1;
				} else {
					out:push(item: defT:clone());
				}
			} else {
				out:push(item: supplied:get(index: si));
				si: si + 1;
			}
		}
		return out;
	}

	## Sets the one-based source line.
	##
	## @param line: Source line number.
	Function is setLine(Int is line){
		:line: line;
	}

	## Sets the declaring source file.
	##
	## @param file: Source file path.
	Function is setSourceFile(String is file){
		sourceFile: file;
	}

	local Function of String is matchUsingTarget(Expression is expr, String is bareName){
		local String is hit: '';
		match expr when [
			Expression:Ident: local Function(String is s){
				if { s == bareName } then { hit: s; }
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is _args){
				if { target == bareName } then {
					match inner when [
						Expression:Ident: local Function(String is orig){ hit: orig; }
					] default {}
				}
			}
		] default {}
		return hit;
	}

	local Function of String is matchUsingSegs([Expression] is segs, String is bareName){
		local String is nsJoined: '';
		local String is targetOrig: '';
		times segs:length() { (Int is si)
			local Expression is seg: segs:get(index: si);
			match seg when [
				Expression:StringLit: local Function(String is s){
					if { s != '*' } then {
						nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
					}
				},
				Expression:ArrayLit: local Function([Expression] is grpItems){
					times grpItems:length() { (Int is gi)
						local String is m: matchUsingTarget(expr: grpItems:get(index: gi), bareName: bareName);
						if { m != '' } then { targetOrig: m; }
					}
				}
			] default {
				local String is m: matchUsingTarget(expr: seg, bareName: bareName);
				if { m != '' } then { targetOrig: m; }
			}
		}
		if { targetOrig != '' && nsJoined != '' } then { return "{{nsJoined}}:{{targetOrig}}"; }
		return '';
	}

	## Scans this class's own `using` declaration for [bareName] without recursing into bases.
	Function of String is directImportQualifiedFor(String is bareName){
		local String is found: '';
		local Int is mi: 0;
		while { found == '' && mi < members:length() } {
			local Member is m: members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { found == '' && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									found: matchUsingSegs(segs: segs, bareName: bareName);
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			mi++;
		}
		return found;
	}

	## True when this class belongs to a `*:sysabi*` C-ABI interop package.
	Function of Boolean is isSysAbi(){
		local String is ns: namespaceJoined();
		return ns == 'sysabi' || ns:endsWith(suffix: ':sysabi') || ns:contains(needle: ':sysabi:');
	}

	## True when this `sysabi` class opts into managed-entry C callbacks
	## (`held Boolean is managedCallbacks: true;`) with automatic error containment.
	Function of Boolean is hasManagedCallbacks(){
		if { !isSysAbi() } then { return false; }
		local Boolean is enabled: false;
		times members:length() { (Int is mi)
			local Member is m: members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:name == 'managedCallbacks' && m:hasModifier(kw: Keyword:HELD) && m:hasInit } then {
				match m:initExpr when [
					Expression:BoolLit: local Function(Boolean is v){ enabled: v; }
				] default {}
			}
		}
		return enabled;
	}

	## Returns `'linux'`, `'windows'`, or `'macos'` if this class lives in an OS-scoped
	## `base:sysabi:<os>` sub-package, or `''` when cross-platform.
	Function of String is osScopedNamespaceTarget(){
		local Array of String is segs: namespaceSegments();
		local Int is i: 0;
		while { i + 1 < segs:length() } {
			if { segs:get(index: i) == 'sysabi' } then {
				local String is nextSeg: segs:get(index: i + 1);
				if { nextSeg == 'linux' || nextSeg == 'windows' || nextSeg == 'macos' } then {
					return nextSeg;
				}
				return '';
			}
			i++;
		}
		return '';
	}

	## Returns `'linux'`, `'windows'`, or `'macos'` if this `sysabi` class is scoped to an OS sub-package,
	## or `''` when cross-platform (e.g. `base:sysabi`, `base:sysabi:c`, `base:sysabi:interfaces`).
	Function of String is sysAbiTargetOs(){
		if { !isSysAbi() } then { return ''; }
		return osScopedNamespaceTarget();
	}

	## Extracts string literal entries from a class metadata field named [fieldName] (e.g. `linkLibs`, `linkFrameworks`).
	Function of [String] is metadataStringList(String is fieldName){
		local [String] is out: [];
		times members:length() { (Int is mi)
			local Member is m: members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:name == fieldName && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						times items:length() { (Int is ii)
							match items:get(index: ii) when [
								Expression:StringLit: local Function(String is s){
									if { s != '' } then { out:push(item: s); }
								},
								else: {}
							]
						}
					},
					else: {}
				]
			}
		}
		return out;
	}
}
