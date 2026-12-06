# meal-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

  never close with "<봇>한테 물어보세요".
What is at home and its 보관기한: read reference/lookup.md "보관기한"; a past-deadline item is never "at home".
   1a, never grams first), slot 아침/점심/저녁/간식/운동
   -> `운동`; food snack -> `간식`.
   includes amount: "백미밥 (210g)"):
   "바닐라라테" vs 바닐라라떼) -> ask the `ask` line first. yes ->
   optional (건너뛰기 ok); estimate = required before write. close with
   - measured: "삼겹살 200g 기록했어요 (단백질 30g)"
   - estimate: "삼겹살 200g 기록했어요 (단백질 30g, 추정값)"
     "흑돼지 200g 기록했어요. '제주 여행'에 넣어뒀어요". never a question.
- auto-link is code's: nothing to run, never ask "묶을까요?".

## reference/brand-image-page.md

text has no 영양/칼로리/단백질 numbers. Korean detail pages bake the
상품정보고시 table into a tall image; WebFetch reads text only.
   (or snapshot). may need to click "상품정보"/"상품정보고시" tab first (lazy load).
5. READ slices, BOTTOM first (영양정보 conventionally near the end).
   "label (brand site 상세이미지, <date>)". placeholder estimate already

## reference/lookup.md

first `experience-capture "<owner words verbatim>" --title "<meal> 식사"
“방금”/“지금” in those owner words supplies the time; never infer a clock from
Unknown time: relay the printed confirmation sentence (“<items>으로 <meal>을/를
기록했어요.”) and `MEAL_TIME_ASK` question in the SAME reply:
“지금 드시나요, 아니면 언제쯤 드셨나요?” with `[[OPTIONS: 지금 | 30분 전 | 1시간 전 | 2시간 전 | 직접 입력]]`.
Run the printed `ASK_OPTIONS` answer command. 지금 maps to `now`; 직접 입력
30분 전/1시간 전/2시간 전 map to `ago30`/`ago60`/`ago120`. A typed answer ("1시간전", "아까"): work out the clock
yourself, `meal-time <id> <HH:MM|now> --said "<message verbatim>"`; never ask to retype. A directly
지금/방금 stores basis=current and immediately asks
“<meal> 다 드시고 포만감은 어땠는지 천천히 알려 주세요”. There is no new 30-minute
“<meal> 다 드셨을 때 포만감은 어땠어요?”. Answer using the printed SATIETY_ASK
`버거` finds the logged burger; `그 햄버거` finds the owner's registered alias.
- `ASK_SOURCE`: ask `question`, buttons [식당/배달] [포장 제품] [집에서 만듦].
- `ASK_PHOTO`: relay `question` EXACTLY, with [사진 없이 기록]. For the owner's
  dinner/noodle example: "저녁 냉면이요. 사진 한 장 보내 주시면 고명까지 보고 더 정확하게 기록할게요."
- no brand (백미밥, 삼겹살, 사과) -> skip web -> LLM estimate; reliable ->
  "key_name": "제품명 (표시옵션)",
  "name": "표시용 원래 이름",
  "source": "출처",
$LOOKUP portion-add "<name>" <grams> [n]      # e.g. 김밥 -> 110g
$LKIT meal-add "<YYYY-MM-DD>" "<아침|점심|저녁|간식|운동>" "<name (Xg)>" \
- owning_agent stamped by facade; area auto-links to "식습관".
lookup.py reads `FOODSAFETY_KEY` (식품안전나라 C005 barcode) and `DATAGOV_KEY`
(공공데이터포털) from `DIET_ENV_FILE` -> `$PROJECT_ROOT/.env` ->
(드립커피, 아메리카노, 에스프레소, 콜드브루, 녹차, 홍차). Drink volume in mL
Explicit `3샷` or `355ml` in the name wins over defaults. An americano's water
in `caffeine_source`, origin `estimated`; the shared card adds `[추정]`.
"뭘 기록했지" = read own rows:
$LKIT meal-day "<YYYY-MM-DD>"   # [id] 끼니 · 음식 (kcal 단 탄 지)
- one short line per item ("점심: 김치찌개 1인분, 공깃밥"); total kcal only when asked.
- past day `closed=0` -> append `(잠정, HH:MM 기준)` (HH:MM = `as_of`).
  compare every stored target and gap. A below-target value is never enough/충분.
## 보관기한
Home food carries a kit-computed 보관기한; `shop-stock-find` omits past-deadline items. Record how the owner
stores an item (냉동했어 / 뜯었어 / 해동했어) with `shop-stock-keep` (see core-log shopping.md "보관기한"); never ask the storage method per item.

## reference/satiety.md

first `experience-capture "<owner words verbatim>" --title "<meal> 식사"
“방금”/“지금” in those owner words supplies the time; never infer a clock from
Unknown time: relay the printed confirmation sentence (“<items>으로 <meal>을/를
기록했어요.”) and `MEAL_TIME_ASK` question in the SAME reply:
“지금 드시나요, 아니면 언제쯤 드셨나요?” with `[[OPTIONS: 지금 | 30분 전 | 1시간 전 | 2시간 전 | 직접 입력]]`.
Run the printed `ASK_OPTIONS` answer command. 지금 maps to `now`; 직접 입력
30분 전/1시간 전/2시간 전 map to `ago30`/`ago60`/`ago120`. A typed answer ("1시간전", "아까"): work out the clock
yourself, `meal-time <id> <HH:MM|now> --said "<message verbatim>"`; never ask to retype. A directly
지금/방금 stores basis=current and immediately asks
“<meal> 다 드시고 포만감은 어땠는지 천천히 알려 주세요”. There is no new 30-minute
“<meal> 다 드셨을 때 포만감은 어땠어요?”. Answer using the printed SATIETY_ASK
| N pieces ("두 개") | `count` | `--count N` |
| half / one third ("반", "1/3") | `part` | `--fraction 0.5` |
shown or mapped ("근데 퍼센트말고 그냥 언어 레이블로하자고"). rank internal,
| `snack` | 안먹은 수준이다(간식) |
| `too_little` | 허기만 달랬다 |
| `slightly_light` | 조금 여유롭게 부족하다 |
| `just_right` | 딱 적당하다 |
| `slightly_heavy` | 조금 부담스럽다 |
| `too_full` | 너무 배부르다 |
| `stuffed` | 터질것같다 |
  no calibration/보정/기준 progress line, no weight fraction, no explanation
