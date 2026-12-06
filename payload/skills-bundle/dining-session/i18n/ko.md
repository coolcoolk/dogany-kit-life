# dining-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

     - "오늘 식당" with no names -> pass today's event words too (모임, 약속, the titles you see).
     shape: "<요일> <모임명> 얘기죠? <장소> 근처로 찾을게요"
   - "<X> 안 먹는데 <Y>는 또 먹어" = Y tolerated, NOT a favourite: never rank Y first,
     never build the list around Y ("마라는 또 먹어" does not make mala the pick).
   - "너무 <X>한 거 빼면" / "너무 매운 거 빼고" = drop only the strong end (a venue whose
   - "<X> 잘 안 먹음" = not the main of the pick; a venue may still list one such dish.
   - "<cuisine> 밴" = no venue of that kind (재석 "양식 밴" -> no pasta / steak / hamburg place).
     ("<dish>만 뺐어요"). "국물 빼줘, 나 쌀국수 먹었어" = drop that dish kind only.
   - TPO words for the query: 데이트/분위기, 가족, 모임, 혼밥, 조용한/룸.
   ("별가람역 샤브샤브 모임", then "별가람역 한식 모임", ...). `place_id` null = not verified:
     a flag on one side dish goes into the fit line ("닭 메뉴는 닭볶음탕 하나").
     ("맑은 육수 고를 수 있음 · 치킨·양식 아님"). never a vague line ("무난해요").
     (put the pick into the event / see others). never end on "원하시면 말씀해 주세요".
   - "별로야" / "다른 데" -> new round of other kinds; never re-send a dropped venue.
   - "2번" / "여기로 할게" -> `$LKIT dine-choose <event id> --facts "$TMPDIR/venue_<place_id>.json"`:
  dropped (hours: "영업 확인 안 됨", never the first card). never guess a cuisine or a price.
