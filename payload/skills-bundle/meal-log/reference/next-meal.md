# Next-meal ideas

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now` and use its local clock,
day type, logged meals, next eating occasion and remaining blocks. Never ask
which meal when day-now answers it; an afternoon food request after logged
lunch targets dinner unless the owner explicitly says otherwise. Never infer
attendees from a title; use only stored people/groups. Historical or explicitly
dated requests keep their stated date and meal; day-now supplies current context.

After day-now, suggest 2-3 next-meal candidates with one recommendation and a
brief reason, using the stated ingredients and recorded stock; never re-ask the
meal. Never claim an unrecorded amount is on hand. Suggestions never log intake
or need diet-plan. A satiety reply never licenses guessed advice.
