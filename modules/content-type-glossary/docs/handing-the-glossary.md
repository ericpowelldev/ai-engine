# Handing the glossary

Each term is written as one line: the term, its other forms, its meaning, and its `see`. The terms of every module are joined in name order, a later module's term replacing the same term of an earlier one.

- **The main agent:** every term for the role `main`, and every term with no roles, is handed whole as the text part `glossary` of the orientation report, in the form `orientation_report_part` of the engine's library. The report is printed at every start of a session, a resume, a clear, and a compaction, so the agent has the glossary again after each. The report cuts each part to its own size limit, so a profile with a long glossary sets that limit high enough to hold it, or to zero.
- **Workers:** every term for the role `workers`, and every term with no roles, is handed as a part for a worker with the content-type `glossary`.
