"""Composition root for the DOMAIN-0014 offline Calibration Workspace."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from standailone.calibration.durable_repository import (
    JsonCalibrationRevisionHistoryRepository,
    JsonCommitIdempotencyRepository,
)
from standailone.calibration.workspace import CalibrationWorkspaceService
from standailone.ui.calibration_workspace import CalibrationWorkspaceApp


def main() -> None:
    storage_directory = os.environ.get(
        "STANDAILONE_DOMAIN0014_STORAGE",
        r"C:\Standailone\data\calibration\domain0014",
    )
    repository = JsonCalibrationRevisionHistoryRepository(storage_directory)
    idempotency = JsonCommitIdempotencyRepository(storage_directory)
    service = CalibrationWorkspaceService(repository, idempotency)
    CalibrationWorkspaceApp(service).run()


if __name__ == "__main__":
    main()
