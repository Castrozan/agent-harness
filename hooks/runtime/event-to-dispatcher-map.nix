{
  dispatchersByEvent = {
    PreToolUse = "pre-tool-use-dispatcher";
    PostToolUse = "post-tool-use-dispatcher";
    SessionStart = "session-start-dispatcher";
    UserPromptSubmit = "user-prompt-submit-dispatcher";
    Stop = "stop-dispatcher";
    SubagentStop = "stop-dispatcher";
  };
  inlineExceptionEvents = [ "PermissionRequest" ];
}
