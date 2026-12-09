# `theojack:model` Symbol Guides

Pure Blackjack domain models, deck shuffling, hand scoring, and enums.

<!-- @before theojack:model:BlackjackGame -->
`BlackjackGame` implements standard Blackjack rules (betting, deal, natural Blackjack detection, hit/stand, double down, dealer hits soft/hard below 17, and round/match progression).
<!-- @after theojack:model:BlackjackGame -->
```spec
local BlackjackGame is game: (startingAmount: 500, maxRounds: 10);
game:adjustBet(delta: 10);
game:deal();
```
<!-- @end -->

<!-- @before theojack:model:Hand:score -->
Computes the optimal Blackjack hand total, counting Aces (`Rank:ACE`) as 11 unless doing so would bust (`> 21`), in which case Aces count as 1.
<!-- @after theojack:model:Hand:score -->
```spec
local Hand is h: ();
h:add(card: Card(rank: Rank:ACE, suit: Suit:SPADES));
h:add(card: Card(rank: Rank:KING, suit: Suit:HEARTS));
local Int is total: h:score(); # 21
```
<!-- @end -->
