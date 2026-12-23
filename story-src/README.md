# The story inside the Drug Underworld Map

`index.html` carries the story *Illegal Drugs Worldwide*, which plays on
this map when **Play the story** is pressed. Its text, slides, organisations, records,
essays, glossary and country maps sit in one block between the markers
`/* STORY-DATA:BEGIN */` and `/* STORY-DATA:END */`.

The story is written and built in the maps repo (`drug-trade-src/`). That build writes
`capture_story.json`. To bring a rebuilt story into this map:

    python3 story-src/refresh_story.py path/to/capture_story.json index.html

Nothing else in the page changes. The map itself is drawn by MapLibre (globe or flat),
with the Culprits basemaps built into the same map.

The About page is written by `aboutHtml()` in `index.html` and counts its numbers from the data, so it
needs no edit when the story changes. The Map rundown paragraph about the story is plain text and does.