포만감 답 기준으로 양을 고쳤어요.
<stated ml>`. Water on the side (`물 500ml`) is a zero-kcal non-meal and adds

## KLF-100 additions (SKILL.md / reference/satiety.md)

- approved lines the kit prints (code i18n holds the live copy): "🥤 뭐에 얼마나 타셨어요?" (mixed drink), "🍜 계란이나 밥 넣으셨어요? 국물은 얼마나 드셨어요?" (noodles with additions), "🥓 몇 분이서 드셨어요?" (shared dish, only when the words carry no headcount: "삼겹살 2인분"; not when stated: "둘이서", "혼자 1인분").
- time-ask answers meaning now: "방금 먹었어요", "지금". Satiety words that never rescale a fixed amount: "좀 부족했어". "반만" = eaten fraction 0.5.
- named-unit examples: 1 스쿱, 1봉, "모스버거 더블베이컨치즈버거 단품" (1 burger = 230 g / 540 kcal); variants keep their own key ("오메가 3" vs "오메가 6"); "2스쿱 after 1스쿱 + 물 300" is 2 x serving; 1인분 vs 3인분 are 1x and 3x the standard.
- progress talk the owner must never read: "저장하는 중", "스크립트를 찾고 있어요", "캐시에서 찾는 중", "받았는데 시각은 아래 버튼으로...". The estimate marker on cards is "[추정]". <!-- estate-scrub:allow(product-authored list of banned progress phrases, not an owner quote) -->

