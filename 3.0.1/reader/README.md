# Phoenix Correction Reader 3.0.1

Look up an old message and check whether a later reply changed it. This small Windows utility uses Python and the transcript you select. It works offline without a model, GPU or Hermes session.

## Start

1. Extract the whole ZIP to a dedicated folder on a fixed local drive. Keep its files together.
2. Use a trusted Python 3.12 installation with Tkinter. The launcher expects the command python to open that installation.
3. Double-click **Check-a-correction.cmd**. Choose **Try the example**. Search for **beach**, **copper** and **picnic** in turn.
4. Select a message to see its exact words, date, speaker and source line alongside possible changes. A vague reference to yesterday can point to several messages. Check the originals before deciding.

See [the transcript guide](Check-a-correction.md) and [the eight-message example](updates.tsv). The second file, [events.tsv](events.tsv), supplies twelve more fictional messages for the tests. Both examples are invented.

## Limits and privacy

The input must be a UTF-8 Phoenix TSV with one message per row and a timezone on every date. The file limits are 32 MiB, 150,000 messages and 5,000 characters per message. The list displays up to 120 matches at once. Large files can take longer because the reader checks the selected transcript again when you pick a result.

The program opens the selected file for reading. It has no model call, network client, indexing service or installer. Keep sensitive material on a private local drive outside cloud sync. Use ordinary local paths without symbolic links or junctions. Only run trusted source files in the extracted folder.

The search relies on English wording, IDs and message links. It cannot authenticate a speaker or prove a fact is still current. Check the source. A generic conversation export needs conversion first. Use a complete header and at least one row. The window accepts a UTF-8 byte-order mark before a valid transcript. If the file contains just the mark, the window rejects it and lets you pick another file.

## Check the code

In the extracted folder, run these offline unit tests with the same Python installation.

    python -I -B -S test_revisit.py

To check the window with the invented example in a hidden session, run the following command.

    python -I -B -S review_window.py --check

This source package contains the Caldera Phoenix 3.0.1 notebook correction reader, its tests, two synthetic fixtures and its guide. The portable version of revisit.py imports its helper from this folder. The only code taken from the Phoenix-Long reader is the original Refusal exception, require function and local path checker, with their standard-library imports. No Caldera engine, model, runtime, private transcript or benchmark archive is included.

The SHA-256 values in CHECKSUMS.sha256 help identify accidental changes after extraction. Keep the separately supplied ZIP checksum for comparison.
