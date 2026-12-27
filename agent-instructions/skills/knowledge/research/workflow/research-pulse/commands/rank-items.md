### Ranking

Rank the pooled items for the topic serialized on the next line.

$INPUTS.topic

They were fetched from GitHub, arXiv, Hacker News, Hugging Face, Reddit, Lobste.rs and X. Collapse items that are the
same underlying thing into one, keeping the most authoritative URL. Score each from 1 to 10 for relevance to the topic,
and assign a theme (Papers | Releases | Discussion | X chatter | Other). Drop hype, marketing and low-signal noise.
Return the items by score, at most the count serialized on the next line.

$INPUTS.max_items

ITEMS: the pooled items are serialized on the next line.

$INPUTS.items
