"""Adapter that hosts the governed Calibration Workspace inside the application shell."""

from __future__ import annotations

from tkinter import ttk

from standailone.calibration.workspace import CalibrationWorkspaceService
from standailone.ui.calibration_workspace import CalibrationWorkspaceApp


class CalibrateWorkspaceAdapter:
    """Embed CalibrationWorkspaceApp in the StandAIlone workspace host."""

    def __init__(
        self,
        service: CalibrationWorkspaceService,
    ) -> None:
        self._service = service
        self._workspace: CalibrationWorkspaceApp | None = None

    def mount(self, parent: ttk.Frame) -> None:
        """Mount the calibration workstation into the supplied shell frame."""

        self._workspace = CalibrationWorkspaceApp(
            self._service,
            parent=parent,
        )

    @property
    def workspace(self) -> CalibrationWorkspaceApp | None:
        """Return the currently mounted calibration workspace."""

        return self._workspace
