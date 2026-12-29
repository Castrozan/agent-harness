from dataclasses import replace

from cycle_facts import CycleDecision, CycleFacts, attention, wait


def entrypoint_synchronization(facts: CycleFacts) -> CycleDecision | None:
    if not facts.entrypoint_settled:
        return wait("the machine entrypoint is being worked on")
    if facts.entrypoint_behind and facts.entrypoint_ahead:
        return attention(
            "entrypoint-diverged",
            "the machine entrypoint diverged from its origin",
            revision=facts.entrypoint_head,
        )
    if facts.entrypoint_behind:
        return CycleDecision(
            "fast-forward-entrypoint",
            f"the machine entrypoint is {facts.entrypoint_behind} commits behind",
        )
    return None


def decide_for_entrypoint(facts: CycleFacts) -> CycleDecision:
    synchronization = entrypoint_synchronization(facts)
    if synchronization:
        return synchronization
    if facts.entrypoint_ahead:
        return CycleDecision(
            "push-entrypoint",
            f"{facts.entrypoint_ahead} machine entrypoint commits ahead",
        )
    return decide_rebuild(facts)


def decide_rebuild(facts: CycleFacts) -> CycleDecision:
    if facts.tracked_dirty:
        return wait("uncommitted edits would reach the rebuild")
    decision = (
        wait("the dotfiles changed within the quiet window")
        if facts.work_in_progress
        else CycleDecision("rebuild", "the dotfiles are quiet, so they go live")
    )
    return replace(decision, attention=rebuild_attention(facts))


def rebuild_attention(facts: CycleFacts) -> dict | None:
    failed_rebuild = facts.failed_rebuild or {}
    if failed_rebuild.get("revision") == facts.head:
        return {"kind": "rebuild-failed", **failed_rebuild}
    if facts.failed_packages:
        return {"kind": "packages-failed", **facts.failed_packages}
    return None
