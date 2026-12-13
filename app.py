"""LabTrack: CCIS Computer Laboratory Inventory Management System."""

import csv
import calendar as calendar_module
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import mysql.connector

from database import DB_CONFIG, Database


ASSET_CONDITIONS = ("Good", "Fair", "Poor", "Defective")
ASSET_STATUSES = ("Active", "Under Repair", "Retired", "Missing")
ISSUE_STATUSES = ("Open", "In Progress", "Resolved")
MAINTENANCE_TYPES = ("Setup", "Preventive", "Repair", "Upgrade")


def display_date(value):
    return "" if value is None else str(value)


def validate_date(value, label, required=False):
    value = value.strip()
    if not value:
        if required:
            raise ValueError("{} is required.".format(label))
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("{} must use YYYY-MM-DD format.".format(label))


def validate_text(value, label, max_length, required=False):
    value = value.strip()
    if not value:
        if required:
            raise ValueError("{} is required.".format(label))
        return None
    if len(value) > max_length:
        raise ValueError(
            "{} must be {} characters or fewer.".format(label, max_length)
        )
    return value


def validate_cost(value, label, blank_as_zero=False):
    value = value.strip()
    if not value:
        return Decimal("0") if blank_as_zero else None
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError("{} must be a valid decimal number.".format(label))
    if not amount.is_finite() or amount < 0:
        raise ValueError("{} must be a non-negative amount.".format(label))
    if amount > Decimal("99999999.99"):
        raise ValueError("{} cannot exceed 99,999,999.99.".format(label))
    try:
        if amount.quantize(Decimal("0.01")) != amount:
            raise ValueError(
                "{} can have at most 2 decimal places.".format(label)
            )
    except InvalidOperation:
        raise ValueError("{} can have at most 2 decimal places.".format(label))
    return amount


class LabTrackApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LabTrack | CCIS Laboratory Inventory")
        self.geometry("1280x840")
        self.minsize(1050, 680)
        self._configure_styles()
        self.startup_cancelled = False
        if not DB_CONFIG.get("password"):
            password = simpledialog.askstring(
                "LabTrack database login",
                "Enter the password for the labtrack_app MySQL account:",
                show="*",
                parent=self,
            )
            if password is None:
                self.startup_cancelled = True
                self.destroy()
                return
            DB_CONFIG["password"] = password

        self.db = Database()
        self.labs = []
        self.categories = []
        self.suppliers = []
        self.assets_lookup = []
        self.lab_ids = {}
        self.category_ids = {}
        self.supplier_ids = {}
        self.asset_ids = {}
        self.issue_ids = {}
        self.asset_rows = []
        self.issue_rows = []
        self.maintenance_rows = []
        self.report_rows = {}
        self.selected_asset_id = None
        self.selected_issue_id = None

        self._build_ui()
        self.refresh_all(show_success=False)

    def _configure_styles(self):
        self.colors = {
            "background": "#F3F6FA",
            "surface": "#FFFFFF",
            "navy": "#17324D",
            "text": "#24364B",
            "muted": "#66788A",
            "accent": "#167D8D",
            "accent_active": "#116A78",
            "border": "#D8E1EA",
            "tab": "#E8EEF4",
            "stripe": "#F7F9FC",
        }
        self.configure(background=self.colors["background"])
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(
            ".",
            font=("Segoe UI", 10),
            background=self.colors["background"],
            foreground=self.colors["text"],
        )
        style.configure("TFrame", background=self.colors["background"])
        style.configure(
            "Header.TFrame", background=self.colors["navy"], padding=(20, 15)
        )
        style.configure(
            "HeaderTitle.TLabel",
            background=self.colors["navy"],
            foreground="#FFFFFF",
            font=("Segoe UI", 19, "bold"),
        )
        style.configure(
            "HeaderSubtitle.TLabel",
            background=self.colors["navy"],
            foreground="#D7E5F0",
            font=("Segoe UI", 10),
        )
        style.configure(
            "TLabel", background=self.colors["background"], foreground=self.colors["text"]
        )
        style.configure(
            "TLabelframe",
            background=self.colors["background"],
            bordercolor=self.colors["border"],
            relief="solid",
            borderwidth=1,
        )
        style.configure(
            "TLabelframe.Label",
            background=self.colors["background"],
            foreground=self.colors["navy"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "TNotebook",
            background=self.colors["background"],
            borderwidth=0,
            tabmargins=(0, 0, 0, 0),
        )
        style.configure(
            "TNotebook.Tab",
            background=self.colors["tab"],
            foreground=self.colors["muted"],
            padding=(14, 9),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.colors["surface"])],
            foreground=[("selected", self.colors["accent"])],
        )
        style.configure(
            "TButton",
            background=self.colors["surface"],
            foreground=self.colors["navy"],
            bordercolor=self.colors["border"],
            padding=(11, 7),
            relief="solid",
        )
        style.map(
            "TButton",
            background=[("active", self.colors["tab"]), ("disabled", self.colors["tab"])],
            foreground=[("disabled", self.colors["muted"])],
        )
        style.configure(
            "Accent.TButton",
            background=self.colors["accent"],
            foreground="#FFFFFF",
            bordercolor=self.colors["accent"],
        )
        style.map(
            "Accent.TButton",
            background=[("active", self.colors["accent_active"])],
            foreground=[("active", "#FFFFFF")],
        )
        style.configure(
            "Danger.TButton",
            background="#FFF5F4",
            foreground="#A33A32",
            bordercolor="#E9C9C5",
        )
        style.map(
            "Danger.TButton",
            background=[("active", "#FBE7E4")],
            foreground=[("active", "#842D27")],
        )
        style.configure(
            "TEntry",
            fieldbackground=self.colors["surface"],
            foreground=self.colors["text"],
            bordercolor=self.colors["border"],
            padding=6,
        )
        style.configure(
            "TCombobox",
            fieldbackground=self.colors["surface"],
            foreground=self.colors["text"],
            bordercolor=self.colors["border"],
            padding=5,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.colors["surface"])],
            foreground=[("readonly", self.colors["text"])],
        )
        style.configure(
            "Treeview",
            background=self.colors["surface"],
            fieldbackground=self.colors["surface"],
            foreground=self.colors["text"],
            rowheight=29,
            bordercolor=self.colors["border"],
            borderwidth=1,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=self.colors["tab"],
            foreground=self.colors["navy"],
            font=("Segoe UI", 9, "bold"),
            padding=(8, 8),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", self.colors["accent"])],
            foreground=[("selected", "#FFFFFF")],
        )
        style.configure(
            "Status.TFrame",
            background=self.colors["surface"],
            bordercolor=self.colors["border"],
            relief="solid",
            borderwidth=1,
            padding=(12, 6),
        )
        style.configure(
            "Status.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "DetailKey.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9, "bold"),
        )
        style.configure(
            "Metric.TFrame",
            background=self.colors["surface"],
            bordercolor=self.colors["border"],
            borderwidth=1,
            relief="solid",
            padding=(14, 11),
        )
        style.configure(
            "MetricValue.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["navy"],
            font=("Segoe UI", 19, "bold"),
        )
        style.configure(
            "MetricCaption.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 9),
        )

    def _build_ui(self):
        header = ttk.Frame(self, style="Header.TFrame")
        header.pack(fill="x", padx=14, pady=(14, 0))
        ttk.Label(header, text="LabTrack", style="HeaderTitle.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            header,
            text="CCIS COMPUTER LABORATORY INVENTORY MANAGEMENT",
            style="HeaderSubtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        self.status_text = tk.StringVar(value="Ready")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=12)

        self.dashboard_tab = ttk.Frame(self.tabs, padding=8)
        self.assets_tab = ttk.Frame(self.tabs, padding=8)
        self.issues_tab = ttk.Frame(self.tabs, padding=8)
        self.maintenance_tab = ttk.Frame(self.tabs, padding=8)
        self.lookup_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.dashboard_tab, text="Dashboard & Reports")
        self.tabs.add(self.assets_tab, text="Assets")
        self.tabs.add(self.issues_tab, text="Issue Reports")
        self.tabs.add(self.maintenance_tab, text="Maintenance Logs")
        self.tabs.add(self.lookup_tab, text="Reference Data")

        self._build_dashboard()
        self._build_assets()
        self._build_issues()
        self._build_maintenance()
        self._build_lookup_admin()
        status_bar = ttk.Frame(self, style="Status.TFrame")
        status_bar.pack(fill="x", padx=14, pady=(0, 12), side="bottom")
        ttk.Label(
            status_bar, textvariable=self.status_text, style="Status.TLabel"
        ).pack(anchor="w")

    def _build_dashboard(self):
        toolbar = ttk.Frame(self.dashboard_tab)
        toolbar.pack(fill="x", pady=(0, 8))
        ttk.Label(toolbar, text="Warranty window (days):").pack(side="left")
        self.warranty_days = tk.StringVar(value="30")
        ttk.Entry(toolbar, textvariable=self.warranty_days, width=6).pack(
            side="left", padx=(6, 12)
        )
        ttk.Button(toolbar, text="Refresh reports", command=self.refresh_dashboard).pack(
            side="left"
        )
        ttk.Label(toolbar, text="Laboratory").pack(side="left", padx=(14, 5))
        self.report_lab_filter = tk.StringVar(value="All labs")
        self.report_lab_combo = ttk.Combobox(
            toolbar, textvariable=self.report_lab_filter,
            values=("All labs",), state="readonly", width=28
        )
        self.report_lab_combo.pack(side="left")
        ttk.Label(toolbar, text="Category").pack(side="left", padx=(12, 5))
        self.report_category_filter = tk.StringVar(value="All categories")
        self.report_category_combo = ttk.Combobox(
            toolbar, textvariable=self.report_category_filter,
            values=("All categories",), state="readonly", width=22
        )
        self.report_category_combo.pack(side="left")
        ttk.Button(
            toolbar, text="Export current report", command=self._export_current_report
        ).pack(side="right")

        summary = ttk.Frame(self.dashboard_tab)
        summary.pack(fill="x", pady=(0, 12))
        self.metric_vars = {}
        metrics = (
            ("total_assets", "Total assets"),
            ("active_assets", "Active"),
            ("under_repair_assets", "Under repair"),
            ("open_tickets", "Open tickets"),
        )
        for column, (key, caption) in enumerate(metrics):
            card = ttk.Frame(summary, style="Metric.TFrame")
            card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
            summary.columnconfigure(column, weight=1)
            self.metric_vars[key] = tk.StringVar(value="—")
            ttk.Label(
                card, textvariable=self.metric_vars[key], style="MetricValue.TLabel"
            ).pack(anchor="w")
            ttk.Label(card, text=caption, style="MetricCaption.TLabel").pack(
                anchor="w", pady=(2, 0)
            )

        self.report_tabs = ttk.Notebook(self.dashboard_tab)
        self.report_tabs.pack(fill="both", expand=True)
        inventory_frame = ttk.Frame(self.report_tabs, padding=6)
        warranty_frame = ttk.Frame(self.report_tabs, padding=6)
        tickets_frame = ttk.Frame(self.report_tabs, padding=6)
        self.report_tabs.add(inventory_frame, text="Inventory by Laboratory")
        self.report_tabs.add(warranty_frame, text="Expiring Warranties")
        self.report_tabs.add(tickets_frame, text="Open Repair Tickets")

        self.inventory_tree = self._make_tree(
            inventory_frame,
            (
                ("lab_name", "Laboratory", 280),
                ("category_name", "Category", 190),
                ("asset_count", "Asset Count", 110),
                ("total_purchase_cost", "Purchase Cost Total", 170),
            ),
        )
        self._bind_detail_popup(
            self.inventory_tree, "Inventory report"
        )
        self.warranty_tree = self._make_tree(
            warranty_frame,
            (
                ("asset_tag", "Asset Tag", 150),
                ("name", "Asset", 290),
                ("lab_name", "Laboratory", 250),
                ("category_name", "Category", 170),
                ("warranty_expiry", "Warranty Expiry", 130),
                ("days_remaining", "Days Remaining", 120),
            ),
        )
        self._bind_detail_popup(self.warranty_tree, "Warranty details")
        self.tickets_tree = self._make_tree(
            tickets_frame,
            (
                ("issue_id", "Issue ID", 75),
                ("date_reported", "Reported", 145),
                ("status", "Status", 105),
                ("reported_by", "Reported By", 190),
                ("asset_tag", "Asset Tag", 140),
                ("asset_name", "Asset", 230),
                ("lab_name", "Laboratory", 230),
                ("category_name", "Category", 170),
            ),
        )
        self._bind_detail_popup(self.tickets_tree, "Repair ticket details")
        self.report_lab_filter.trace_add("write", self._apply_report_filters)
        self.report_category_filter.trace_add("write", self._apply_report_filters)

    def _build_assets(self):
        controls = ttk.Frame(self.assets_tab)
        controls.pack(fill="x", pady=(0, 8))
        ttk.Label(controls, text="Search").pack(side="left", padx=(0, 6))
        self.asset_search_var = tk.StringVar()
        self.asset_applied_search = ""
        asset_search = ttk.Entry(
            controls, textvariable=self.asset_search_var, width=30
        )
        asset_search.pack(side="left")
        asset_search.bind("<Return>", self._apply_asset_search)
        ttk.Button(
            controls, text="Search", command=self._apply_asset_search,
            style="Accent.TButton"
        ).pack(side="left", padx=(5, 0))
        ttk.Button(
            controls, text="×", width=3, command=self._clear_asset_search
        ).pack(side="left", padx=(3, 0))
        ttk.Label(controls, text="Status").pack(side="left", padx=(14, 6))
        self.asset_status_var = tk.StringVar(value="All statuses")
        ttk.Combobox(
            controls, textvariable=self.asset_status_var,
            values=("All statuses",) + ASSET_STATUSES,
            state="readonly", width=18
        ).pack(side="left")
        self.asset_result_text = tk.StringVar(value="0 assets")
        ttk.Label(controls, textvariable=self.asset_result_text).pack(
            side="left", padx=12
        )
        ttk.Button(
            controls, text="Export CSV",
            command=lambda: self._export_tree(self.assets_tree, "assets.csv")
        ).pack(side="right")
        self.asset_status_var.trace_add("write", self._apply_asset_filters)

        table_frame = ttk.Frame(self.assets_tab)
        table_frame.pack(fill="both", expand=True)
        self.assets_tree = self._make_tree(
            table_frame,
            (
                ("asset_id", "ID", 55),
                ("asset_tag", "Asset Tag", 135),
                ("name", "Name", 220),
                ("brand", "Brand", 105),
                ("model", "Model", 145),
                ("serial_no", "Serial No.", 130),
                ("category_name", "Category", 130),
                ("lab_name", "Laboratory", 205),
                ("supplier_name", "Supplier", 170),
                ("purchase_cost", "Cost", 95),
                ("date_acquired", "Acquired", 105),
                ("warranty_expiry", "Warranty", 105),
                ("condition_status", "Condition", 105),
                ("status", "Status", 110),
            ),
        )
        self.assets_tree.bind("<<TreeviewSelect>>", self._load_selected_asset)
        self._bind_detail_popup(
            self.assets_tree, "Asset details", self._get_asset_details
        )

        form = ttk.LabelFrame(self.assets_tab, text="Asset details", padding=8)
        form.pack(fill="x", pady=(8, 0))
        self.asset_vars = {
            key: tk.StringVar()
            for key in (
                "asset_tag", "name", "brand", "model", "serial_no",
                "category", "lab", "supplier", "purchase_cost",
                "date_acquired", "warranty_expiry", "condition_status", "status",
            )
        }
        fields = (
            ("Asset tag *", "asset_tag", "entry"),
            ("Name *", "name", "entry"),
            ("Brand", "brand", "entry"),
            ("Model", "model", "entry"),
            ("Serial no.", "serial_no", "entry"),
            ("Category *", "category", "combo"),
            ("Laboratory *", "lab", "combo"),
            ("Supplier", "supplier", "combo"),
            ("Purchase cost", "purchase_cost", "entry"),
            ("Date acquired", "date_acquired", "date"),
            ("Warranty expiry", "warranty_expiry", "date"),
            ("Condition", "condition_status", "condition"),
            ("Status", "status", "asset_status"),
        )
        self.asset_widgets = {}
        asset_form_columns = 5
        for index, (label, key, kind) in enumerate(fields):
            row, col = divmod(index, asset_form_columns)
            block = ttk.Frame(form)
            block.grid(row=row, column=col, sticky="ew", padx=5, pady=2)
            ttk.Label(block, text=label).pack(anchor="w")
            if kind == "combo":
                widget = ttk.Combobox(
                    block, textvariable=self.asset_vars[key], state="readonly", width=25
                )
            elif kind == "condition":
                widget = ttk.Combobox(
                    block, textvariable=self.asset_vars[key],
                    values=ASSET_CONDITIONS, state="readonly", width=25
                )
            elif kind == "asset_status":
                widget = ttk.Combobox(
                    block, textvariable=self.asset_vars[key],
                    values=ASSET_STATUSES, state="readonly", width=25
                )
            elif kind == "date":
                widget = self._date_picker(block, self.asset_vars[key])
            else:
                widget = ttk.Entry(block, textvariable=self.asset_vars[key], width=28)
            widget.pack(fill="x")
            self.asset_widgets[key] = widget
        for col in range(asset_form_columns):
            form.columnconfigure(col, weight=1, uniform="asset_form")

        buttons = ttk.Frame(form)
        buttons.grid(
            row=3, column=0, columnspan=asset_form_columns,
            sticky="w", padx=5, pady=(3, 0)
        )
        ttk.Button(
            buttons, text="Add Asset", command=self.add_asset, style="Accent.TButton"
        ).pack(
            side="left", padx=(0, 5)
        )
        ttk.Button(buttons, text="Update Selected", command=self.update_asset).pack(
            side="left", padx=5
        )
        ttk.Button(
            buttons, text="Delete Selected", command=self.delete_asset,
            style="Danger.TButton"
        ).pack(
            side="left", padx=5
        )
        ttk.Button(buttons, text="Clear Form", command=self.clear_asset_form).pack(
            side="left", padx=5
        )
        ttk.Button(buttons, text="Refresh", command=self.refresh_assets).pack(
            side="left", padx=5
        )

    def _build_issues(self):
        controls = ttk.Frame(self.issues_tab)
        controls.pack(fill="x", pady=(0, 8))
        ttk.Label(controls, text="Search").pack(side="left", padx=(0, 6))
        self.issue_search_var = tk.StringVar()
        self.issue_applied_search = ""
        issue_search = ttk.Entry(
            controls, textvariable=self.issue_search_var, width=30
        )
        issue_search.pack(side="left")
        issue_search.bind("<Return>", self._apply_issue_search)
        ttk.Button(
            controls, text="Search", command=self._apply_issue_search,
            style="Accent.TButton"
        ).pack(side="left", padx=(5, 0))
        ttk.Button(
            controls, text="×", width=3, command=self._clear_issue_search
        ).pack(side="left", padx=(3, 0))
        ttk.Label(controls, text="Status").pack(side="left", padx=(14, 6))
        self.issue_status_filter_var = tk.StringVar(value="All statuses")
        ttk.Combobox(
            controls, textvariable=self.issue_status_filter_var,
            values=("All statuses",) + ISSUE_STATUSES,
            state="readonly", width=18
        ).pack(side="left")
        self.issue_result_text = tk.StringVar(value="0 reports")
        ttk.Label(controls, textvariable=self.issue_result_text).pack(
            side="left", padx=12
        )
        ttk.Button(
            controls, text="Export CSV",
            command=lambda: self._export_tree(self.issues_tree, "issue_reports.csv")
        ).pack(side="right")
        self.issue_status_filter_var.trace_add("write", self._apply_issue_filters)

        table_frame = ttk.Frame(self.issues_tab)
        table_frame.pack(fill="both", expand=True)
        self.issues_tree = self._make_tree(
            table_frame,
            (
                ("issue_id", "ID", 60),
                ("date_reported", "Date Reported", 155),
                ("status", "Status", 110),
                ("reported_by", "Reported By", 190),
                ("asset_tag", "Asset Tag", 145),
                ("asset_name", "Asset", 230),
                ("lab_name", "Laboratory", 230),
                ("description", "Description", 360),
            ),
        )
        self.issues_tree.bind("<<TreeviewSelect>>", self._load_selected_issue)
        self._bind_detail_popup(
            self.issues_tree, "Issue report details", self._get_issue_details
        )

        form = ttk.LabelFrame(self.issues_tab, text="Log issue / update status", padding=8)
        form.pack(fill="x", pady=(8, 0))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)
        self.issue_asset_var = tk.StringVar()
        self.issue_reporter_var = tk.StringVar()
        self.issue_description_var = tk.StringVar()
        self.issue_status_var = tk.StringVar(value="Open")
        self.issue_asset_combo = self._form_field(
            form, "Asset *",
            lambda parent: ttk.Combobox(
                parent, textvariable=self.issue_asset_var,
                state="readonly", width=38
            ), 0, 0
        )
        self._form_field(
            form, "Reported by *",
            lambda parent: ttk.Entry(
                parent, textvariable=self.issue_reporter_var, width=34
            ), 0, 2
        )
        self._form_field(
            form, "Description *",
            lambda parent: ttk.Entry(
                parent, textvariable=self.issue_description_var, width=70
            ), 1, 0,
            columnspan=3
        )
        self._form_field(
            form, "Status",
            lambda parent: ttk.Combobox(
                parent, textvariable=self.issue_status_var,
                values=ISSUE_STATUSES, state="readonly", width=20
            ), 2, 0
        )

        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=2, columnspan=2, sticky="w", padx=4, pady=4)
        ttk.Button(
            buttons, text="Log Issue", command=self.add_issue, style="Accent.TButton"
        ).pack(
            side="left", padx=(0, 5)
        )
        ttk.Button(
            buttons, text="Update Selected Status", command=self.update_issue_status
        ).pack(side="left", padx=5)
        ttk.Button(
            buttons, text="Update Selected Details", command=self.update_issue_details
        ).pack(side="left", padx=5)
        ttk.Button(buttons, text="Clear Form", command=self.clear_issue_form).pack(
            side="left", padx=5
        )
        ttk.Button(buttons, text="Refresh", command=self.refresh_issues).pack(
            side="left", padx=5
        )

    def _build_maintenance(self):
        controls = ttk.Frame(self.maintenance_tab)
        controls.pack(fill="x", pady=(0, 8))
        ttk.Label(controls, text="Type").pack(side="left", padx=(0, 5))
        self.maintenance_type_filter = tk.StringVar(value="All types")
        self.maintenance_type_filter_combo = ttk.Combobox(
            controls, textvariable=self.maintenance_type_filter,
            values=("All types",) + MAINTENANCE_TYPES,
            state="readonly", width=15
        )
        self.maintenance_type_filter_combo.pack(side="left")
        ttk.Label(controls, text="Asset").pack(side="left", padx=(10, 5))
        self.maintenance_asset_filter = tk.StringVar(value="All assets")
        self.maintenance_asset_filter_combo = ttk.Combobox(
            controls, textvariable=self.maintenance_asset_filter,
            values=("All assets",), state="readonly", width=28
        )
        self.maintenance_asset_filter_combo.pack(side="left")
        ttk.Label(controls, text="From").pack(side="left", padx=(10, 4))
        self.maintenance_date_from = tk.StringVar()
        self._date_picker(controls, self.maintenance_date_from).pack(
            side="left", padx=(0, 5)
        )
        ttk.Label(controls, text="To").pack(side="left", padx=(4, 4))
        self.maintenance_date_to = tk.StringVar()
        self._date_picker(controls, self.maintenance_date_to).pack(
            side="left", padx=(0, 5)
        )
        self.maintenance_result_text = tk.StringVar(value="0 logs")
        ttk.Label(controls, textvariable=self.maintenance_result_text).pack(
            side="left", padx=5
        )
        ttk.Button(
            controls, text="Export CSV",
            command=lambda: self._export_tree(
                self.maintenance_tree, "maintenance_logs.csv"
            )
        ).pack(side="right")
        ttk.Button(
            controls, text="Clear filters", command=self._clear_maintenance_filters
        ).pack(side="right", padx=(0, 6))
        self.maintenance_type_filter.trace_add(
            "write", self._apply_maintenance_filters
        )
        self.maintenance_asset_filter.trace_add(
            "write", self._apply_maintenance_filters
        )
        self.maintenance_date_from.trace_add(
            "write", self._apply_maintenance_filters
        )
        self.maintenance_date_to.trace_add(
            "write", self._apply_maintenance_filters
        )

        table_frame = ttk.Frame(self.maintenance_tab)
        table_frame.pack(fill="both", expand=True)
        self.maintenance_tree = self._make_tree(
            table_frame,
            (
                ("log_id", "ID", 55),
                ("date_done", "Date Done", 105),
                ("asset_tag", "Asset Tag", 130),
                ("asset_name", "Asset", 205),
                ("issue_id", "Issue ID", 75),
                ("performed_by", "Performed By", 165),
                ("maintenance_type", "Type", 100),
                ("cost", "Cost", 85),
                ("description", "Description", 300),
            ),
        )
        self._bind_detail_popup(
            self.maintenance_tree, "Maintenance log details",
            self._get_maintenance_details
        )

        form = ttk.LabelFrame(self.maintenance_tab, text="Log maintenance", padding=8)
        form.pack(fill="x", pady=(8, 0))
        for col in range(4):
            form.columnconfigure(col, weight=1, uniform="maintenance_form")
        self.maintenance_asset_var = tk.StringVar()
        self.maintenance_issue_var = tk.StringVar()
        self.maintenance_performer_var = tk.StringVar()
        self.maintenance_type_var = tk.StringVar(value="Repair")
        self.maintenance_description_var = tk.StringVar()
        self.maintenance_cost_var = tk.StringVar(value="0")
        self.maintenance_date_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))

        self.maintenance_asset_combo = self._form_field(
            form, "Asset *",
            lambda parent: ttk.Combobox(
                parent, textvariable=self.maintenance_asset_var,
                state="readonly", width=38
            ), 0, 0, columnspan=2
        )
        self.maintenance_asset_combo.bind(
            "<<ComboboxSelected>>", self._maintenance_asset_changed
        )
        self.maintenance_issue_combo = self._form_field(
            form, "Issue (optional)",
            lambda parent: ttk.Combobox(
                parent, textvariable=self.maintenance_issue_var,
                state="readonly", width=38
            ), 0, 2, columnspan=2
        )
        self._form_field(
            form, "Performed by *",
            lambda parent: ttk.Entry(
                parent, textvariable=self.maintenance_performer_var, width=34
            ), 1, 0, columnspan=2
        )
        self._form_field(
            form, "Maintenance type",
            lambda parent: ttk.Combobox(
                parent, textvariable=self.maintenance_type_var,
                values=MAINTENANCE_TYPES, state="readonly", width=30
            ), 1, 2, columnspan=2
        )
        self._form_field(
            form, "Description",
            lambda parent: ttk.Entry(
                parent, textvariable=self.maintenance_description_var, width=70
            ), 2, 0, columnspan=4
        )
        self._form_field(
            form, "Cost",
            lambda parent: ttk.Entry(
                parent, textvariable=self.maintenance_cost_var, width=25
            ), 3, 0, columnspan=2
        )
        self._form_field(
            form, "Date done (YYYY-MM-DD)",
            lambda parent: self._date_picker(
                parent, self.maintenance_date_var
            ), 3, 2, columnspan=2
        )
        buttons = ttk.Frame(form)
        buttons.grid(row=4, column=0, columnspan=4, sticky="w", padx=4, pady=4)
        ttk.Button(
            buttons, text="Log Maintenance", command=self.add_maintenance,
            style="Accent.TButton"
        ).pack(
            side="left", padx=(0, 5)
        )
        ttk.Button(buttons, text="Refresh", command=self.refresh_maintenance).pack(
            side="left", padx=5
        )

    def _build_lookup_admin(self):
        self.lookup_specs = {
            "laboratories": {
                "title": "Laboratories",
                "primary_key": "lab_id",
                "fields": (
                    ("lab_name", "Laboratory name *", 50, True, None),
                    ("location", "Location", 100, False, None),
                ),
            },
            "categories": {
                "title": "Categories",
                "primary_key": "category_id",
                "fields": (
                    ("category_name", "Category name *", 50, True, None),
                    ("asset_type", "Asset type *", 0, True,
                     ("Computer", "Peripheral", "Gadget")),
                ),
            },
            "suppliers": {
                "title": "Suppliers",
                "primary_key": "supplier_id",
                "fields": (
                    ("supplier_name", "Supplier name *", 100, True, None),
                    ("contact_no", "Contact number", 20, False, None),
                ),
            },
        }
        self.lookup_trees = {}
        self.lookup_form_vars = {}
        self.lookup_selected_ids = {}
        inner_tabs = ttk.Notebook(self.lookup_tab)
        inner_tabs.pack(fill="both", expand=True)

        for kind, spec in self.lookup_specs.items():
            page = ttk.Frame(inner_tabs, padding=8)
            inner_tabs.add(page, text=spec["title"])
            columns = [(spec["primary_key"], "ID", 75)]
            columns.extend(
                (field[0], field[1].replace(" *", ""), 220)
                for field in spec["fields"]
            )
            tree = self._make_tree(page, columns)
            tree.bind(
                "<<TreeviewSelect>>",
                lambda _event, selected_kind=kind:
                    self._load_selected_lookup(selected_kind),
            )
            self._bind_detail_popup(tree, "{} details".format(spec["title"]))
            self.lookup_trees[kind] = tree
            self.lookup_selected_ids[kind] = None

            form = ttk.LabelFrame(page, text="Add or edit {}".format(spec["title"].lower()), padding=8)
            form.pack(fill="x", pady=(8, 0))
            self.lookup_form_vars[kind] = {}
            for column, (field, label, _max_length, _required, choices) in enumerate(
                spec["fields"]
            ):
                variable = tk.StringVar()
                self.lookup_form_vars[kind][field] = variable
                if choices:
                    factory = lambda parent, var=variable, values=choices: ttk.Combobox(
                        parent, textvariable=var, values=values,
                        state="readonly", width=32
                    )
                else:
                    factory = lambda parent, var=variable: ttk.Entry(
                        parent, textvariable=var, width=35
                    )
                self._form_field(form, label, factory, 0, column)
                form.columnconfigure(column, weight=1)

            buttons = ttk.Frame(form)
            buttons.grid(
                row=1, column=0, columnspan=len(spec["fields"]),
                sticky="w", padx=4, pady=4
            )
            ttk.Button(
                buttons, text="Add", style="Accent.TButton",
                command=lambda selected_kind=kind:
                    self.add_lookup_record(selected_kind)
            ).pack(side="left", padx=(0, 5))
            ttk.Button(
                buttons, text="Update Selected",
                command=lambda selected_kind=kind:
                    self.update_lookup_record(selected_kind)
            ).pack(side="left", padx=5)
            ttk.Button(
                buttons, text="Delete Selected", style="Danger.TButton",
                command=lambda selected_kind=kind:
                    self.delete_lookup_record(selected_kind)
            ).pack(side="left", padx=5)
            ttk.Button(
                buttons, text="Clear",
                command=lambda selected_kind=kind:
                    self.clear_lookup_form(selected_kind)
            ).pack(side="left", padx=5)

    @staticmethod
    def _form_field(parent, label, widget, row, column, columnspan=1):
        block = ttk.Frame(parent)
        block.grid(
            row=row, column=column, columnspan=columnspan, sticky="ew",
            padx=4, pady=2
        )
        ttk.Label(block, text=label).pack(anchor="w")
        child = widget(block)
        child.pack(fill="x")
        return child

    def _date_picker(self, parent, variable):
        wrapper = ttk.Frame(parent)
        entry = ttk.Entry(wrapper, textvariable=variable)
        entry.pack(side="left", fill="x", expand=True)
        ttk.Button(
            wrapper, text="Pick", width=5,
            command=lambda target=variable: self._open_date_picker(target)
        ).pack(side="left", padx=(4, 0))
        return wrapper

    def _open_date_picker(self, variable):
        try:
            selected = date.fromisoformat(variable.get().strip())
        except ValueError:
            selected = date.today()
        year, month = selected.year, selected.month
        popup = tk.Toplevel(self)
        popup.title("Choose a date")
        popup.transient(self)
        popup.resizable(False, False)
        popup.grab_set()

        content = ttk.Frame(popup, padding=10)
        content.pack(fill="both", expand=True)
        calendar_grid = ttk.Frame(content)
        calendar_grid.pack()
        month_label = ttk.Label(
            calendar_grid, font=("Segoe UI", 10, "bold"), anchor="center"
        )
        month_label.grid(row=0, column=1, columnspan=5, sticky="ew", padx=4, pady=4)

        def draw_month(target_year, target_month):
            for child in calendar_grid.winfo_children():
                if child not in (month_label,):
                    child.destroy()
            month_label.configure(
                text=date(target_year, target_month, 1).strftime("%B %Y")
            )
            ttk.Button(
                calendar_grid, text="<",
                command=lambda: shift_month(-1)
            ).grid(row=0, column=0, padx=2)
            ttk.Button(
                calendar_grid, text=">",
                command=lambda: shift_month(1)
            ).grid(row=0, column=6, padx=2)
            for col, weekday in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
                ttk.Label(
                    calendar_grid, text=weekday, width=4, anchor="center"
                ).grid(row=1, column=col, padx=1, pady=(4, 2))
            for row, week in enumerate(
                calendar_module.monthcalendar(target_year, target_month), start=2
            ):
                for col, day_number in enumerate(week):
                    if day_number:
                        ttk.Button(
                            calendar_grid, text=str(day_number), width=4,
                            command=lambda day_value=day_number:
                                choose_day(target_year, target_month, day_value)
                        ).grid(row=row, column=col, padx=1, pady=1)

        def choose_day(target_year, target_month, day_number):
            variable.set(
                date(target_year, target_month, day_number).strftime("%Y-%m-%d")
            )
            popup.destroy()

        def shift_month(offset):
            nonlocal year, month
            month += offset
            if month < 1:
                year -= 1
                month = 12
            elif month > 12:
                year += 1
                month = 1
            draw_month(year, month)

        draw_month(year, month)
        popup.bind("<Escape>", lambda _event: popup.destroy())
        popup.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - popup.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - popup.winfo_reqheight()) // 2
        popup.geometry("+{}+{}".format(x, y))

    @staticmethod
    def _make_tree(parent, columns):
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)
        names = [column[0] for column in columns]
        tree = ttk.Treeview(container, columns=names, show="headings", selectmode="browse")
        y_scroll = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        x_scroll = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        for name, heading, width in columns:
            tree.heading(name, text=heading)
            tree.column(name, width=width, minwidth=60, anchor="w")
        tree.tag_configure("evenrow", background="#FFFFFF")
        tree.tag_configure("oddrow", background="#F7F9FC")
        return tree

    def _load_lookups(self):
        self.labs = self.db.laboratories()
        self.categories = self.db.categories()
        self.suppliers = self.db.suppliers()
        self.assets_lookup = self.db.assets_for_dropdown()
        if hasattr(self, "report_lab_combo"):
            self.report_lab_combo["values"] = ["All labs"] + [
                row["lab_name"] for row in self.labs
            ]
            self.report_category_combo["values"] = ["All categories"] + [
                row["category_name"] for row in self.categories
            ]

        self.lab_ids = {
            "{} - {}".format(row["lab_id"], row["lab_name"]): row["lab_id"]
            for row in self.labs
        }
        self.category_ids = {
            "{} - {}".format(row["category_id"], row["category_name"]): row["category_id"]
            for row in self.categories
        }
        self.supplier_ids = {
            "{} - {}".format(row["supplier_id"], row["supplier_name"]): row["supplier_id"]
            for row in self.suppliers
        }
        self.asset_ids = {
            "{} - {} ({})".format(row["asset_id"], row["asset_tag"], row["name"]):
                row["asset_id"]
            for row in self.assets_lookup
        }

        self.asset_widgets["lab"]["values"] = list(self.lab_ids)
        self.asset_widgets["category"]["values"] = list(self.category_ids)
        self.asset_widgets["supplier"]["values"] = [""] + list(self.supplier_ids)
        self.issue_asset_combo["values"] = list(self.asset_ids)
        self.maintenance_asset_combo["values"] = list(self.asset_ids)
        if hasattr(self, "maintenance_asset_filter_combo"):
            self.maintenance_asset_filter_combo["values"] = (
                ["All assets"] + list(self.asset_ids)
            )

    @staticmethod
    def _replace_tree(tree, rows, columns, formatter=None):
        tree.delete(*tree.get_children())
        for index, row in enumerate(rows):
            values = []
            for column in columns:
                value = row.get(column)
                if formatter:
                    value = formatter(column, value)
                values.append("" if value is None else value)
            row_tag = "evenrow" if index % 2 == 0 else "oddrow"
            tree.insert("", "end", values=values, tags=(row_tag,))

    @staticmethod
    def _format_report_value(column, value):
        if column == "total_purchase_cost":
            return "{:,.2f}".format(value or 0)
        return display_date(value) if column in ("warranty_expiry", "date_reported") else value

    @staticmethod
    def _format_asset_value(column, value):
        if column == "purchase_cost" and value is not None:
            return "{:,.2f}".format(value)
        if column in ("date_acquired", "warranty_expiry"):
            return display_date(value)
        return value

    @staticmethod
    def _format_issue_value(column, value):
        return display_date(value) if column == "date_reported" else value

    @staticmethod
    def _format_maintenance_value(column, value):
        if column == "cost" and value is not None:
            return "{:,.2f}".format(value)
        if column == "date_done":
            return display_date(value)
        return value

    def _bind_detail_popup(self, tree, title, detail_loader=None):
        tree.bind(
            "<Double-1>",
            lambda event, target=tree, window_title=title, loader=detail_loader:
                self._show_detail_popup(event, target, window_title, loader),
        )

    def _get_asset_details(self, selected):
        record = self.db.asset(int(selected["asset_id"]))
        if record is None:
            raise ValueError("This asset is no longer available.")
        record["category"] = self._label_for_id(
            self.category_ids, record.pop("category_id")
        )
        record["laboratory"] = self._label_for_id(
            self.lab_ids, record.pop("lab_id")
        )
        supplier_id = record.pop("supplier_id")
        record["supplier"] = (
            self._label_for_id(self.supplier_ids, supplier_id)
            if supplier_id is not None else None
        )
        return record

    def _get_issue_details(self, selected):
        issue_id = int(selected["issue_id"])
        record = next(
            (row for row in self.db.issues() if row["issue_id"] == issue_id),
            None,
        )
        if record is None:
            raise ValueError("This issue report is no longer available.")
        record.pop("asset_id", None)
        return record

    def _get_maintenance_details(self, selected):
        log_id = int(selected["log_id"])
        record = next(
            (row for row in self.db.maintenance_logs()
             if row["log_id"] == log_id),
            None,
        )
        if record is None:
            raise ValueError("This maintenance log is no longer available.")
        record.pop("asset_id", None)
        return record

    def _show_detail_popup(self, event, tree, title, detail_loader=None):
        item_id = tree.identify_row(event.y)
        if not item_id:
            return
        tree.selection_set(item_id)
        columns = tree["columns"]
        selected = dict(zip(columns, tree.item(item_id, "values")))
        try:
            details = detail_loader(selected) if detail_loader else selected
        except Exception as error:
            self._show_error(error)
            return
        if not details:
            return

        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.transient(self)
        dialog.resizable(False, False)
        content = ttk.Frame(dialog, padding=18)
        content.pack(fill="both", expand=True)
        ttk.Label(
            content, text="Record details", font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(0, 10))

        label_overrides = {
            "asset_id": "Asset ID",
            "issue_id": "Issue ID",
            "log_id": "Log ID",
            "asset_tag": "Asset Tag",
            "purchase_cost": "Purchase Cost",
            "date_acquired": "Date Acquired",
            "warranty_expiry": "Warranty Expiry",
            "condition_status": "Condition",
            "date_reported": "Date Reported",
            "reported_by": "Reported By",
            "date_done": "Date Done",
            "performed_by": "Performed By",
            "maintenance_type": "Maintenance Type",
        }
        for key, value in details.items():
            row = ttk.Frame(content)
            row.pack(fill="x", pady=3)
            label = label_overrides.get(key, key.replace("_", " ").title())
            shown_value = "Not provided" if value is None or value == "" else str(value)
            ttk.Label(
                row, text=label, width=20, style="DetailKey.TLabel"
            ).pack(side="left", anchor="nw")
            ttk.Label(
                row, text=shown_value, wraplength=410, justify="left"
            ).pack(side="left", fill="x", expand=True, anchor="w")

        ttk.Separator(content).pack(fill="x", pady=(12, 8))
        ttk.Button(content, text="Close", command=dialog.destroy).pack(
            anchor="e"
        )
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.update_idletasks()
        width = min(max(dialog.winfo_reqwidth(), 440), 560)
        height = min(dialog.winfo_reqheight(), 720)
        x = self.winfo_rootx() + (self.winfo_width() - width) // 2
        y = self.winfo_rooty() + (self.winfo_height() - height) // 2
        dialog.geometry("{}x{}+{}+{}".format(width, height, x, y))
        dialog.grab_set()

    def refresh_all(self, show_success=True):
        try:
            self._load_lookups()
            self._refresh_lookup_tables()
            self._refresh_maintenance_issue_choices()
            self.refresh_dashboard(show_error=False)
            self.refresh_assets(show_error=False)
            self.refresh_issues(show_error=False)
            self.refresh_maintenance(show_error=False)
            self.status_text.set("Data refreshed")
            if show_success:
                messagebox.showinfo("LabTrack", "All views have been refreshed.")
        except Exception as error:
            self._show_error(error)

    def refresh_dashboard(self, show_error=True):
        try:
            days = int(self.warranty_days.get())
            if days < 0:
                raise ValueError("Warranty window cannot be negative.")
            summary = self.db.dashboard_summary()
            if summary:
                for key, variable in self.metric_vars.items():
                    variable.set(str(summary.get(key, 0)))
            self.report_rows = self.db.reports(days)
            self._apply_report_filters()
            self.status_text.set("Reports refreshed")
        except Exception as error:
            if show_error:
                self._show_error(error)
            else:
                raise

    def _apply_report_filters(self, *_args):
        if not self.report_rows:
            return
        lab_filter = self.report_lab_filter.get()
        category_filter = self.report_category_filter.get()

        def matches(row):
            return (
                (lab_filter == "All labs" or row.get("lab_name") == lab_filter)
                and (
                    category_filter == "All categories"
                    or row.get("category_name") == category_filter
                )
            )

        inventory = [row for row in self.report_rows["inventory"] if matches(row)]
        warranties = [row for row in self.report_rows["warranties"] if matches(row)]
        tickets = [row for row in self.report_rows["tickets"] if matches(row)]
        self._replace_tree(
            self.inventory_tree, inventory,
            ("lab_name", "category_name", "asset_count", "total_purchase_cost"),
            self._format_report_value
        )
        self._replace_tree(
            self.warranty_tree, warranties,
            ("asset_tag", "name", "lab_name", "category_name",
             "warranty_expiry", "days_remaining"),
            self._format_report_value
        )
        self._replace_tree(
            self.tickets_tree, tickets,
            ("issue_id", "date_reported", "status", "reported_by", "asset_tag",
             "asset_name", "lab_name", "category_name"),
            self._format_report_value
        )

    def refresh_assets(self, show_error=True):
        try:
            self.asset_rows = self.db.assets()
            self._apply_asset_filters()
            self.status_text.set("Assets refreshed")
        except Exception as error:
            if show_error:
                self._show_error(error)
            else:
                raise

    def refresh_issues(self, show_error=True):
        try:
            self.issue_rows = self.db.issues()
            self._apply_issue_filters()
            self.status_text.set("Issue reports refreshed")
        except Exception as error:
            if show_error:
                self._show_error(error)
            else:
                raise

    def refresh_maintenance(self, show_error=True):
        try:
            self.maintenance_rows = self.db.maintenance_logs()
            self._apply_maintenance_filters()
            self.status_text.set("Maintenance logs refreshed")
        except Exception as error:
            if show_error:
                self._show_error(error)
            else:
                raise

    def _apply_maintenance_filters(self, *_args):
        if not hasattr(self, "maintenance_tree"):
            return
        try:
            date_from = validate_date(
                self.maintenance_date_from.get(), "From date"
            )
            date_to = validate_date(self.maintenance_date_to.get(), "To date")
            if date_from and date_to and date_from > date_to:
                raise ValueError("From date must be on or before To date.")
        except ValueError as error:
            self.status_text.set(str(error))
            return

        selected_type = self.maintenance_type_filter.get()
        selected_asset = self.maintenance_asset_filter.get()
        asset_id = self.asset_ids.get(selected_asset) if selected_asset != "All assets" else None
        rows = []
        for row in self.maintenance_rows:
            if selected_type != "All types" and row["maintenance_type"] != selected_type:
                continue
            if asset_id is not None and row["asset_id"] != asset_id:
                continue
            done = row["date_done"]
            if date_from and done < date_from:
                continue
            if date_to and done > date_to:
                continue
            rows.append(row)
        self._replace_tree(
            self.maintenance_tree, rows,
            ("log_id", "date_done", "asset_tag", "asset_name", "issue_id",
             "performed_by", "maintenance_type", "cost", "description"),
            self._format_maintenance_value
        )
        self.maintenance_result_text.set(
            "{} of {} logs".format(len(rows), len(self.maintenance_rows))
        )

    def _clear_maintenance_filters(self):
        self.maintenance_type_filter.set("All types")
        self.maintenance_asset_filter.set("All assets")
        self.maintenance_date_from.set("")
        self.maintenance_date_to.set("")

    def _apply_asset_filters(self, *_args):
        if not hasattr(self, "assets_tree"):
            return
        query = self.asset_applied_search.casefold()
        selected_status = self.asset_status_var.get()
        searchable = (
            "asset_tag", "name", "brand", "model", "serial_no",
            "category_name", "lab_name", "supplier_name",
        )
        rows = [
            row for row in self.asset_rows
            if (selected_status == "All statuses" or row["status"] == selected_status)
            and (
                not query or any(
                    query in str(row.get(field) or "").casefold()
                    for field in searchable
                )
            )
        ]
        self._replace_tree(
            self.assets_tree, rows,
            ("asset_id", "asset_tag", "name", "brand", "model", "serial_no",
             "category_name", "lab_name", "supplier_name", "purchase_cost",
             "date_acquired", "warranty_expiry", "condition_status", "status"),
            self._format_asset_value
        )
        self.asset_result_text.set(
            "{} of {} assets".format(len(rows), len(self.asset_rows))
        )

    def _apply_asset_search(self, _event=None):
        self.asset_applied_search = self.asset_search_var.get().strip()
        self._apply_asset_filters()
        return "break"

    def _clear_asset_search(self):
        self.asset_search_var.set("")
        self.asset_applied_search = ""
        self.asset_status_var.set("All statuses")
        self._apply_asset_filters()

    def _apply_issue_filters(self, *_args):
        if not hasattr(self, "issues_tree"):
            return
        query = self.issue_applied_search.casefold()
        selected_status = self.issue_status_filter_var.get()
        searchable = (
            "reported_by", "description", "asset_tag", "asset_name", "lab_name"
        )
        rows = [
            row for row in self.issue_rows
            if (
                selected_status == "All statuses"
                or row["status"] == selected_status
            )
            and (
                not query or any(
                    query in str(row.get(field) or "").casefold()
                    for field in searchable
                )
            )
        ]
        self._replace_tree(
            self.issues_tree, rows,
            ("issue_id", "date_reported", "status", "reported_by", "asset_tag",
             "asset_name", "lab_name", "description"),
            self._format_issue_value
        )
        self.issue_result_text.set(
            "{} of {} reports".format(len(rows), len(self.issue_rows))
        )

    def _apply_issue_search(self, _event=None):
        self.issue_applied_search = self.issue_search_var.get().strip()
        self._apply_issue_filters()
        return "break"

    def _clear_issue_search(self):
        self.issue_search_var.set("")
        self.issue_applied_search = ""
        self.issue_status_filter_var.set("All statuses")
        self._apply_issue_filters()

    def _export_current_report(self):
        report_index = self.report_tabs.index(self.report_tabs.select())
        exports = (
            (self.inventory_tree, "inventory_by_laboratory.csv"),
            (self.warranty_tree, "expiring_warranties.csv"),
            (self.tickets_tree, "open_repair_tickets.csv"),
        )
        tree, filename = exports[report_index]
        self._export_tree(tree, filename)

    def _export_tree(self, tree, filename):
        path = filedialog.asksaveasfilename(
            title="Export table to CSV",
            defaultextension=".csv",
            initialfile=filename,
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not path:
            return
        columns = tree["columns"]
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                writer = csv.writer(output)
                writer.writerow([
                    tree.heading(column, "text") for column in columns
                ])
                for item in tree.get_children():
                    writer.writerow(tree.item(item, "values"))
            messagebox.showinfo("Export complete", "Saved CSV to:\n{}".format(path))
        except OSError as error:
            messagebox.showerror("Export failed", str(error))

    def _refresh_lookup_tables(self):
        for kind, spec in self.lookup_specs.items():
            rows = self.db.lookup_records(kind)
            columns = (spec["primary_key"],) + tuple(
                field[0] for field in spec["fields"]
            )
            self._replace_tree(self.lookup_trees[kind], rows, columns)

    def _load_selected_lookup(self, kind):
        tree = self.lookup_trees[kind]
        selection = tree.selection()
        if not selection:
            return
        values = tree.item(selection[0], "values")
        spec = self.lookup_specs[kind]
        self.lookup_selected_ids[kind] = int(values[0])
        for index, field in enumerate(spec["fields"], start=1):
            self.lookup_form_vars[kind][field[0]].set(
                "" if values[index] is None else values[index]
            )

    def _lookup_values(self, kind):
        values = []
        for field, label, max_length, required, choices in self.lookup_specs[kind]["fields"]:
            value = self.lookup_form_vars[kind][field].get()
            if choices:
                value = value.strip()
                if value not in choices:
                    raise ValueError("Select a valid {}.".format(label.rstrip(" *").lower()))
                values.append(value)
            else:
                values.append(validate_text(value, label.rstrip(" *"), max_length, required))
        return tuple(values)

    def add_lookup_record(self, kind):
        try:
            self.db.insert_lookup(kind, self._lookup_values(kind))
            self._after_lookup_change(kind, "{} added.".format(
                self.lookup_specs[kind]["title"].rstrip("s")
            ))
        except Exception as error:
            self._show_error(error)

    def update_lookup_record(self, kind):
        record_id = self.lookup_selected_ids[kind]
        if record_id is None:
            messagebox.showwarning(
                "Select a record", "Select a row to update first."
            )
            return
        try:
            self.db.update_lookup(kind, self._lookup_values(kind), record_id)
            self._after_lookup_change(kind, "{} updated.".format(
                self.lookup_specs[kind]["title"].rstrip("s")
            ))
        except Exception as error:
            self._show_error(error)

    def delete_lookup_record(self, kind):
        record_id = self.lookup_selected_ids[kind]
        if record_id is None:
            messagebox.showwarning(
                "Select a record", "Select a row to delete first."
            )
            return
        title = self.lookup_specs[kind]["title"].rstrip("s")
        if not messagebox.askyesno(
            "Confirm delete", "Delete this {}?".format(title.lower())
        ):
            return
        try:
            self.db.delete_lookup(kind, record_id)
            self._after_lookup_change(kind, "{} deleted.".format(title))
        except Exception as error:
            self._show_error(error)

    def _after_lookup_change(self, kind, message):
        self.refresh_all(show_success=False)
        self.clear_lookup_form(kind)
        messagebox.showinfo("Reference data", message)

    def clear_lookup_form(self, kind):
        self.lookup_selected_ids[kind] = None
        for variable in self.lookup_form_vars[kind].values():
            variable.set("")
        for item in self.lookup_trees[kind].selection():
            self.lookup_trees[kind].selection_remove(item)

    def _selected_lookup_id(self, mapping, value, label):
        try:
            return mapping[value]
        except KeyError:
            raise ValueError("Select a valid {} from the dropdown.".format(label))

    def _asset_values(self):
        values = {key: var.get().strip() for key, var in self.asset_vars.items()}
        asset_tag = validate_text(values["asset_tag"], "Asset tag", 30, True)
        name = validate_text(values["name"], "Name", 100, True)
        category_id = self._selected_lookup_id(
            self.category_ids, values["category"], "category"
        )
        lab_id = self._selected_lookup_id(self.lab_ids, values["lab"], "laboratory")
        supplier_id = (
            self.supplier_ids.get(values["supplier"])
            if values["supplier"] else None
        )
        if values["supplier"] and supplier_id is None:
            raise ValueError("Select a valid supplier from the dropdown.")

        purchase_cost = validate_cost(values["purchase_cost"], "Purchase cost")
        condition = values["condition_status"]
        status = values["status"]
        if condition not in ASSET_CONDITIONS:
            raise ValueError("Select a valid condition.")
        if status not in ASSET_STATUSES:
            raise ValueError("Select a valid asset status.")

        date_acquired = validate_date(values["date_acquired"], "Date acquired")
        warranty_expiry = validate_date(values["warranty_expiry"], "Warranty expiry")
        if (
            date_acquired is not None
            and warranty_expiry is not None
            and warranty_expiry < date_acquired
        ):
            raise ValueError("Warranty expiry cannot be before the acquisition date.")

        return (
            asset_tag, name,
            validate_text(values["brand"], "Brand", 50),
            validate_text(values["model"], "Model", 50),
            validate_text(values["serial_no"], "Serial number", 60),
            category_id, lab_id, supplier_id, purchase_cost,
            date_acquired, warranty_expiry,
            condition, status,
        )

    def add_asset(self):
        try:
            self.db.insert_asset(self._asset_values())
            self._after_asset_change("Asset added successfully.")
        except Exception as error:
            self._show_error(error)

    def update_asset(self):
        if self.selected_asset_id is None:
            messagebox.showwarning("Select an asset", "Select an asset row to update.")
            return
        try:
            self.db.update_asset(self._asset_values(), self.selected_asset_id)
            self._after_asset_change("Asset updated successfully.")
        except Exception as error:
            self._show_error(error)

    def delete_asset(self):
        if self.selected_asset_id is None:
            messagebox.showwarning("Select an asset", "Select an asset row to delete.")
            return
        if not messagebox.askyesno(
            "Confirm delete", "Delete the selected asset? This cannot be undone."
        ):
            return
        try:
            self.db.delete_asset(self.selected_asset_id)
            self.selected_asset_id = None
            self.refresh_all(show_success=False)
            self.clear_asset_form()
            messagebox.showinfo("LabTrack", "Asset deleted successfully.")
        except Exception as error:
            self._show_error(error)

    def _after_asset_change(self, message):
        self.refresh_all(show_success=False)
        self.clear_asset_form()
        messagebox.showinfo("LabTrack", message)

    def _load_selected_asset(self, _event=None):
        selection = self.assets_tree.selection()
        if not selection:
            return
        asset_id = int(self.assets_tree.item(selection[0], "values")[0])
        try:
            row = self.db.asset(asset_id)
            if row is None:
                return
            self.selected_asset_id = asset_id
            for key in ("asset_tag", "name", "brand", "model", "serial_no",
                        "purchase_cost", "condition_status", "status"):
                value = row.get(key)
                self.asset_vars[key].set("" if value is None else str(value))
            self.asset_vars["category"].set(
                self._label_for_id(self.category_ids, row["category_id"])
            )
            self.asset_vars["lab"].set(self._label_for_id(self.lab_ids, row["lab_id"]))
            self.asset_vars["supplier"].set(
                "" if row["supplier_id"] is None else
                self._label_for_id(self.supplier_ids, row["supplier_id"])
            )
            self.asset_vars["date_acquired"].set(display_date(row["date_acquired"]))
            self.asset_vars["warranty_expiry"].set(display_date(row["warranty_expiry"]))
        except Exception as error:
            self._show_error(error)

    @staticmethod
    def _label_for_id(mapping, value):
        for label, item_id in mapping.items():
            if item_id == value:
                return label
        return ""

    def clear_asset_form(self):
        self.selected_asset_id = None
        for variable in self.asset_vars.values():
            variable.set("")
        self.asset_vars["condition_status"].set("Good")
        self.asset_vars["status"].set("Active")
        for item in self.assets_tree.selection():
            self.assets_tree.selection_remove(item)

    def _issue_asset_id(self):
        return self._selected_lookup_id(
            self.asset_ids, self.issue_asset_var.get(), "asset"
        )

    def add_issue(self):
        try:
            asset_id = self._issue_asset_id()
            reporter = validate_text(
                self.issue_reporter_var.get(), "Reported by", 100, True
            )
            description = validate_text(
                self.issue_description_var.get(), "Issue description", 300, True
            )
            self.db.insert_issue((asset_id, reporter, description, "Open"))
            self.refresh_all(show_success=False)
            self.clear_issue_form()
            messagebox.showinfo("LabTrack", "Issue report logged successfully.")
        except Exception as error:
            self._show_error(error)

    def update_issue_status(self):
        if self.selected_issue_id is None:
            messagebox.showwarning(
                "Select an issue", "Select an issue report row to update its status."
            )
            return
        status = self.issue_status_var.get()
        if status not in ISSUE_STATUSES:
            messagebox.showerror("Invalid status", "Select a valid issue status.")
            return
        try:
            self.db.update_issue_status(status, self.selected_issue_id)
            self.refresh_all(show_success=False)
            messagebox.showinfo("LabTrack", "Issue status updated successfully.")
        except Exception as error:
            self._show_error(error)

    def update_issue_details(self):
        if self.selected_issue_id is None:
            messagebox.showwarning(
                "Select an issue", "Select an issue report row to edit its details."
            )
            return
        try:
            reporter = validate_text(
                self.issue_reporter_var.get(), "Reported by", 100, True
            )
            description = validate_text(
                self.issue_description_var.get(), "Issue description", 300, True
            )
            self.db.update_issue_details(
                reporter, description, self.selected_issue_id
            )
            self.refresh_all(show_success=False)
            messagebox.showinfo("LabTrack", "Issue report details updated.")
        except Exception as error:
            self._show_error(error)

    def _load_selected_issue(self, _event=None):
        selection = self.issues_tree.selection()
        if not selection:
            return
        try:
            values = self.issues_tree.item(selection[0], "values")
            self.selected_issue_id = int(values[0])
            self.issue_status_var.set(values[2])
            row = next((item for item in self.db.issues()
                        if item["issue_id"] == self.selected_issue_id), None)
            if row:
                self.issue_asset_var.set(
                    self._label_for_id(self.asset_ids, row["asset_id"])
                )
                self.issue_reporter_var.set(row["reported_by"])
                self.issue_description_var.set(row["description"])
        except Exception as error:
            self._show_error(error)

    def clear_issue_form(self):
        self.selected_issue_id = None
        self.issue_asset_var.set("")
        self.issue_reporter_var.set("")
        self.issue_description_var.set("")
        self.issue_status_var.set("Open")
        for item in self.issues_tree.selection():
            self.issues_tree.selection_remove(item)

    def _maintenance_asset_changed(self, _event=None):
        self._refresh_maintenance_issue_choices()

    def _refresh_maintenance_issue_choices(self):
        try:
            asset_id = self.asset_ids.get(self.maintenance_asset_var.get())
            self.issue_ids = {}
            if asset_id is None:
                self.maintenance_issue_combo["values"] = [""]
                self.maintenance_issue_var.set("")
                return
            issues = self.db.issues_for_asset(asset_id)
            self.issue_ids = {
                "{} - {} ({})".format(
                    row["issue_id"], row["date_reported"], row["description"][:65]
                ): row["issue_id"]
                for row in issues
            }
            self.maintenance_issue_combo["values"] = [""] + list(self.issue_ids)
            if self.maintenance_issue_var.get() not in self.issue_ids:
                self.maintenance_issue_var.set("")
        except Exception as error:
            self._show_error(error)

    def add_maintenance(self):
        try:
            asset_id = self._selected_lookup_id(
                self.asset_ids, self.maintenance_asset_var.get(), "asset"
            )
            issue_label = self.maintenance_issue_var.get()
            issue_id = self.issue_ids.get(issue_label) if issue_label else None
            if issue_label and issue_id is None:
                raise ValueError("Select a valid issue for the selected asset.")
            performer = validate_text(
                self.maintenance_performer_var.get(), "Performed by", 100, True
            )
            maintenance_type = self.maintenance_type_var.get()
            if maintenance_type not in MAINTENANCE_TYPES:
                raise ValueError("Select a valid maintenance type.")
            cost = validate_cost(
                self.maintenance_cost_var.get(), "Maintenance cost",
                blank_as_zero=True
            )
            date_done = validate_date(
                self.maintenance_date_var.get(), "Date done", required=True
            )
            self.db.insert_maintenance_log(
                (
                    asset_id, issue_id, performer, maintenance_type,
                    validate_text(
                        self.maintenance_description_var.get(), "Description", 300
                    ),
                    cost, date_done,
                )
            )
            self.refresh_all(show_success=False)
            self.maintenance_issue_var.set("")
            self.maintenance_performer_var.set("")
            self.maintenance_description_var.set("")
            self.maintenance_cost_var.set("0")
            self.maintenance_date_var.set(datetime.today().strftime("%Y-%m-%d"))
            messagebox.showinfo("LabTrack", "Maintenance log added successfully.")
        except Exception as error:
            self._show_error(error)

    def _show_error(self, error):
        if isinstance(error, ValueError):
            messagebox.showerror("Check the entered information", str(error))
            return
        if isinstance(error, mysql.connector.Error):
            error_number = getattr(error, "errno", None)
            details = str(error)
            if error_number == 1062:
                if "asset_tag" in details:
                    message = "That asset tag is already in use. Enter a unique asset tag."
                elif "serial_no" in details:
                    message = "That serial number is already in use. Enter a unique serial number."
                else:
                    message = "A value that must be unique already exists. Check the entered data."
            elif error_number == 1451:
                message = (
                    "This record is referenced by other records and cannot be deleted. "
                    "Remove or reassign the dependent records first."
                )
            elif error_number == 1452:
                message = "A selected laboratory, category, supplier, asset, or issue no longer exists."
            elif error_number == 1045:
                message = (
                    "MySQL rejected the LabTrack app login. Check that the "
                    "labtrack_app account exists, has access to the labtrack "
                    "database, and matches LABTRACK_DB_PASSWORD."
                )
            elif error_number == 1049:
                message = (
                    "MySQL could not find the labtrack database. Run schema.sql "
                    "in MySQL Workbench to create the database and tables."
                )
            elif error_number == 2003:
                message = (
                    "Could not reach MySQL at the configured host and port. "
                    "Confirm the MySQL80 service is running and DB_CONFIG in "
                    "database.py uses the same host and port as Workbench."
                )
            else:
                message = "MySQL error: {}".format(details)
        else:
            message = str(error)
        messagebox.showerror("LabTrack error", message)


if __name__ == "__main__":
    application = LabTrackApp()
    if not application.startup_cancelled:
        application.mainloop()
