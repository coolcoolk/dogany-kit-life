# episode-session -- Korean locale (owner language ko)

Recognition vocabulary, owner-facing replies/buttons and CLI examples in Korean; read the section for a file before matching or speaking.

## SKILL.md

   the event -> ask "이 경험을 근거로 한 인사이트가 있어요. 그래도 지울까요?";
  ask only the blanks (typ. 사람 / 감상, cap ~2 per event) ->
  `experience-merge <source> <target>` -> "두 경험 하나로 합쳐뒀어요."
  `experience-split <event_id> <record_id,...> [new_title]` -> "따로 떼서 새
  경험으로 나눠뒀어요. 이름 붙여줄까요?"
  objective "어떤 자원이 묶였나" (`experience-query objective ...`),
  subjective "어떤 의미였나" (`experience-query subjective ...`).
  "<insight>"` -> "여기서 얻은 인사이트 하나 남겨뒀어요." + insight text.
- delete event: `experience-delete <event_id>` (rule 2) -> "경험 묶음만
  지웠어요. 안에 있던 기록들은 그대로 남아 있어요."
