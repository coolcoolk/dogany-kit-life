# place-manage -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read the section for a file before matching or speaking.

## SKILL.md

   place (bare or "<장소> <방>"). refusal = register `sub-place`, point the
   - VIA_ANCHOR -> query is a routine anchor ('헬스'); destination already on
   - NEAR_MATCH -> not on file, but looks like a place that is ("미소강변치과"
     vs "강변미소치과"). ask the ASK line, nothing else. yes ->
1. ask: "집에서 <dest>까지 편도 몇 분?"
  whether to register ("등록해도 될까요?"). a past venue is never asked

## reference/addresses-rooms-links.md

`새봄 문화관 (다온역 쪽)`) is enough to start work. Never ask him to run
Owner supplies an area/address ("다온이야") -> retry the map before asking
bash routines/bundle/travel-resolve.sh --coords-lookup <place_id> --hint "다온"
This saves `다온 <stored name>` as the primary address through
chain; never repeat a supplied address. User VOLUNTEERS another spelling (지번,
  classifies (URL -> map_url, 도로명+건물번호 -> road, else legacy = "not yet
  classified"). never guess (지번 and apartment number share a shape).
a band named 피로물든방 is a group (`appt-group`), never a room. An unknown room
accrues silently only when it has the shape of its siblings (A2룸 beside
A3룸/D룸); otherwise the kit asks TYPE_ASK once.
name, and "<장소> <방>" venue text resolves to the parent.
- existing address is really "건물 + 층" -> declare floor as sub-place,
- never ask "몇 층이에요?" unprompted.
- `python3 .claude/skills/place-manage/map_search.py "<장소명>"` ->

## reference/merge.md

  "<A>랑 <B>를 하나로 합칠까요? 이름은 <A>로 남기고 <B>는 그 안의 방으로
   들어갑니다. 집에서 45분은 <A> 쪽에 그대로 남아요."
his sentence already said which is which ("본점이랑 D룸 같은 건물이야") ->
   python3 database/place_merge.py --plan runtime/place-merge-<날짜>.json \
       --said "<what he actually said>" [--sub-place "<방 이름>"]
   is not in the pair. `--sub-place` = what the folded row WAS ("D룸",
   "12층"); makes it a room of the survivor and blocks the string as a place
Then one line: 합쳐졌고, 이름은 <survivor>, <방>은 그 안의 방으로 들어갔고,
이동시간은 그대로.
  place-dupe	name_contains	19	한빛합주실 본점	21	한빛합주실 본점 D룸	name-contains=한빛합주실 본점
  asks to tidy ("장소 정리 좀 해줘", "중복 있나 봐줘"), and once per place
