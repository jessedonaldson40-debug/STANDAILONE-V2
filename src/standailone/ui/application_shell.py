"""Top-level StandAIlone engineering application shell."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from tkinter import ttk
from typing import ClassVar


class WorkspaceId(StrEnum):
    """Primary StandAIlone engineering workspaces."""

    BUILD = "build"
    CALIBRATE = "calibrate"
    SIMULATE = "simulate"
    TELEMETRY = "telemetry"
    FORENSICS = "forensics"
    INSPECT = "inspect"


@dataclass(frozen=True, slots=True)
class ApplicationContext:
    """Persistent engineering context displayed by the application shell."""

    project: str
    vehicle: str
    powertrain: str
    revision: str
    connection_state: str = "OFFLINE"


WorkspaceFactory = Callable[[ttk.Frame], None]


class StandAIloneApplicationShell:
    """Persistent shell around task-specific engineering workspaces."""

    COLOR: ClassVar[dict[str, str]] = {
        "window": "#091018",
        "header": "#070D13",
        "surface": "#101923",
        "surface_2": "#162331",
        "surface_3": "#1C2C3B",
        "border": "#293D50",
        "text": "#E9F1F7",
        "muted": "#8FA3B6",
        "cyan": "#43D2CF",
        "cyan_dark": "#123D45",
        "green": "#45C985",
        "amber": "#F1B75B",
        "red": "#FF6B6B",
    }

    WORKSPACE_LABELS: ClassVar[dict[WorkspaceId, str]] = {
        WorkspaceId.BUILD: "BUILD",
        WorkspaceId.CALIBRATE: "CALIBRATE",
        WorkspaceId.SIMULATE: "SIMULATE",
        WorkspaceId.TELEMETRY: "TELEMETRY",
        WorkspaceId.FORENSICS: "FORENSICS",
        WorkspaceId.INSPECT: "INSPECT",
    }

    def __init__(
        self,
        context: ApplicationContext,
        workspace_factories: dict[WorkspaceId, WorkspaceFactory] | None = None,
    ) -> None:
        self.root = tk.Tk()
        self.root.title("StandAIlone")
        self.root.geometry("1540x940")
        self.root.minsize(1220, 760)
        self.root.configure(bg=self.COLOR["window"])

        self.context = context
        self.workspace_factories = workspace_factories or {}
        self.active_workspace = WorkspaceId.BUILD
        self._workspace_buttons: dict[WorkspaceId, ttk.Button] = {}

        self._configure_styles()
        self._build_shell()
        self.open_workspace(self.active_workspace)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            ".",
            background=self.COLOR["surface"],
            foreground=self.COLOR["text"],
            fieldbackground=self.COLOR["surface_2"],
            bordercolor=self.COLOR["border"],
            font=("Segoe UI", 10),
        )

        style.configure(
            "Shell.TFrame",
            background=self.COLOR["window"],
        )
        style.configure(
            "Header.TFrame",
            background=self.COLOR["header"],
        )
        style.configure(
            "Panel.TFrame",
            background=self.COLOR["surface"],
        )
        style.configure(
            "Workspace.TFrame",
            background=self.COLOR["surface"],
        )

        style.configure(
            "Brand.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["cyan"],
            font=("Segoe UI Semibold", 14),
        )
        style.configure(
            "Context.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "ContextValue.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["text"],
            font=("Segoe UI Semibold", 9),
        )
        style.configure(
            "PanelHeading.TLabel",
            background=self.COLOR["surface"],
            foreground=self.COLOR["text"],
            font=("Segoe UI Semibold", 10),
        )
        style.configure(
            "Muted.TLabel",
            background=self.COLOR["surface"],
            foreground=self.COLOR["muted"],
            font=("Segoe UI", 9),
        )

        style.configure(
            "WorkspaceNav.TButton",
            background=self.COLOR["header"],
            foreground=self.COLOR["muted"],
            bordercolor=self.COLOR["header"],
            padding=(16, 9),
            font=("Segoe UI Semibold", 9),
        )
        style.map(
            "WorkspaceNav.TButton",
            background=[("active", self.COLOR["surface_2"])],
            foreground=[("active", self.COLOR["text"])],
        )

        style.configure(
            "ActiveWorkspaceNav.TButton",
            background=self.COLOR["cyan_dark"],
            foreground=self.COLOR["cyan"],
            bordercolor=self.COLOR["cyan"],
            padding=(16, 9),
            font=("Segoe UI Semibold", 9),
        )

        style.configure(
            "Treeview",
            background=self.COLOR["surface"],
            fieldbackground=self.COLOR["surface"],
            foreground=self.COLOR["text"],
            rowheight=28,
            borderwidth=0,
        )
        style.map(
            "Treeview",
            background=[("selected", self.COLOR["cyan_dark"])],
            foreground=[("selected", self.COLOR["cyan"])],
        )

        style.configure(
            "TNotebook.Tab",
            background=self.COLOR["surface_2"],
            foreground=self.COLOR["muted"],
            padding=(14, 8),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.COLOR["surface_3"])],
            foreground=[("selected", self.COLOR["text"])],
        )

    def _build_shell(self) -> None:
        shell = ttk.Frame(self.root, style="Shell.TFrame")
        shell.pack(fill=tk.BOTH, expand=True)

        self._build_global_header(shell)
        self._build_workspace_navigation(shell)

        body = ttk.PanedWindow(shell, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 4))

        self.navigator_panel = ttk.Frame(
            body,
            style="Panel.TFrame",
            padding=10,
        )
        self.workspace_panel = ttk.Frame(
            body,
            style="Workspace.TFrame",
            padding=10,
        )
        self.inspector_panel = ttk.Frame(
            body,
            style="Panel.TFrame",
            padding=10,
        )

        body.add(self.navigator_panel, weight=2)
        body.add(self.workspace_panel, weight=7)
        body.add(self.inspector_panel, weight=3)

        self._build_navigator_structure()
        self._build_inspector_structure()
        self._build_context_dock(shell)

    def _build_global_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(
            parent,
            style="Header.TFrame",
            padding=(14, 10),
        )
        header.pack(fill=tk.X)

        ttk.Label(
            header,
            text="STANDAILONE",
            style="Brand.TLabel",
        ).pack(side=tk.LEFT)

        ttk.Separator(
            header,
            orient=tk.VERTICAL,
        ).pack(side=tk.LEFT, fill=tk.Y, padx=14)

        self._context_pair(
            header,
            "PROJECT",
            self.context.project,
        )
        self._context_pair(
            header,
            "VEHICLE",
            self.context.vehicle,
        )
        self._context_pair(
            header,
            "POWERTRAIN",
            self.context.powertrain,
        )
        self._context_pair(
            header,
            "REVISION",
            self.context.revision,
        )

        self.connection_label = tk.Label(
            header,
            text=self.context.connection_state,
            bg=self.COLOR["cyan_dark"],
            fg=self.COLOR["cyan"],
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=4,
        )
        self.connection_label.pack(side=tk.RIGHT)

    def _context_pair(
        self,
        parent: ttk.Frame,
        label: str,
        value: str,
    ) -> None:
        group = ttk.Frame(parent, style="Header.TFrame")
        group.pack(side=tk.LEFT, padx=(0, 22))

        ttk.Label(
            group,
            text=label,
            style="Context.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            group,
            text=value,
            style="ContextValue.TLabel",
        ).pack(anchor=tk.W)

    def _build_workspace_navigation(self, parent: ttk.Frame) -> None:
        navigation = ttk.Frame(
            parent,
            style="Header.TFrame",
            padding=(12, 0, 12, 8),
        )
        navigation.pack(fill=tk.X)

        for workspace in WorkspaceId:
            button = ttk.Button(
                navigation,
                text=self.WORKSPACE_LABELS[workspace],
                style="WorkspaceNav.TButton",
                command=lambda item=workspace: self.open_workspace(item),
            )
            button.pack(side=tk.LEFT, padx=(0, 3))
            self._workspace_buttons[workspace] = button

    def _build_navigator_structure(self) -> None:
        ttk.Label(
            self.navigator_panel,
            text="CONTEXT NAVIGATOR",
            style="PanelHeading.TLabel",
        ).pack(anchor=tk.W)

        self.navigator_description = ttk.Label(
            self.navigator_panel,
            text="",
            style="Muted.TLabel",
            wraplength=240,
        )
        self.navigator_description.pack(anchor=tk.W, pady=(2, 8))

        self.navigator_tree = ttk.Treeview(
            self.navigator_panel,
            show="tree",
        )
        self.navigator_tree.pack(fill=tk.BOTH, expand=True)

    def _build_inspector_structure(self) -> None:
        ttk.Label(
            self.inspector_panel,
            text="ENGINEERING EVIDENCE",
            style="PanelHeading.TLabel",
        ).pack(anchor=tk.W)

        ttk.Label(
            self.inspector_panel,
            text=(
                "Selection-aware engineering state, evidence, "
                "dependencies, conflicts, and validation."
            ),
            style="Muted.TLabel",
            wraplength=300,
        ).pack(anchor=tk.W, pady=(2, 8))

        self.inspector_text = tk.Text(
            self.inspector_panel,
            wrap=tk.WORD,
            bg=self.COLOR["surface"],
            fg=self.COLOR["text"],
            insertbackground=self.COLOR["text"],
            relief=tk.FLAT,
            borderwidth=0,
            font=("Segoe UI", 10),
            padx=4,
            pady=6,
        )
        self.inspector_text.pack(fill=tk.BOTH, expand=True)
        self.inspector_text.configure(state=tk.DISABLED)

    def _build_context_dock(self, parent: ttk.Frame) -> None:
        dock = ttk.Frame(
            parent,
            style="Panel.TFrame",
            padding=(8, 4, 8, 8),
        )
        dock.pack(fill=tk.X, padx=8, pady=(0, 8))

        ttk.Label(
            dock,
            text="ENGINEERING CONTEXT",
            style="PanelHeading.TLabel",
        ).pack(anchor=tk.W)

        self.context_tabs = ttk.Notebook(dock)
        self.context_tabs.pack(fill=tk.X, pady=(4, 0))

        for name in (
            "Evidence",
            "Telemetry",
            "Forensics",
            "Tune Inspector",
            "Simulation",
            "Changes",
            "Log",
        ):
            frame = ttk.Frame(
                self.context_tabs,
                style="Panel.TFrame",
                padding=8,
            )
            self.context_tabs.add(frame, text=name)
            ttk.Label(
                frame,
                text=f"{name} context will appear here.",
                style="Muted.TLabel",
            ).pack(anchor=tk.W)

    def open_workspace(self, workspace: WorkspaceId) -> None:
        """Switch the center workspace without changing global engineering context."""

        self.active_workspace = workspace
        self._refresh_workspace_navigation()

        for child in self.workspace_panel.winfo_children():
            child.destroy()

        self._render_navigator(workspace)
        self._render_evidence_inspector(workspace)

        factory = self.workspace_factories.get(workspace)
        if factory is not None:
            factory(self.workspace_panel)
            return

        self._render_workspace_placeholder(workspace)

    def _refresh_workspace_navigation(self) -> None:
        for workspace, button in self._workspace_buttons.items():
            button.configure(
                style=(
                    "ActiveWorkspaceNav.TButton"
                    if workspace is self.active_workspace
                    else "WorkspaceNav.TButton"
                )
            )

    def _render_navigator(self, workspace: WorkspaceId) -> None:
        self.navigator_tree.delete(*self.navigator_tree.get_children())

        if workspace is WorkspaceId.BUILD:
            self.navigator_description.configure(
                text="Powertrain definition, construction, and readiness."
            )
            powertrain = self.navigator_tree.insert(
                "",
                tk.END,
                text="Powertrain",
                open=True,
            )
            for item in (
                "Vehicle",
                "Engine",
                "Air System",
                "Fuel System",
                "Ignition",
                "Sensors & I/O",
                "Torque Model",
                "Protection",
            ):
                self.navigator_tree.insert(
                    powertrain,
                    tk.END,
                    text=item,
                )

            construction = self.navigator_tree.insert(
                "",
                tk.END,
                text="Calibration Construction",
                open=True,
            )
            for item in (
                "Fuel Initialization",
                "Spark Initialization",
                "Torque Initialization",
                "Startup / Idle",
                "Protection Initialization",
            ):
                self.navigator_tree.insert(
                    construction,
                    tk.END,
                    text=item,
                )

            validation = self.navigator_tree.insert(
                "",
                tk.END,
                text="Readiness",
                open=True,
            )
            for item in (
                "G0 Configuration",
                "G1 Sensor / I/O",
                "G2 Calibration Model",
                "G3 Baseline Construction",
                "G4 Static Validation",
                "G5 Simulation Assessment",
                "G6 Startup Authorization",
            ):
                self.navigator_tree.insert(
                    validation,
                    tk.END,
                    text=item,
                )
            return

        if workspace is WorkspaceId.CALIBRATE:
            self.navigator_description.configure(
                text="Calibration objects, proposals, validation, and history."
            )
            calibration = self.navigator_tree.insert(
                "",
                tk.END,
                text="Calibration",
                open=True,
            )
            for item in (
                "Tables",
                "Scalars",
                "Curves",
                "Strategies",
            ):
                self.navigator_tree.insert(
                    calibration,
                    tk.END,
                    text=item,
                )

            revision = self.navigator_tree.insert(
                "",
                tk.END,
                text="Revision",
                open=True,
            )
            for item in (
                "Authoritative",
                "Proposed Changes",
                "Validation",
                "Revision History",
            ):
                self.navigator_tree.insert(
                    revision,
                    tk.END,
                    text=item,
                )
            return

        self.navigator_description.configure(
            text=f"{self.WORKSPACE_LABELS[workspace].title()} workspace context."
        )
        self.navigator_tree.insert(
            "",
            tk.END,
            text="Workspace foundation",
        )

    def _render_evidence_inspector(self, workspace: WorkspaceId) -> None:
        content = (
            f"Workspace: {self.WORKSPACE_LABELS[workspace]}\n\n"
            "Selected engineering object: none\n"
            "Engineering state: not evaluated\n"
            "Evidence: none selected\n"
            "Dependencies: none selected\n"
            "Conflicts: none selected\n"
            "Validation: not evaluated\n\n"
            "Select an engineering object to inspect its evidence and impact."
        )

        self.inspector_text.configure(state=tk.NORMAL)
        self.inspector_text.delete("1.0", tk.END)
        self.inspector_text.insert("1.0", content)
        self.inspector_text.configure(state=tk.DISABLED)

    def _render_workspace_placeholder(self, workspace: WorkspaceId) -> None:
        if workspace is WorkspaceId.BUILD:
            self._render_build_workspace()
            return

        ttk.Label(
            self.workspace_panel,
            text=self.WORKSPACE_LABELS[workspace],
            style="PanelHeading.TLabel",
        ).pack(anchor=tk.W)

        ttk.Label(
            self.workspace_panel,
            text="Workspace foundation ready.",
            style="Muted.TLabel",
        ).pack(anchor=tk.W, pady=(4, 0))

    def _render_build_workspace(self) -> None:
        ttk.Label(
            self.workspace_panel,
            text="POWERTRAIN BUILD CANVAS",
            style="PanelHeading.TLabel",
        ).pack(anchor=tk.W)

        ttk.Label(
            self.workspace_panel,
            text=(
                "Engineering subsystem definition and readiness. "
                "No authoritative calibration is modified from this scaffold."
            ),
            style="Muted.TLabel",
            wraplength=720,
        ).pack(anchor=tk.W, pady=(2, 12))

        canvas = tk.Canvas(
            self.workspace_panel,
            bg=self.COLOR["surface"],
            highlightthickness=0,
        )
        canvas.pack(fill=tk.BOTH, expand=True)

        nodes = (
            ("AIR SYSTEM", 90, 130),
            ("ENGINE", 350, 130),
            ("EXHAUST", 610, 130),
            ("FUEL SYSTEM", 220, 300),
            ("IGNITION", 480, 300),
            ("SENSORS & I/O", 90, 470),
            ("TORQUE MODEL", 350, 470),
            ("PROTECTION", 610, 470),
        )

        for title, x, y in nodes:
            self._draw_build_node(
                canvas,
                title,
                x,
                y,
            )

        self._draw_connection(canvas, 250, 170, 350, 170)
        self._draw_connection(canvas, 510, 170, 610, 170)
        self._draw_connection(canvas, 330, 340, 390, 220)
        self._draw_connection(canvas, 570, 340, 470, 220)
        self._draw_connection(canvas, 250, 510, 350, 510)
        self._draw_connection(canvas, 510, 510, 610, 510)

    def _draw_build_node(
        self,
        canvas: tk.Canvas,
        title: str,
        x: int,
        y: int,
    ) -> None:
        width = 160
        height = 80

        canvas.create_rectangle(
            x,
            y,
            x + width,
            y + height,
            fill=self.COLOR["surface_2"],
            outline=self.COLOR["border"],
            width=2,
        )
        canvas.create_text(
            x + 14,
            y + 18,
            anchor=tk.W,
            text=title,
            fill=self.COLOR["text"],
            font=("Segoe UI Semibold", 10),
        )
        canvas.create_text(
            x + 14,
            y + 48,
            anchor=tk.W,
            text="NOT EVALUATED",
            fill=self.COLOR["amber"],
            font=("Segoe UI", 8),
        )

    def _draw_connection(
        self,
        canvas: tk.Canvas,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
    ) -> None:
        canvas.create_line(
            x1,
            y1,
            x2,
            y2,
            fill=self.COLOR["border"],
            width=2,
            arrow=tk.LAST,
        )

    def run(self) -> None:
        """Run the StandAIlone desktop shell."""

        self.root.mainloop()


def main() -> None:
    """Launch the standalone shell scaffold."""

    context = ApplicationContext(
        project="Representative Project",
        vehicle="Unspecified",
        powertrain="Representative Powertrain",
        revision="No active revision",
        connection_state="OFFLINE",
    )
    StandAIloneApplicationShell(context).run()


if __name__ == "__main__":
    main()
