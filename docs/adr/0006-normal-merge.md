# 0006: Merge PRs with a normal merge

**Context:** each PR has 2-4 logical commits (`CLAUDE.md`).

**Decision:** merge PRs with a merge commit, not squash or rebase.

**Why:** a normal merge keeps each logical commit visible in the history. A squash would join them into one, and a rebase would lose which PR they came from.

**Consequences:**
- The separate commits stay in the history of `main`, and the merge commit names the PR.
- GitHub has rebase merging turned off, but squash merging is still allowed, so choose "Create a merge commit".
