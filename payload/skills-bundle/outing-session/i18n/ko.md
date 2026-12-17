# outing-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read the section for a file before matching or speaking.

## SKILL.md

     stops ("<place>에서 점심"), mood (데이트, 가족, 조용한), budget words.
   - date unstated ("주말에") -> next Saturday; also look at Sunday. pick the free one.
     busy, NOT a 일정 and NOT an anchor: never put them in `busy`, never name or plan around
     their time, never say "오늘 일정은 ..." about them. Plan freely; they ride a leg.
   - date outing = the ask says 데이트 (or similar date words) OR the party is the owner's
     not a course. YOU read the area from the owner's words (any place: 해운대, 부산, 제주,
     북한산 ...; ordinary words like 야외활동 are not areas) and state it; pass it as
     An area visited recently with this person keeps its place, tagged " (지난번 감)".
     row set through push.sh --buttons-json (one button per row: 3 areas + [다른 동네]).
     `--known-area <label>`); text "다른 동네" -> the one question "어느 동네가 좋으세요?",
     The owner rejects the shown or picked area ("X말고", "다른 데" after an area) on a date ->
        Never ask the owner the temperature; never write "기온은 확인하지 못했습니다".
        already records with that person (read-only). Pass the name the owner used ("서영"); it is resolved
        tagged " (지난번 감)"; pass the list to `screen --db "$LDB"` and the screen tags it. An owner
        "가봤어" / "다른 곳" about a place -> put it in plan.json `"excluded"`; the screen refuses a plan
        REJECTING A SHOWN LIST: "별로" / "다 별로" / "다른 곳" about a list you showed -> EVERY place in
        FIXED STOP: a stop the owner named ("<place>은 갈거야") -> plan.json `"fixed": ["<place>"]`;
        menu, "더 찾아줘") searches AROUND the fixed stop and never drops it; only the owner dropping it does.
        RECENT VISIT: "최근에 X 갔었잖아" -> X and the same kind of place go to `"excluded"` for this plan
     c. widen, never anchor: "다른 곳 더" / "꽂히지 말고" -> 3 new areas that differ in area AND kind
        Naver page first. A stop whose fact cannot be found is replaced, never shown with "미확인"
        (the screen refuses it). Booking -> give the booking link; never "예약해 보시고".
        vertical buttons + [다른 동네]); a place or activity is written as the stops. No tables beside
     f. a course has no empty slot (no "카페는 아직 확인하지 못했습니다. 정해 주시면"): fill it, or
   - web search the area ("<area> 당일 코스", "<area> 데이트", the activity words); take
     without it is an error). The owner changes means ("차없어") -> re-measure all
   - exit 3 -> retry once with a clearer name (add 동/구, the road address). still failing ->
     open for the date -> swap the stop or the date; never "예약하세요" as the plan.
     ("<place> 휴무일은 공식 페이지에 안 나와 있어요 (안내 페이지 두 곳 확인)").
   - end on a choice the owner can answer in one word: "이 코스로 일정에 넣을까요, 아니면 <!-- estate-scrub:allow(product-authored example choice, not an owner quote) -->
     <stop>만 바꿔 볼까요?" never "확인해 보세요", "알아보세요", "참고하세요".
   - "2번 빼고" / "카페 말고 산책" / "한 시간 늦게" -> change only that, redo steps 1-4 for
   - "이걸로 해줘" -> owner asked to put it in the calendar: `python3 $SK/outing_course.py
     facts. Never hand it back ("방문 전 확인이 필요합니다", "확인하지 못했습니다"); a fact you
     next to its fact ([안내](url)); a Korean reply never ends with a separate English
- no category-only stops ("맛집", "카페 한 곳"). a stop is a named place with an address.

## first_reply.md

   (outing_area.py visited) or the owner called "가봤어" (plan "excluded"); widen in area AND
   kind on "다른 곳"; verify each stop before showing; keep the confirmed screen shape.
