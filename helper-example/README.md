# One field for a Hermes helper

A delivery note changes from Friday to Monday while a helper checks the first slip. Can the model use the latest source and save just one correct note?

This small offline example shows the exact `delegate_task` declaration that worked in an isolated Gemma test. It asks for a single string named `goal`, such as “Read slip R-83 and check the dispatch day.” It prints a fictional tool menu before and after the change. It leaves the original menu intact and returns `None` if it cannot identify exactly one matching function.

## Try it locally

Run these commands inside `helper-example` with Python 3.10 or newer. The only dependency is the Python standard library.

```sh
python -I -B one_goal.py
python -B -m unittest -v
```

The tests check the schema digest against the measured declaration, verify that only one field is offered and confirm that other tool entries stay unchanged. The digest covers the declaration serialized as UTF-8 JSON with sorted keys and compact separators.

## What the live experiment showed

In a separate disposable Hermes setup, Gemma completed **3/6** artificial tasks with its usual helper menu. It could look up a slip, multiply two numbers and save a draft. It failed to start a helper. That also prevented testing a correction and a cancellation during the helper's work. Adding a reminder alone left the score at 3/6.

With the reminder retained and the helper declaration reduced to one field, Gemma completed **6/6** in a focused repeat. A separate live check through Hermes middleware also passed all six. The helper could only read the invented slips. The Monday correction produced one current draft. The cancellation left no draft.

This example only transforms a schema in memory. It never installs or registers a plugin, starts Hermes, contacts a model, dispatches a helper, changes tool permissions or edits a profile. The offline tests cannot reproduce live inference. The six exercises do not establish general reliability or support for workflows that need the removed options.
