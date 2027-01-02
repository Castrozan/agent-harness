---
name: forge
description: Open, review and merge pull or merge requests.
---

### Operating

Pass the repository of the branch's upstream remote explicitly to `gh` or `glab`, whose default can hit another account.
Give every request an assignee. Reply inside the review thread.

Hooks commit every edit, in company repositories without that repository's own commit checks. Before opening a request
there, squash them in one command: `git reset --soft $(git merge-base HEAD origin/TARGET) && git commit -m MESSAGE`.

In Castrozan repositories, dotfiles included, merge as soon as the change is ready without waiting for CI.
