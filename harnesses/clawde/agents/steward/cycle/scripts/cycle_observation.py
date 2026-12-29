from pathlib import Path

from cycle_commands import CommandRunner
from cycle_configuration import UPSTREAM_REFERENCE, CycleConfiguration
from cycle_entrypoint import observe_entrypoint
from cycle_facts import CycleFacts
from cycle_jobs import active_jobs, rebuild_running
from cycle_operator import unread_local_messages
from cycle_records import (
    read_record,
    read_text,
    revision_record_path,
)
from cycle_repository import Repository

REBUILD_STATE_DIRECTORY = Path.home() / ".local/state/dotfiles/rebuild-job"


def settled_validation(record: dict | None, scopes: tuple[str, ...]) -> dict | None:
    if record and record.get("status") == "running" and not scopes:
        return {**record, "status": "transient"}
    return record


def forget_synchronization_pending(configuration: CycleConfiguration) -> None:
    if not configuration.dry_run:
        configuration.synchronization_pending_file.unlink(missing_ok=True)


def remember_synchronization_pending(
    configuration: CycleConfiguration, now: float
) -> str:
    if not configuration.dry_run:
        configuration.synchronization_pending_file.write_text(f"{now}\n")
    return str(now)


def synchronization_pending_seconds(
    configuration: CycleConfiguration, behind: int, now: float
) -> float:
    if not behind:
        forget_synchronization_pending(configuration)
        return 0
    since = read_text(
        configuration.synchronization_pending_file
    ) or remember_synchronization_pending(configuration, now)
    return now - float(since)


def oldest_unvalidated_age_seconds(
    repository: Repository, last_green: str, head: str, now: float
) -> float:
    if last_green == head:
        return 0
    return now - repository.oldest_commit_time_since(last_green, head)


def failed_packages() -> dict | None:
    failed = (read_record(REBUILD_STATE_DIRECTORY / "package-build.json") or {}).get(
        "failed"
    )
    if not failed:
        return None
    log = REBUILD_STATE_DIRECTORY / "package-build.log"
    return {"packages": failed, "log": str(log)}


def observe(
    configuration: CycleConfiguration, runner: CommandRunner, now: float
) -> CycleFacts:
    repository = Repository(configuration.repository, runner)
    scopes = active_jobs(configuration, runner)
    repository.fetch()
    entrypoint = observe_entrypoint(configuration, runner)
    head = repository.revision("HEAD")
    upstream = repository.revision(UPSTREAM_REFERENCE)
    behind, ahead = repository.divergence()
    dirty_paths = repository.tracked_dirty_paths()
    newest_activity = max(
        repository.commit_time(head),
        repository.commit_time(upstream),
        repository.newest_modification_time(dirty_paths),
        entrypoint.commit_time,
    )
    last_green = read_text(configuration.last_green_file)
    validation = settled_validation(
        read_record(revision_record_path(configuration.validations_directory, head)),
        scopes,
    )
    return CycleFacts(
        branch=repository.current_branch(),
        operation_in_progress=repository.operation_in_progress(),
        active_job_scopes=scopes,
        head=head,
        upstream=upstream,
        behind=behind,
        ahead=ahead,
        tracked_dirty=bool(dirty_paths),
        newest_activity_age_seconds=now - newest_activity,
        oldest_unvalidated_age_seconds=oldest_unvalidated_age_seconds(
            repository, last_green, head, now
        ),
        head_validation=validation,
        recorded_rebase_conflict=read_record(configuration.rebase_conflict_file),
        failed_rebuild=read_record(REBUILD_STATE_DIRECTORY / "unattended-failure.json"),
        failed_packages=failed_packages(),
        rebuild_running=rebuild_running(runner, configuration.state_directory),
        **entrypoint.as_facts(),
        unread_local_messages=unread_local_messages(configuration.inbox_directory),
        synchronization_pending_seconds=synchronization_pending_seconds(
            configuration, behind, now
        ),
        unpublished_submodule_pins=(
            tuple(repository.unpublished_submodule_pins(head)) if ahead else ()
        ),
    )
