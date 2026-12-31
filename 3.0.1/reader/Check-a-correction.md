# Did that change?

Open **Check-a-correction.cmd**. Choose **Try the example**. Search for one of the words below.

| Type | What to check |
|---|---|
| beach | Jo replied to the exact invitation and withdrew it. We still do not know a new meeting place. |
| copper | Ray replaced the copper box with a silver one. Check both messages. |
| picnic | Mae wrote about both a picnic and a bike yesterday. A vague correction could refer to either. |

Each result shows the original words, speaker, date, message ID and line number. Keep the original transcript. The window opens files read-only and sends nothing over the network. Searching a message can help catch a later correction that a summary left out.

## For another transcript

Choose **Open a transcript**. This small utility accepts UTF-8, tab-separated Phoenix transcripts like [the example](updates.tsv). It is separate from ordinary Hermes chat. A raw chat export in a different format needs conversion before this tool can read it.

Use one message per row. The headings in order are `id`, `date`, `speaker`, `topic`, `message` and optionally `reply_to`. Supply the original ID, timestamp with UTC offset, speaker and message text. Use a question mark for an unknown topic. A dash in the last column means there is no link to a previous message. Each message needs a unique ID. The limits are 32 MiB, 150,000 messages and 5,000 characters per message.

## What the warnings mean

This tool searches English phrasing, topic labels, explicit reply links, references to message IDs and the calendar day before a message was sent. A withdrawal does not supply a new fact. A different speaker cannot silently replace the original. Check the source if a reply refers to two possible messages, quotes someone else, arrives out of order or comes from an untrusted speaker. The tool cannot verify identities. It can miss paraphrases and indirect allusions. It can also show harmless follow-ups. The absence of a warning is never proof that a statement is current.

For the synthetic transcript extractor, `revisit.check_draft` checks the proposed ID, quote, author, topic and time against the source before following the thread. The separate benchmark deliberately omits later messages from one input. That is a controlled test of lost context, not a measurement of how often summaries fail in ordinary use.
