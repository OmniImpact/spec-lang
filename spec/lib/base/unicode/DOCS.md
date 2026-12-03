# `base:unicode` Symbol Guides

<!-- @before base:unicode:Unicode -->
Provides Unicode codepoint classification, case mapping, and UTF-8 helpers for text processing and lexers.
<!-- @after base:unicode:Unicode -->
```spec
merge [[String]] is using: [
	['base', 'unicode', as Unicode()]
];

local Int is runes: 'Spec 🚀':runeCount();
```
<!-- @end -->

<!-- @before base:unicode:Unicode:isLetter -->
Classifies Unicode code points by General Category (`isLetter`, `isDigit`, `isWhitespace`, `isUpper`, `isLower`, `category`) and converts case (`toLowerCodePoint`, `toUpperCodePoint`).
<!-- @after base:unicode:Unicode:isLetter -->
```spec
local Unicode is u: Unicode();
local Int is cp: 223; # 'ß'
local Boolean is letter: u:isLetter(cp: cp);
local String is cat: u:category(cp: cp); # 'Ll'
local Int is upper: u:toUpperCodePoint(cp: 97); # 65 ('A')
```
<!-- @end -->

<!-- @before base:unicode:Unicode -->
`Unicode` provides Unicode Character Database classification (`isLetter`, `isDigit`, `isWhitespace`, `isUpper`, `isLower`, `isControl`, `isCombiningMark`, `category`) and case conversion (`toLowerCodePoint`, `toUpperCodePoint`, `foldCodePoint`) over 21-bit code points.
<!-- @after base:unicode:Unicode -->
```spec
local Unicode is uni: Unicode();
local Boolean is ws: uni:isWhitespace(cp: 32);
```
<!-- @end -->
