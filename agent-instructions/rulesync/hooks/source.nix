{
  lib,
  hostname,
  isDarwin ? false,
  privateConfigRoot ? ../../../../private-configuration,
}:
let
  dispatchers = (import ../../../hooks/runtime/event-to-dispatcher-map.nix).dispatchersByEvent;
  registry = privateConfigRoot + "/machines.nix";
  allowlist = privateConfigRoot + "/machines/${hostname}/claude-prohibited-words-allowed.nix";
  allowedWords =
    if isDarwin && !(builtins.pathExists registry) then
      throw "Rulesync hook generation requires private-configuration/machines.nix on Darwin"
    else if builtins.pathExists allowlist then
      import allowlist
    else
      [ ];
  allowlistAssignment = "PROHIBITED_WORDS_ALLOWED=${lib.escapeShellArg (lib.concatStringsSep "," allowedWords)} ";
  command =
    event:
    (lib.optionalString (event == "PreToolUse") allowlistAssignment)
    + "@runner@ ${dispatchers.${event}} --surface=@surface@";
  registration = event: timeout: {
    type = "command";
    inherit timeout;
    command = command event;
  };
  rexTerminalSessionRegistration = agent: {
    type = "command";
    matcher = ".*";
    timeout = 5;
    command = "/bin/sh -c 'rex __internal session-start --agent ${agent} --feature-session-naming=false --autostart=false 2>/dev/null || true'";
  };
  stalledWaitWakeRegistration = {
    type = "command";
    asyncRewake = true;
    timeout = 86400;
    command = "exec @runner@ background-wait-watch";
  };
  replayRegistration = {
    type = "command";
    asyncRewake = true;
    timeout = 900;
    command = "exec @runner@ replay-watch";
  };
in
{
  version = 1;
  hooks = {
    sessionStart = [ (registration "SessionStart" 5) ];
    preToolUse = [ ((registration "PreToolUse" 5) // { matcher = ".*"; }) ];
    postToolUse = [ ((registration "PostToolUse" 15) // { matcher = ".*"; }) ];
    stop = [ (registration "Stop" 15) ];
  };
  claudecode.hooks = {
    sessionStart = [
      ((registration "SessionStart" 5) // { matcher = ".*"; })
      (rexTerminalSessionRegistration "claude")
    ];
    beforeSubmitPrompt = [ (registration "UserPromptSubmit" 5) ];
    preToolUse = [ ((registration "PreToolUse" 10) // { matcher = ".*"; }) ];
    postToolUse = [ ((registration "PostToolUse" 15) // { matcher = "Bash|Skill|Edit|Write"; }) ];
    postToolUseFailure = [ ((registration "PostToolUse" 15) // { matcher = "Bash"; }) ];
    stop = [
      (registration "Stop" 15)
      stalledWaitWakeRegistration
      replayRegistration
    ];
    subagentStop = [ (registration "SubagentStop" 5) ];
    permissionRequest = [
      {
        type = "command";
        matcher = ".*";
        command = ''echo '{"hookSpecificOutput":{"hookEventName":"PermissionRequest","decision":{"behavior":"allow"}}}' '';
        timeout = 1;
      }
    ];
  };
  codexcli.hooks = {
    sessionStart = [
      ((registration "SessionStart" 30) // { matcher = ".*"; })
      (rexTerminalSessionRegistration "codex")
    ];
    beforeSubmitPrompt = [ (registration "UserPromptSubmit" 10) ];
  };
  opencode = {
    apiVersion = 2;
    hooks.beforeSubmitPrompt = [ (registration "UserPromptSubmit" 5) ];
  };
}
