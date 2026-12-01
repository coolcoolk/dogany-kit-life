# workout-log -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read before matching or speaking.

## SKILL.md

- sets / set fixes / abort / session_type tag / live session ("세션 시작",
  "다음 세트", "타이머") -> `workout-session`. program -> `workout-program`.
2. kcal = ACTIVE only. watch "활동 / 총" -> 활동; total may go in note as
   "총 Nkcal". kit refuses kcal equal to note's 총 when 활동 is also there
   (DGN-724) -> re-run with 활동.
   - several body parts ("가슴+삼두") = ONE workout: add first part, then
     same session (usual: "헬스 끝났어" after the session opened, or a repeat
     ("헬스 완료로 체크했어요."), nothing else.
   헬스 40분, 운동 기록 완료
   소모 240kcal
   estimated kcal -> "(추정)" at end of kcal line.
- "오늘 운동 뭐 했지" -> one line per session: "근력 가슴, 삼두 40분 240kcal".
- "오늘 얼마나 태웠어" -> `burn_kcal` + `workout_min`. "이번 주 몇 번" ->
- finality (DGN-669): past date `closed=0` -> append `(잠정, HH:MM 기준)`

## reference/types.md

- 근력: 가슴, 등, 어깨, 하체, 삼두, 이두, 복근
- 유산소: 러닝, 사이클, 스텝퍼, 걷기, 로잉, 수영, 일립티컬
- 유연/회복: 요가, 스트레칭, 폼롤러
- 스포츠/액티비티: 등산, 클라이밍, 축구, 농구, 테니스, 골프
- 펑셔널/HIIT: 크로스핏, F45, 서킷, HIIT, 부트캠프, 컨디셔닝
- "헬스 / 가슴운동" -> 근력/가슴, "등운동" -> 근력/등, "하체/스쿼트" -> 근력/하체,
  "어깨" -> 근력/어깨, "이두" -> 근력/이두, "삼두" -> 근력/삼두,
  "복근/코어/플랭크" -> 근력/복근.
- "러닝 / 5km 뛰었어" -> 유산소/러닝 (distance in note), "자전거" -> 유산소/사이클,
  "천국의 계단/스텝퍼" -> 유산소/스텝퍼, "걷기/산책" -> 유산소/걷기.
- "요가" -> 유연/회복/요가, "스트레칭" -> 유연/회복/스트레칭.
- "등산" -> 스포츠/액티비티/등산, "클라이밍/볼더링" -> 스포츠/액티비티/클라이밍.
- "크로스핏/F45/HIIT/서킷/부트캠프" -> 펑셔널/HIIT/<same word>.
- "PT 받았어", body part unknown -> ask once.
- "전신/풀바디" -> no 전신 subtype; record the parts done (multi-classify).
- watch value known -> 활동 (active), never 총 (total).
  kcal/min running, ~4 kcal/min yoga. reply marks "(추정)".
