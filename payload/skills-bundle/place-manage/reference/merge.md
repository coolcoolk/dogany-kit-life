# place-manage -- duplicates: offer + merge
Owner language: read ../i18n/ko.md (section "reference/merge.md") before matching or speaking; ko today.

Read when the user says two rows are one place, when a `DUPE-CANDIDATE`
line appears, or when asked to tidy the place list.

Why it matters: travel knowledge hangs off place rows, so every duplicate
re-bills the same minutes per direction (measured 2026-09-12: 5 of 20 rows
were duplicates of 3 places).

## what you never decide

Which two rows are one place = HIS answer. which row SURVIVES = his answer.
you may notice and ask, never conclude. ask both in one breath:

  the agent speaks the ko merge-confirm question (i18n/ko.md "reference/merge.md"), meaning: "Merge <A> and <B> into one? The name stays <A>; <B> goes in as a room inside it.
   The 45 minutes from home stays with <A>." Exact line in that section.

his sentence already said which is which (the ko "head branch and room D are the same building" form, i18n/ko.md "reference/merge.md") ->
do not ask back; say what you will do in one line, do it.

## the tool does the write (never SQL, never DELETE)

`place_merge.py` repoints every reference (travel rules, appointments, gym
machines), folds edges + carries measures (never two answers for one
metric), teaches folded name + aliases to survivor, moves addresses over as
NON-primary, retires source `status='gone'`, and refuses "done" if any live
future travel block moved. `--db` defaults to the kit DB.

1. record his answer:
   ```
   python3 database/place_merge.py --plan runtime/place-merge-<date>.json \
       --propose --pair "<A>" "<B>" --keep "<the one he said stays>" \
       --said "<what he actually said>" [--sub-place "<room name>"]
   ```
   `--keep` + `--said` are HIS; tool refuses without them or when `--keep`
   is not in the pair. `--sub-place` = what the folded row WAS (a ko "room D" example, i18n/ko.md "reference/merge.md",
   a floor such as "12th floor"); makes it a room of the survivor and blocks the string as a place
   forever. omit when the folded row was not a room. one pair per call;
   repeats append to the same plan (never silently replace).
2. show him: `python3 database/place_merge.py --plan <same> --dry-run`
   (writes nothing). read `merge` / `edge` / `retire` back as one line.
3. do it: `python3 database/place_merge.py --plan <same> --apply`
   - exit 0 + `block census unchanged` = done.
   - exit 2 = refused, nothing written. read it; never retry with another flag.
   - exit 3 = applied but a travel block MOVED. say so; not a success.

Then one line: the agent speaks the ko merged-confirmation line (i18n/ko.md "reference/merge.md") -- merged, name is <survivor>, <room> went in as a room inside it,
travel time unchanged.

## the offer (he should not have to notice first)

Neither surface merges anything.

- `travel-place-add` / `travel-place-upd` print, only when relevant, after
  their normal output:
  ```
  DUPE-CANDIDATE 1
  place-dupe	name_contains	19	<name A>	21	<name A> <room D>	name-contains=<name A> (ko example row in i18n/ko.md "reference/merge.md")
  ```
  mention in ONE line, ONE question, drop it if he does not bite. rides the
  current turn; never its own topic.
- `place-dupes [--strong] [--tolerance N] [<place>]` (read only): when he
  asks to tidy (ko "tidy up places" / "check for duplicates" forms, i18n/ko.md "reference/merge.md"), and once per place
  conversation if the list was never swept.
  ```
  place-dupe	<signals>	<id_a>	<name_a>	<id_b>	<name_b>	<why>
  place-dupe-summary	places=N candidates=M strong=K
  ```

Signals:
- `name_contains`: one name inside the other on a word boundary. usually a room that became a place.
- `shared_address`: same address string. usually one venue, two names.
- `name_is_address`: a NAME equals another row's address. usually a link/calendar string in the name seat.
- `twin_edges`: same origin, same minutes. weakest; never in the registration
  offer; `--strong` drops it. corroboration only.

id columns = ROW ORDER, not a ranking. ignored candidate costs nothing:
never re-raise the pair, never count them at him.
