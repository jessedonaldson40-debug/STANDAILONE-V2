"""Composition root for the StandAIlone engineering application."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from standailone.calibration.durable_repository import (
    JsonCalibrationRevisionHistoryRepository,
    JsonCommitIdempotencyRepository,
)
from standailone.calibration.workspace import CalibrationWorkspaceService
from standailone.ui.application_shell import (
    ApplicationContext,
    StandAIloneApplicationShell,
    WorkspaceId,
)
from standailone.ui.calibrate_adapter import CalibrateWorkspaceAdapter


def main() -> None:
    """Construct governed services and launch the StandAIlone application."""

    storage_directory = os.environ.get(
        "STANDAILONE_DOMAIN0014_STORAGE",
        r"C:\Standailone\data\calibration\domain0014",
    )

    repository = JsonCalibrationRevisionHistoryRepository(
        storage_directory
    )
    idempotency = JsonCommitIdempotencyRepository(
        storage_directory
    )

    calibration_service = CalibrationWorkspaceService(
        repository,
        idempotency,
    )

    calibrate_adapter = CalibrateWorkspaceAdapter(
        calibration_service
    )

    calibration_model = calibration_service.query()

    application_context = ApplicationContext(
        project=calibration_model.explorer.project_name,
        vehicle="Unspecified",
        powertrain="Representative Powertrain",
        revision=calibration_model.explorer.revision_id,
        connection_state="OFFLINE",
    )

    shell = StandAIloneApplicationShell(
        context=application_context,
        workspace_factories={
            WorkspaceId.CALIBRATE: calibrate_adapter.mount,
        },
    )

    shell.run()


if __name__ == "__main__":
    main()
