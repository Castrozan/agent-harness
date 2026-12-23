{ config, ... }:
{
  home.file.".grok/AGENTS.md".source = "${config.agentPlugins.bundle}/plugin/instructions/core.md";
}
