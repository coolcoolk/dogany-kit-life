# meal-log -- brand page whose nutrition table is an image
Owner language: read ../i18n/ko.md (section "reference/brand-image-page.md") before matching or speaking; ko today.

Read when WebSearch/WebFetch lands on the right product page but the fetched
text has no nutrition/calorie/protein numbers (ko terms: i18n/ko.md "reference/brand-image-page.md"). Korean detail pages bake the
product-information-notice table into a tall image; WebFetch reads text only.

One more tier before LLM estimate. ONE `agent-browser` session: opened at
step 1, closed at step 7. entering = you owe step 7 (success, failure,
abandonment).

1. OPEN the page with the `agent-browser` skill (not WebFetch).
2. ENUMERATE `<img>`: `agent-browser eval "Array.from(document.querySelectorAll('img'))..."`
   (or snapshot). may need to click the product-info / product-info-notice tab first (ko labels: i18n/ko.md "reference/brand-image-page.md") (lazy load).
3. CAPTURE the likely detail image (filename hints): `curl`, or
   `agent-browser screenshot ... -f`.
4. SLICE: very tall (1000x10000+px) -> never Read whole. PIL crop into ~8
   horizontal slices under `files/tmp/`.
5. READ slices, BOTTOM first (nutrition info conventionally near the end).
6. WRITE BACK: `cache-add` `value_source:brand_official`, `source` e.g.
   "label (brand site detail image, <date>)" (ko wording: i18n/ko.md "reference/brand-image-page.md"). placeholder estimate already
   written -> fix with `meal-upd`.
7. CLEANUP (never skip): `agent-browser close --all`, delete image + slices
   from `files/tmp/`.

Genuine LLM estimate only if agent-browser unavailable, image has no table,
or product not found anywhere. fallback does NOT waive step 7.

Enforcement: model judgement only. Gap: step 7 should be a hook/wrapper that
reaps leaked sessions (rule-lane candidate, see audit doc).
