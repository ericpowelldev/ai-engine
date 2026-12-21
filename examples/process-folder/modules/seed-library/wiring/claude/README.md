# The wiring of seed-library for Claude

The module's agent settings document for the brand `claude`, `settings.json`, in the words of Claude's own settings file. The engine hands its settings to that file.

- Reading the catalogue never asks first.
- A session fetches no outside page.
- The env `SEED_LIBRARY_SITE` of the profile reaches the session's own environment.
- The agent writes `feedbackSurveyState` itself, so a change to it is left unreported.
