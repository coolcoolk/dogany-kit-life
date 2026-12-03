# place-view -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read the section for a file before matching or speaking.

## SKILL.md

- the user asks travel time or "how to get there": "X까지 얼마나 걸려", "여기서 X 어떻게 가",
  "X 가는 길 / 경로", "몇 분 걸려", "지금 나가면 언제 도착".
  - none / "대중교통" / "버스" / "지하철" / "걸어서" -> transit + walk (default).
  - "차로" / "택시" / "운전" / "몇 분 (drive)" -> car.
  (retry with a clearer place name, e.g. add 동/구 or full address).
- `=== 대중교통 ===` route lines: "최적 24분 ... 도착 1,500원 도보 2분 간선버스 8분 ..."
- `=== 도보 ===` : "추천 33 분 2.0km 3,067 걸음 ..."
- `=== 자동차 ===` : "1 실시간 추천 12 분 2.5km 택시비6,200원 ... 서행/원활/정체 ..."
- transit: total time + arrival, key legs (walk N분 -> 버스/지하철 line -> walk N분), fare.
- car: time + distance + 택시비 + live traffic (서행/정체/원활).
- follow output rules: no asterisk-bold, no step narration, Korean, 공손.
