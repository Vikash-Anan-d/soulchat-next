# Contributing

Start from the README setup and use synthetic accounts. Describe the change, data it touches, consent effects and rollback steps. Include regression tests for success and denial paths and updated screenshots for UI changes. Run TESTING.md before review. Keep credentials, database files and real data out of changes.

Edit requirements.in or requirements-dev.in first. Regenerate the locks in order using uv pip compile --universal --python-version 3.13 with the relevant input and -o requirements.txt or -o requirements-dev.txt. Review pins and audit before merging. Add a forward migration for any persisted schema change.
