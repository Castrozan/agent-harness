# Merge request without an assignee

Name the assignee in the command that creates it: `glab mr create --assignee @me ...`, or
`glab api -X POST projects/<id>/merge_requests -f assignee_id=<id> ...`. The guard reads only the command line, so pass the
field there even when the body is in a file. When nobody can be assigned, prefix the command with
`MERGE_REQUEST_WITHOUT_ASSIGNEE_SANCTIONED=1`.
