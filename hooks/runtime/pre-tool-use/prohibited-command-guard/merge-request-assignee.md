# Merge request without an assignee

It would be missing from its owner's queue. Name the assignee in the command that creates it:

- `glab mr create --assignee @me ...`
- `glab api -X POST projects/<id>/merge_requests -f assignee_id=<id> ...`, with the number `glab api user` prints. The guard
  reads only the command line, so when the body is in a file, pass the field or a query parameter as well.

The target is the host in the command, then `GITLAB_HOST` or `GL_HOST`, then the remotes of the directory it runs in. When
nobody can be assigned, prefix the command with `MERGE_REQUEST_WITHOUT_ASSIGNEE_SANCTIONED=1`.
