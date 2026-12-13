"""Tkinter shell for the DOMAIN-0014 governed calibration workspace."""

from __future__ import annotations

import tkinter as tk
from decimal import Decimal, InvalidOperation
from tkinter import messagebox, ttk
from typing import ClassVar
from uuid import uuid4

from standailone.calibration.workspace import (
    CalibrationWorkspaceService,
    CommitLifecycleState,
    ProposalLifecycleState,
    ValidationLifecycleState,
    WorkspaceValidationError,
)
from standailone.domain.primitives import EngineeringIdentifier


class CalibrationWorkspaceApp:
    """Offline workstation shell connected through workspace application contracts."""

    COLOR: ClassVar[dict[str, str]] = {
        "window": "#0B1118",
        "header": "#081018",
        "surface": "#111A24",
        "surface_2": "#172330",
        "surface_3": "#1D2B39",
        "border": "#2B3D4F",
        "text": "#E8F0F7",
        "muted": "#91A3B5",
        "cyan": "#42D3D0",
        "cyan_dark": "#123B43",
        "green": "#42C983",
        "green_dark": "#133B2A",
        "amber": "#F4B860",
        "amber_dark": "#49351C",
        "red": "#FF6B6B",
        "red_dark": "#482326",
        "active_cell": "#166F79",
        "selected_cell": "#245B65",
        "proposed_cell": "#876019",
    }

    def __init__(
        self,
        service: CalibrationWorkspaceService,
        *,
        parent: tk.Misc | None = None,
    ) -> None:
        self._standalone = parent is None

        if parent is None:
            self.root: tk.Misc = tk.Tk()
            self.root.title("StandAIlone | Calibration Workspace")
            self.root.geometry("1460x900")
            self.root.minsize(1180, 720)
            self.root.configure(bg=self.COLOR["window"])
        else:
            self.root = parent

            self.service = service
            self.model = self.service.query()
            self.selected: set[tuple[int, ...]] = set()
            self.active_coordinate: tuple[int, ...] | None = None

            self._configure_styles()
            self._build_layout()
            self.refresh()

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
        style.configure("Workspace.TFrame", background=self.COLOR["window"])
        style.configure("Panel.TFrame", background=self.COLOR["surface"])
        style.configure("Card.TFrame", background=self.COLOR["surface_2"])
        style.configure("Header.TFrame", background=self.COLOR["header"])
        style.configure(
            "Brand.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["cyan"],
            font=("Segoe UI Semibold", 13),
        )
        style.configure(
            "HeaderTitle.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["text"],
            font=("Segoe UI Semibold", 11),
        )
        style.configure(
            "HeaderMeta.TLabel",
            background=self.COLOR["header"],
            foreground=self.COLOR["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "PanelTitle.TLabel",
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
            "CardTitle.TLabel",
            background=self.COLOR["surface_2"],
            foreground=self.COLOR["muted"],
            font=("Segoe UI Semibold", 8),
        )
        style.configure(
            "CardValue.TLabel",
            background=self.COLOR["surface_2"],
            foreground=self.COLOR["text"],
            font=("Segoe UI Semibold", 11),
        )
        style.configure(
            "TButton",
            background=self.COLOR["surface_3"],
            foreground=self.COLOR["text"],
            bordercolor=self.COLOR["border"],
            padding=(10, 7),
        )
        style.map(
            "TButton",
            background=[
                ("active", "#294256"),
                ("pressed", "#1C2D3C"),
                ("disabled", "#151F29"),
            ],
            foreground=[("disabled", "#586A7A")],
        )
        style.configure(
            "Primary.TButton",
            background=self.COLOR["cyan_dark"],
            foreground=self.COLOR["cyan"],
            bordercolor=self.COLOR["cyan"],
            font=("Segoe UI Semibold", 9),
        )
        style.configure(
            "Danger.TButton",
            background=self.COLOR["red_dark"],
            foreground="#FFCACA",
            bordercolor="#6D353A",
        )
        style.configure(
            "Treeview",
            background=self.COLOR["surface"],
            fieldbackground=self.COLOR["surface"],
            foreground=self.COLOR["text"],
            rowheight=27,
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
        style.configure(
            "TEntry",
            fieldbackground=self.COLOR["surface_2"],
            foreground=self.COLOR["text"],
            padding=7,
        )

    def _build_layout(self) -> None:
        shell = ttk.Frame(self.root, style="Workspace.TFrame")
        shell.pack(fill=tk.BOTH, expand=True)
        self._build_header(shell)

        body = ttk.PanedWindow(shell, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 6))

        explorer_panel = ttk.Frame(body, style="Panel.TFrame", padding=10)
        canvas_panel = ttk.Frame(body, style="Panel.TFrame", padding=10)
        inspector_panel = ttk.Frame(body, style="Panel.TFrame", padding=10)
        body.add(explorer_panel, weight=2)
        body.add(canvas_panel, weight=7)
        body.add(inspector_panel, weight=3)

        self._build_explorer(explorer_panel)
        self._build_canvas(canvas_panel)
        self._build_inspector(inspector_panel)
        self._build_dock(shell)

    def _build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Header.TFrame", padding=(14, 10))
        header.pack(fill=tk.X)
        ttk.Label(header, text="STANDAILONE", style="Brand.TLabel").pack(
            side=tk.LEFT
        )
        ttk.Separator(header, orient=tk.VERTICAL).pack(
            side=tk.LEFT,
            fill=tk.Y,
            padx=12,
        )
        ttk.Label(
            header,
            text="Calibration Workspace",
            style="HeaderTitle.TLabel",
        ).pack(side=tk.LEFT)
        self.validation_badge = tk.Label(
            header,
            text="NOT EVALUATED",
            bg=self.COLOR["amber_dark"],
            fg=self.COLOR["amber"],
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=4,
        )
        self.validation_badge.pack(side=tk.RIGHT, padx=(8, 0))
        self.status_label = ttk.Label(
            header,
            text="OFFLINE",
            style="HeaderMeta.TLabel",
        )
        self.status_label.pack(side=tk.RIGHT)

    def _build_explorer(self, parent: ttk.Frame) -> None:
        ttk.Label(
            parent,
            text="CALIBRATION EXPLORER",
            style="PanelTitle.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            parent,
            text="Project, calibration objects, and retained revisions",
            style="Muted.TLabel",
            wraplength=230,
        ).pack(anchor=tk.W, pady=(2, 10))
        self.search_var = tk.StringVar(value="Search calibration objects")
        search = ttk.Entry(parent, textvariable=self.search_var)
        search.pack(fill=tk.X, pady=(0, 8))
        search.bind("<FocusIn>", self._clear_search_hint)
        self.explorer_tree = ttk.Treeview(parent, show="tree")
        self.explorer_tree.pack(fill=tk.BOTH, expand=True)
        self.explorer_tree.bind("<<TreeviewSelect>>", self._on_explorer_select)

    def _clear_search_hint(self, _event: object) -> None:
        if self.search_var.get() == "Search calibration objects":
            self.search_var.set("")

    def _build_canvas(self, parent: ttk.Frame) -> None:
        heading = ttk.Frame(parent, style="Panel.TFrame")
        heading.pack(fill=tk.X)
        ttk.Label(
            heading,
            text="CALIBRATION CANVAS",
            style="PanelTitle.TLabel",
        ).pack(side=tk.LEFT)
        self.selection_label = ttk.Label(
            heading,
            text="No cells selected",
            style="Muted.TLabel",
        )
        self.selection_label.pack(side=tk.RIGHT)
        self.table_description = ttk.Label(parent, text="", style="Muted.TLabel")
        self.table_description.pack(anchor=tk.W, pady=(3, 8))

        tabs = ttk.Notebook(parent)
        tabs.pack(fill=tk.BOTH, expand=True)
        self.table_tab = ttk.Frame(tabs, style="Panel.TFrame", padding=8)
        self.compare_tab = ttk.Frame(tabs, style="Panel.TFrame", padding=8)
        tabs.add(self.table_tab, text="Numerical Table")
        tabs.add(self.compare_tab, text="Revision Delta")

        self.table_frame = ttk.Frame(self.table_tab, style="Panel.TFrame")
        self.table_frame.pack(fill=tk.BOTH, expand=True)
        self.compare_text = tk.Text(
            self.compare_tab,
            wrap=tk.NONE,
            bg=self.COLOR["surface"],
            fg=self.COLOR["text"],
            insertbackground=self.COLOR["text"],
            relief=tk.FLAT,
            borderwidth=0,
            font=("Cascadia Mono", 10),
            padx=12,
            pady=12,
        )
        self.compare_text.pack(fill=tk.BOTH, expand=True)

    def _build_inspector(self, parent: ttk.Frame) -> None:
        ttk.Label(
            parent,
            text="ENGINEERING INSPECTOR",
            style="PanelTitle.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            parent,
            text="Active operating point and governed proposal context",
            style="Muted.TLabel",
            wraplength=300,
        ).pack(anchor=tk.W, pady=(2, 10))

        summary = ttk.Frame(parent, style="Card.TFrame", padding=10)
        summary.pack(fill=tk.X)
        self.coord_value = ttk.Label(
            summary,
            text="No cell selected",
            style="CardValue.TLabel",
        )
        self.coord_value.pack(anchor=tk.W)
        self.operating_point_value = ttk.Label(
            summary,
            text="Select a table cell to inspect",
            style="CardTitle.TLabel",
        )
        self.operating_point_value.pack(anchor=tk.W, pady=(4, 0))

        self.inspector_text = tk.Text(
            parent,
            wrap=tk.WORD,
            bg=self.COLOR["surface"],
            fg=self.COLOR["text"],
            insertbackground=self.COLOR["text"],
            relief=tk.FLAT,
            borderwidth=0,
            font=("Segoe UI", 10),
            padx=4,
            pady=10,
            spacing1=2,
            spacing3=4,
        )
        self.inspector_text.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.inspector_text.configure(state=tk.DISABLED)

    def _build_dock(self, parent: ttk.Frame) -> None:
        dock = ttk.Frame(parent, style="Panel.TFrame", padding=(10, 8))
        dock.pack(fill=tk.X, padx=10, pady=(0, 10))
        top = ttk.Frame(dock, style="Panel.TFrame")
        top.pack(fill=tk.X)
        ttk.Label(top, text="CHANGE SET", style="PanelTitle.TLabel").pack(
            side=tk.LEFT
        )
        self.bottom_text = ttk.Label(
            top,
            text="No proposed changes",
            style="Muted.TLabel",
            anchor=tk.E,
        )
        self.bottom_text.pack(
            side=tk.RIGHT,
            fill=tk.X,
            expand=True,
            padx=(16, 0),
        )
        ttk.Separator(dock, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

        actions = ttk.Frame(dock, style="Panel.TFrame")
        actions.pack(fill=tk.X)
        for text, command in (
            ("Offset", self._offset_dialog),
            ("Scale", self._scale_dialog),
            ("Replace", self._replace_dialog),
            ("Interpolate", self._interpolate),
            ("Smooth", self._smooth),
        ):
            ttk.Button(actions, text=text, command=command).pack(
                side=tk.LEFT,
                padx=(0, 5),
            )
        ttk.Separator(actions, orient=tk.VERTICAL).pack(
            side=tk.LEFT,
            fill=tk.Y,
            padx=6,
        )
        ttk.Button(actions, text="Undo", command=self._undo).pack(side=tk.LEFT)
        ttk.Button(actions, text="Redo", command=self._redo).pack(
            side=tk.LEFT,
            padx=(5, 0),
        )
        self.commit_button = ttk.Button(
            actions,
            text="Commit Revision",
            command=self._commit_dialog,
            style="Primary.TButton",
        )
        self.commit_button.pack(side=tk.RIGHT)
        ttk.Button(
            actions,
            text="Validate",
            command=self._validate,
            style="Primary.TButton",
        ).pack(side=tk.RIGHT, padx=(0, 6))
        ttk.Button(
            actions,
            text="Discard",
            command=self._discard,
            style="Danger.TButton",
        ).pack(side=tk.RIGHT, padx=(0, 6))

    def refresh(self) -> None:
        self.model = self.service.query()
        revision = self.model.explorer.revision_id.rsplit(":", 1)[-1]
        self.status_label.configure(
            text=(
                "OFFLINE  |  REPOSITORY "
                f"{self.model.repository_state.value.upper()}"
                f"  |  REVISION {revision}"
            )
        )
        self.table_description.configure(text=self.model.table.description)
        self._render_validation_badge()
        self._render_explorer()
        self._render_table()
        self._render_inspector()
        self._render_bottom()
        self._render_compare()

    def _render_validation_badge(self) -> None:
        appearance = {
            ValidationLifecycleState.VALID: (
                "VALID",
                self.COLOR["green_dark"],
                self.COLOR["green"],
            ),
            ValidationLifecycleState.INVALID: (
                "INVALID",
                self.COLOR["red_dark"],
                self.COLOR["red"],
            ),
            ValidationLifecycleState.STALE: (
                "STALE",
                self.COLOR["amber_dark"],
                self.COLOR["amber"],
            ),
            ValidationLifecycleState.NOT_EVALUATED: (
                "NOT EVALUATED",
                self.COLOR["amber_dark"],
                self.COLOR["amber"],
            ),
        }
        text, background, foreground = appearance[self.model.validation.status]
        self.validation_badge.configure(
            text=text,
            bg=background,
            fg=foreground,
        )

    def _render_explorer(self) -> None:
        self.explorer_tree.delete(*self.explorer_tree.get_children())
        project = self.explorer_tree.insert(
            "",
            tk.END,
            text=self.model.explorer.project_name,
            open=True,
        )
        calibration = self.explorer_tree.insert(
            project,
            tk.END,
            text="Representative 2-Axis",
            open=True,
        )
        self.explorer_tree.insert(
            calibration,
            tk.END,
            text=self.model.explorer.table_name,
        )
        revisions = self.explorer_tree.insert(
            calibration,
            tk.END,
            text="Revision History",
            open=True,
        )
        for revision in self.model.history:
            label = str(revision.revision_id).rsplit(":", 1)[-1]
            self.explorer_tree.insert(
                revisions,
                tk.END,
                text=f"Revision {label}",
                values=(label,),
                tags=("revision",),
        )


    def _on_explorer_select(self, _event: object) -> None:
        selection = self.explorer_tree.selection()
        if not selection:
            return

        item_id = selection[0]
        tags = self.explorer_tree.item(item_id, "tags")

        if "revision" not in tags:
            return

        revision_value = self.explorer_tree.item(item_id, "values")[0]
        revision_id = EngineeringIdentifier("revision", str(revision_value))

        self.model = self.service.open_revision(revision_id)
        self.selected.clear()
        self.active_coordinate = None
        self.refresh()

    def _render_table(self) -> None:
        for widget in self.table_frame.winfo_children():
            widget.destroy()

        table = self.model.table
        selected_count = len(self.selected)
        if self.active_coordinate is not None:
            selection_text = (
                f"{selected_count} selected  |  Active {self.active_coordinate}"
            )
        elif selected_count:
            selection_text = f"{selected_count} selected"
        else:
            selection_text = "No cells selected"
        self.selection_label.configure(text=selection_text)

        self.table_frame.grid_columnconfigure(0, weight=0, minsize=110)
        corner_text = (
            f"{table.y_axis}\n({table.y_axis_unit})  \\  "
            f"{table.x_axis}\n({table.x_axis_unit})"
        )
        tk.Label(
            self.table_frame,
            text=corner_text,
            bg=self.COLOR["surface_2"],
            fg=self.COLOR["muted"],
            font=("Segoe UI Semibold", 8),
            padx=8,
            pady=8,
        ).grid(row=0, column=0, padx=3, pady=3, sticky="nsew")

        for x_index, breakpoint in enumerate(table.x_breakpoints):
            self.table_frame.grid_columnconfigure(
                x_index + 1,
                weight=1,
                uniform="calibration-column",
            )
            tk.Label(
                self.table_frame,
                text=f"{breakpoint}\n{table.x_axis_unit}",
                bg=self.COLOR["surface_2"],
                fg=self.COLOR["text"],
                font=("Segoe UI Semibold", 9),
                padx=8,
                pady=9,
            ).grid(
                row=0,
                column=x_index + 1,
                padx=3,
                pady=3,
                sticky="nsew",
            )

        for y_index, breakpoint in enumerate(table.y_breakpoints):
            self.table_frame.grid_rowconfigure(
                y_index + 1,
                weight=1,
                uniform="calibration-row",
            )
            tk.Label(
                self.table_frame,
                text=f"{breakpoint}\n{table.y_axis_unit}",
                bg=self.COLOR["surface_2"],
                fg=self.COLOR["text"],
                font=("Segoe UI Semibold", 9),
                padx=8,
                pady=8,
            ).grid(
                row=y_index + 1,
                column=0,
                padx=3,
                pady=3,
                sticky="nsew",
            )

            for x_index, cell in enumerate(table.cells[y_index]):
                coordinate = cell.coordinate
                background = self._cell_background(
                    coordinate,
                    cell.state,
                    Decimal(cell.proposed_value),
                )
                delta_unit = "pp" if table.value_unit == "%" else table.value_unit
                delta = Decimal(cell.absolute_delta).normalize()
                active = coordinate == self.active_coordinate
                tk.Button(
                    self.table_frame,
                    text=(
                        f"{cell.proposed_value} {table.value_unit}\n"
                        f"{delta:+f} {delta_unit}"
                    ),
                    command=lambda item=coordinate: self._select(item),
                    bg=background,
                    fg="#FFFFFF",
                    activebackground=self.COLOR["active_cell"],
                    activeforeground="#FFFFFF",
                    font=("Segoe UI Semibold", 11),
                    relief=tk.SUNKEN if active else tk.RAISED,
                    borderwidth=3 if active else 1,
                    cursor="hand2",
                    padx=8,
                    pady=12,
                ).grid(
                    row=y_index + 1,
                    column=x_index + 1,
                    padx=3,
                    pady=3,
                    sticky="nsew",
                )

    def _cell_background(
        self,
        coordinate: tuple[int, ...],
        state: str,
        proposed: Decimal,
    ) -> str:
        ratio = max(0.0, min(1.0, float(proposed) / 100.0))
        red = int(27 + ratio * 45)
        green = int(53 + (1.0 - ratio) * 28)
        blue = int(71 + (1.0 - ratio) * 22)
        background = f"#{red:02x}{green:02x}{blue:02x}"
        if state == "proposed":
            background = self.COLOR["proposed_cell"]
        if coordinate in self.selected:
            background = self.COLOR["selected_cell"]
        if coordinate == self.active_coordinate:
            background = self.COLOR["active_cell"]
        return background

    def _render_inspector(self) -> None:
        coordinate = self._effective_coordinate()
        if coordinate is None:
            self.coord_value.configure(text="No cell selected")
            self.operating_point_value.configure(
                text="Select a table cell to inspect"
            )
        else:
            x, y = coordinate
            cell = self.model.table.cells[y][x]
            self.coord_value.configure(text=f"Cell {coordinate}")
            self.operating_point_value.configure(
                text=(
                    f"{cell.axis_values[0]} {self.model.table.x_axis_unit}"
                    "  |  "
                    f"{cell.axis_values[1]} {self.model.table.y_axis_unit}"
                )
            )
        self.inspector_text.configure(state=tk.NORMAL)
        self.inspector_text.delete("1.0", tk.END)
        self.inspector_text.insert("1.0", self._inspector_content())
        self.inspector_text.configure(state=tk.DISABLED)

    def _effective_coordinate(self) -> tuple[int, ...] | None:
        if self.active_coordinate in self.selected:
            return self.active_coordinate
        return sorted(self.selected)[-1] if self.selected else None

    def _inspector_content(self) -> str:
        selected_coordinates = tuple(sorted(self.selected))
        coordinate = self.active_coordinate
        if coordinate not in self.selected:
            coordinate = selected_coordinates[-1] if selected_coordinates else None
        change_set = self.model.change_set
        validation = self.model.validation
        lines = [
            (
                "Selected coordinates: "
                + (
                    ", ".join(str(item) for item in selected_coordinates)
                    if selected_coordinates
                    else "none"
                )
            ),
            f"Calibration: {self.model.explorer.calibration_id}",
            f"Revision: {self.model.explorer.revision_id}",
            f"Proposal: {change_set.proposal_id or 'none'}",
            f"Proposal version: {change_set.proposal_version}",
            f"Validation: {validation.status.value}",
            f"Evaluation: {validation.evaluation_id or 'none'}",
            (
                "Evaluated proposal version: "
                f"{validation.evaluated_proposal_version or 'none'}"
            ),
            (
                "Validated proposal version: "
                f"{validation.validated_proposal_version or 'none'}"
            ),
        ]
        if coordinate is None:
            lines.extend(
                (
                    "Inspected coordinate: none",
                    "Authoritative value: not selected",
                    "Proposed value: not selected",
                    "Absolute delta: not selected",
                    "Relative delta: not selected",
                )
            )
            return "\n".join(lines)

        x, y = coordinate
        cell = self.model.table.cells[y][x]
        absolute_delta = Decimal(cell.absolute_delta).normalize()
        absolute_delta_text = f"{absolute_delta:+f}"
        if self.model.table.value_unit == "%":
            absolute_delta_text += " percentage points"
        else:
            absolute_delta_text += f" {self.model.table.value_unit}"
        relative_delta = (
            f"{Decimal(cell.relative_delta_percent).normalize():+f}%"
            if cell.relative_delta_percent is not None
            else "not defined (authoritative value is zero)"
        )
        lines.extend(
            (
                f"Inspected coordinate: {coordinate}",
                f"X-axis ({self.model.table.x_axis}): "
                f"{cell.axis_values[0]} {self.model.table.x_axis_unit}",
                f"Y-axis ({self.model.table.y_axis}): "
                f"{cell.axis_values[1]} {self.model.table.y_axis_unit}",
                f"Authoritative value: {cell.authoritative_value} "
                f"{self.model.table.value_unit}",
                f"Proposed value: {cell.proposed_value} "
                f"{self.model.table.value_unit}",
                f"Absolute delta: {absolute_delta_text}",
                f"Relative delta: {relative_delta}",
            )
        )
        return "\n".join(lines)

    def _render_bottom(self) -> None:
        change_set = self.model.change_set
        validation = self.model.validation
        text = (
            f"{change_set.changed_cell_count} changed cells"
            f"  |  {change_set.operation_count} operations"
            f"  |  proposal v{change_set.proposal_version}"
            f"  |  validated v{change_set.validated_proposal_version or 'none'}"
            f"  |  {change_set.proposal_state.value}"
            f"  |  errors {validation.error_count}"
            f" / warnings {validation.warning_count}"
            f" / indeterminate {validation.not_evaluated_count}"
        )
        if self.model.commit.message:
            text += f"  |  {self.model.commit.message}"
        self.bottom_text.configure(text=text)
        commit_allowed = (
            change_set.proposal_state is ProposalLifecycleState.VALIDATED
            and change_set.validation_status is ValidationLifecycleState.VALID
            and change_set.validated_proposal_version
            == change_set.proposal_version
        )
        self.commit_button.configure(
            state=tk.NORMAL if commit_allowed else tk.DISABLED
        )

    def _render_compare(self) -> None:
        self.compare_text.configure(state=tk.NORMAL)
        self.compare_text.delete("1.0", tk.END)
        history = [item.revision_id for item in self.model.history]
        if len(history) < 2:
            self.compare_text.insert(
                "1.0",
                (
                    "REVISION DELTA\n\n"
                    "Commit an authoritative revision to enable "
                    "before / after comparison."
                ),
            )
            self.compare_text.configure(state=tk.DISABLED)
            return

        before_id = EngineeringIdentifier(
            "revision",
            str(history[0]).rsplit(":", 1)[-1],
        )
        after_id = EngineeringIdentifier(
            "revision",
            str(history[-1]).rsplit(":", 1)[-1],
        )
        comparison = self.service.compare(before_id, after_id)
        lines = [
            "REVISION DELTA",
            "",
            f"BEFORE  {comparison.before_revision_id}",
            f"AFTER   {comparison.after_revision_id}",
            "",
            "COORDINATE   BEFORE      AFTER       DELTA",
            "----------   ----------  ----------  ----------",
        ]
        lines.extend(
            f"[{x},{y}]".ljust(13)
            + f"{before_value}%".ljust(12)
            + f"{after_value}%".ljust(12)
            + str(delta)
            for x, y, before_value, after_value, delta in comparison.changed_cells
        )
        self.compare_text.insert("1.0", "\n".join(lines))
        self.compare_text.configure(state=tk.DISABLED)

    def _select(self, coordinate: tuple[int, ...]) -> None:
        if coordinate in self.selected:
            self.selected.remove(coordinate)
            self.active_coordinate = (
                sorted(self.selected)[-1] if self.selected else None
            )
        else:
            self.selected.add(coordinate)
            self.active_coordinate = coordinate
        self.refresh()

    def _selected_coordinates(self) -> tuple[tuple[int, ...], ...]:
        if not self.selected:
            raise tk.TclError("Select at least one calibration cell.")
        return tuple(sorted(self.selected))

    def _decimal_dialog(self, title: str, label: str) -> Decimal:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        result: list[Decimal] = []
        ttk.Label(dialog, text=label).pack(padx=16, pady=(16, 8))
        entry = ttk.Entry(dialog)
        entry.pack(padx=16)
        entry.focus_set()

        def accept() -> None:
            try:
                result.append(Decimal(entry.get().strip()))
                dialog.destroy()
            except InvalidOperation:
                entry.focus_set()

        ttk.Button(
            dialog,
            text="Apply",
            command=accept,
            style="Primary.TButton",
        ).pack(pady=16)
        self.root.wait_window(dialog)
        if not result:
            raise tk.TclError("Operation cancelled.")
        return result[0]

    def _offset_dialog(self) -> None:
        try:
            value = self._decimal_dialog(
                "Engineering-unit offset",
                "Offset in percentage points:",
            )
            self.model = self.service.propose_unit_offset(
                self._selected_coordinates(),
                value,
            )
        except (tk.TclError, RuntimeError) as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _scale_dialog(self) -> None:
        try:
            value = self._decimal_dialog(
                "Relative percentage scale",
                "Relative change (%):",
            )
            self.model = self.service.propose_relative_scale(
                self._selected_coordinates(),
                value,
            )
        except (tk.TclError, RuntimeError) as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _replace_dialog(self) -> None:
        try:
            coordinates = self._selected_coordinates()
            value = self._decimal_dialog(
                "Replace selected cell",
                "Proposed percentage:",
            )
            coordinate = (
                self.active_coordinate
                if self.active_coordinate in self.selected
                else coordinates[-1]
            )
            self.model = self.service.propose_replacement(coordinate, value)
        except (tk.TclError, RuntimeError) as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _interpolate(self) -> None:
        try:
            self.model = self.service.propose_deterministic_interpolation(
                self._selected_coordinates()
            )
        except (tk.TclError, RuntimeError) as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _smooth(self) -> None:
        try:
            self.model = self.service.propose_deterministic_smoothing(
                self._selected_coordinates()
            )
        except (tk.TclError, RuntimeError) as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _undo(self) -> None:
        try:
            self.model = self.service.undo()
        except RuntimeError as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _redo(self) -> None:
        try:
            self.model = self.service.redo()
        except RuntimeError as error:
            messagebox.showwarning("Operation", str(error))
        self.refresh()

    def _discard(self) -> None:
        self.model = self.service.discard()
        self.selected.clear()
        self.active_coordinate = None
        self.refresh()

    def _validate(self) -> None:
        try:
            self.model = self.service.validate()
        except RuntimeError as error:
            messagebox.showwarning("Validation", str(error))
        self.refresh()

    def _commit_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Commit authoritative revision")
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(
            dialog,
            text="Reason for governed revision:",
        ).pack(padx=16, pady=(16, 8))
        entry = ttk.Entry(dialog, width=50)
        entry.pack(padx=16)
        entry.focus_set()

        def commit() -> None:
            reason = entry.get().strip()
            if not reason:
                return
            try:
                self.model = self.service.commit_with_outcome(
                    reason,
                    str(uuid4()),
                )
                if self.model.commit.status is CommitLifecycleState.COMMITTED:
                    dialog.destroy()
                    self.selected.clear()
                    self.active_coordinate = None
                elif self.model.commit.message:
                    messagebox.showwarning("Commit", self.model.commit.message)
            except WorkspaceValidationError as error:
                messagebox.showwarning("Commit", str(error))
            self.refresh()

        ttk.Button(
            dialog,
            text="Commit Revision",
            command=commit,
            style="Primary.TButton",
        ).pack(pady=16)

    def run(self) -> None:
        """Run the workspace only when it owns the Tk application window."""

        if not self._standalone:
            raise RuntimeError(
                "Embedded CalibrationWorkspaceApp instances are managed "
                "by the StandAIlone application shell."
            )

        self.root.mainloop()


def main() -> None:
    storage_directory = r"C:\Standailone\data\calibration\domain0014"
    raise RuntimeError(
        "Use a composition root from scripts/run_calibration_workspace.py "
        f"to supply storage {storage_directory!r}."
    )


if __name__ == "__main__":
    main()
