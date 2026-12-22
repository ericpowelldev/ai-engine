---
description: Study how the engine and its modules work before judging them or proposing a change to them, in lite mode (everything around one place) or in full mode (the whole engine as the profile loads it).
input: lite or full
feature: study
---

# Study

Study the engine and the profile before you judge them or propose a change. A study reads and changes nothing. Propose nothing, judge nothing, and write no finding until the study is finished. Accuracy and thoroughness come before speed.

The mode is `lite` or `full`. A skill that sends you here names the mode. With no mode, use lite.

## The places

Run `{{SCRIPT:study_places}}`. It prints the engine's root with its README, the README files of the baseline and the library, the profile's chain with a project's profile laid over it, the loaded modules in load order with each one's folder and README, and each content-type with the module that handles it and its folder in a module. Read the places from it, and skip a document that is already in view.

## Lite mode: everything around one place

The place is where a problem sits or where a proposal would land: a document, an entry, a skill, or a script. Reading a rule or a gotcha in full includes the `background` in its `metadata`: why it was added and what it protects.

{{INCLUDE:docs/place-study.md#Around one place}}
5. When what you read raises a question about how the engine works, follow it before you go on.
6. When the place is not known yet, read the engine's README and the baseline's README, and study around each place as the work finds it.

## Full mode: the whole engine as the profile loads it

1. Read the engine's README, the baseline's README, and the library's README in full.
2. Read the README and the `module.json` of every loaded module in full.
3. Read the opening of each other document: its title and its first lines, or a script's opening description.
4. Leave out tests and their fixtures, caches, and files that are not text. Read a file that the study leaves out in full once the work touches it.

## Close the study

Say in a few lines which mode you followed, what you read in full, what you read by its opening, and what you left unread and why. Then go back to the work that sent you here.
