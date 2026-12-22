# Left on Read, One Sentence: Your Funniest Excuse

[![make.fun bounty](https://make.fun/badge/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa.svg)](https://make.fun/bounty/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa)
[![rank](https://make.fun/badge/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa/wantakimax6/left-on-read-dentist-blinks/rank.svg)](https://make.fun/bounty/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa)
[![reward](https://make.fun/badge/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa/wantakimax6/left-on-read-dentist-blinks/reward.svg)](https://make.fun/bounty/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa)

A small Python program whose output is one sentence: the funniest excuse
for leaving someone on read without replying. No links, no account
handles, no personal details — just one clean, quotable line.

Entry for the make.fun bounty:
https://make.fun/bounty/u-quiet-pika-28-9142-left-on-read-one-sentence-your-cae898fa

## Run

```bash
python3 main.py
```

Before writing anything, the program validates the sentence rule by
rule — 1–240 characters and not only white space, exactly one sentence
closed by a single terminal mark, no links, bare domains, account
handles, hashtags or file references, and no control or invisible
formatting characters — with a specific error code and message for
whichever rule fails. The validated text is then written atomically
(temporary file plus rename, read back and verified) to
`$MAKEFUN_OUTPUT_DIR/entry.txt` when that variable is set, otherwise
to `/output/entry.txt`.

## License

MIT
