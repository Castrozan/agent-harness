{ inputs }:
{
  home-assistant = inputs.home-assistant.skill;
  memory-system = "${inputs.memory-system}/skills/memory-system";
  ril = inputs.read-it-later.skill;
}
