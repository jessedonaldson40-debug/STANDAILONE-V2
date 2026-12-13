"""Integration-boundary tests for the CALIBRATE shell adapter."""

from __future__ import annotations

from unittest.mock import Mock, patch

from standailone.ui.calibrate_adapter import CalibrateWorkspaceAdapter


def test_calibrate_adapter_mounts_workspace_into_shell_parent() -> None:
    service = Mock()
    parent = Mock()
    embedded_workspace = Mock()

    adapter = CalibrateWorkspaceAdapter(service)

    with patch(
        "standailone.ui.calibrate_adapter.CalibrationWorkspaceApp",
        return_value=embedded_workspace,
    ) as workspace_type:
        adapter.mount(parent)

    workspace_type.assert_called_once_with(
        service,
        parent=parent,
    )
    assert adapter.workspace is embedded_workspace
