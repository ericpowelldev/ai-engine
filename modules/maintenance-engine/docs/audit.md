# The engine's audit

The procedure `audit-engine`, which the owner starts, audits the engine as a whole. Scripted audits find candidate problems mechanically, readers answer the audit items of `audit/items.json` with quoted evidence, a second reader checks their findings, and the script `gate` refuses the report until the reading is proven. The audit changes nothing: the owner decides each fix after the report, and the script `fixes` applies the accepted ones.

The readers judge the engine against the guide `engine-standards`, which states how the engine's files, modules, code, documents, and tests are written. The worker tier of the readers and of the second reader is the option `tiers`, and the most characters of one area is the option `area_chars`.
