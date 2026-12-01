# shopping-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

Product "찾아줘" / "다 찾아줘", gift purchase sources, and packaging searches go straight to shopping-session's search flow and concrete product cards, including follow-ups without a repeated recipient. Never answer those with generic advice or an offer to search later.
   | "2번" | `--pick 2` |
   | "2번 색은 좋은데 핏이 별로" | `--pick 2` (next round keeps colour, varies fit) |
   | "1이랑 3" | `--pick 1,3`; compare the two on the same 1-2 axes |
   | "음 글쎄" / "생각해볼게" | no verdict; next round narrower (3 cards, more alike) |
   | "다 별로" | `--reject-all`; send its ASK once; reply "2번이 그나마" -> `--closest 2` |
   | "이 느낌 아님" | `--reject <slot>` (this hunt only) |
   | "아무거나" / "골라줘" | offer ONE card + one-line reason, rest collapsed; yes -> `--default <slot>` |
- an explicit product search ("찾아줘" / "다 찾아줘") goes directly to this
