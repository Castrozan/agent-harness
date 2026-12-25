{ inputs }:
{
  hex = "${inputs.hex}/skills/hex";
  home-assistant = inputs.home-assistant.skill;
  memory-system = inputs.memory-system.skill;
  ril = inputs.read-it-later.skill;
}
