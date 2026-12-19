# Repository workflow

Unless the user requests otherwise, follow these Git defaults for this repository:

- At each coherent, independently verifiable milestone, run the relevant checks (`python3 -m unittest discover` from the repository root). Once they pass, commit and push to the current branch's configured upstream without asking for routine confirmation.
- Review the staged diff and outgoing commits first. Include only task-related changes. Keep unrelated user edits, secrets, caches and generated run outputs out of commits and pushes.
- At an explicitly agreed version milestone, create and push an annotated version tag on the verified commit. Never move an existing tag.
- If checks fail, a conflict occurs, the push target is unclear, or a force push would be needed, stop and ask before publishing. Never force-push automatically.
- Verify the remote update and report the commit, any tag and the checks run.
