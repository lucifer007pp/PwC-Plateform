from __future__ import annotations

import csv
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from app.database import init_db, reset_db
from app.exceptions import PwcPlatformError
from app.services import (
    billing_service,
    client_service,
    consultant_service,
    engagement_service,
    reporting_service,
    risk_analytics,
)


# ============================================================
# COLORS / UI SETTINGS
# ============================================================

BG = "#f4f6f8"
SIDEBAR = "#2f3b52"
SIDEBAR_ACTIVE = "#465775"
CARD = "#ffffff"
TEXT = "#1f2937"
MUTED = "#6b7280"
BORDER = "#d9dee5"
ACCENT = "#7a0019"
SUCCESS = "#2e7d32"
DANGER = "#c62828"


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_float(value: str, field_name: str) -> float:
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{field_name} must be a valid number.")


def safe_int(value: str, field_name: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"{field_name} must be a valid integer.")


def validate_date(value: str, field_name: str) -> None:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(
            f"{field_name} must use YYYY-MM-DD format."
        )


# ============================================================
# MAIN APPLICATION
# ============================================================

class ProfessionalServicesGUI(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("PwC-Style Professional Services Platform")
        self.geometry("1250x750")
        self.minsize(1050, 650)
        self.configure(bg=BG)

        try:
            init_db()
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Unable to initialize database:\n\n{exc}"
            )

        self.current_page = None

        self.setup_styles()
        self.create_layout()
        self.show_dashboard()

    # ========================================================
    # STYLES
    # ========================================================

    def setup_styles(self):

        style = ttk.Style(self)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            background="white",
            foreground=TEXT,
            rowheight=30,
            fieldbackground="white",
            bordercolor=BORDER,
            borderwidth=1,
        )

        style.configure(
            "Treeview.Heading",
            background="#e9edf2",
            foreground=TEXT,
            font=("Segoe UI", 10, "bold"),
            padding=8,
        )

        style.map(
            "Treeview",
            background=[("selected", "#dce6f2")],
            foreground=[("selected", TEXT)],
        )

        style.configure(
            "TButton",
            font=("Segoe UI", 10),
            padding=(12, 7),
        )

        style.configure(
            "Accent.TButton",
            font=("Segoe UI", 10, "bold"),
            foreground="white",
            background=ACCENT,
            padding=(14, 8),
        )

        style.map(
            "Accent.TButton",
            background=[
                ("active", "#5f0014"),
                ("pressed", "#4d0010"),
            ]
        )

        style.configure(
            "TEntry",
            padding=7,
            font=("Segoe UI", 10),
        )

        style.configure(
            "TCombobox",
            padding=6,
            font=("Segoe UI", 10),
        )

    # ========================================================
    # MAIN LAYOUT
    # ========================================================

    def create_layout(self):

        self.sidebar = tk.Frame(
            self,
            bg=SIDEBAR,
            width=230
        )
        self.sidebar.pack(
            side="left",
            fill="y"
        )
        self.sidebar.pack_propagate(False)

        self.main = tk.Frame(
            self,
            bg=BG
        )
        self.main.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.create_sidebar()

        self.content = tk.Frame(
            self.main,
            bg=BG
        )
        self.content.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

    # ========================================================
    # SIDEBAR
    # ========================================================

    def create_sidebar(self):

        logo = tk.Label(
            self.sidebar,
            text="PwC PLATFORM",
            bg=SIDEBAR,
            fg="white",
            font=("Segoe UI", 18, "bold"),
            anchor="w",
            padx=22,
            pady=25,
        )
        logo.pack(fill="x")

        subtitle = tk.Label(
            self.sidebar,
            text="Professional Services",
            bg=SIDEBAR,
            fg="#cbd5e1",
            font=("Segoe UI", 9),
            anchor="w",
            padx=22,
        )
        subtitle.pack(fill="x", pady=(0, 20))

        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Clients", self.show_clients),
            ("Consultants", self.show_consultants),
            ("Engagements", self.show_engagements),
            ("Time Entries", self.show_time_entries),
            ("Invoices", self.show_invoices),
            ("Risk Assessment", self.show_risk),
            ("Reports", self.show_reports),
        ]

        self.sidebar_buttons = {}

        for text, command in buttons:

            button = tk.Button(
                self.sidebar,
                text=f"  {text}",
                command=command,
                bg=SIDEBAR,
                fg="white",
                activebackground=SIDEBAR_ACTIVE,
                activeforeground="white",
                relief="flat",
                bd=0,
                font=("Segoe UI", 10),
                anchor="w",
                padx=15,
                pady=10,
                cursor="hand2",
            )

            button.pack(
                fill="x",
                padx=10,
                pady=2
            )

            self.sidebar_buttons[text] = button

        separator = tk.Frame(
            self.sidebar,
            bg="#526078",
            height=1
        )
        separator.pack(
            fill="x",
            padx=15,
            pady=20
        )

        demo_button = tk.Button(
            self.sidebar,
            text="  Load Demo Data",
            command=self.load_demo_data,
            bg=SIDEBAR,
            fg="#fbbf24",
            activebackground=SIDEBAR_ACTIVE,
            activeforeground="#fbbf24",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            padx=15,
            pady=10,
            cursor="hand2",
        )

        demo_button.pack(
            fill="x",
            padx=10
        )

        exit_button = tk.Button(
            self.sidebar,
            text="  Exit",
            command=self.destroy,
            bg=SIDEBAR,
            fg="#fca5a5",
            activebackground=SIDEBAR_ACTIVE,
            activeforeground="white",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            anchor="w",
            padx=15,
            pady=10,
            cursor="hand2",
        )

        exit_button.pack(
            side="bottom",
            fill="x",
            padx=10,
            pady=20
        )

    # ========================================================
    # COMMON UI
    # ========================================================

    def clear_content(self):

        for widget in self.content.winfo_children():
            widget.destroy()

    def set_active_sidebar(self, name):

        for button_name, button in self.sidebar_buttons.items():

            if button_name == name:
                button.configure(bg=SIDEBAR_ACTIVE)
            else:
                button.configure(bg=SIDEBAR)

    def page_header(self, title, subtitle=""):

        frame = tk.Frame(
            self.content,
            bg=BG
        )
        frame.pack(
            fill="x",
            pady=(0, 20)
        )

        tk.Label(
            frame,
            text=title,
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 22, "bold"),
        ).pack(anchor="w")

        if subtitle:
            tk.Label(
                frame,
                text=subtitle,
                bg=BG,
                fg=MUTED,
                font=("Segoe UI", 10),
            ).pack(
                anchor="w",
                pady=(5, 0)
            )

    def create_card(self, parent, title, value):

        card = tk.Frame(
            parent,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1,
        )

        tk.Label(
            card,
            text=title,
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            padx=20,
            pady=(18, 5)
        )

        tk.Label(
            card,
            text=str(value),
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 24, "bold"),
        ).pack(
            anchor="w",
            padx=20,
            pady=(0, 18)
        )

        return card

    def create_tree(self, parent, columns, headings=None):

        container = tk.Frame(
            parent,
            bg=CARD
        )
        container.pack(
            fill="both",
            expand=True
        )

        if headings is None:
            headings = columns

        tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings"
        )

        for column, heading in zip(columns, headings):

            tree.heading(
                column,
                text=heading
            )

            tree.column(
                column,
                width=150,
                anchor="w"
            )

        scrollbar_y = ttk.Scrollbar(
            container,
            orient="vertical",
            command=tree.yview
        )

        scrollbar_x = ttk.Scrollbar(
            container,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )

        tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar_y.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        scrollbar_x.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        return tree

    def show_error(self, exc):

        if isinstance(exc, (ValueError, PwcPlatformError)):
            messagebox.showerror(
                "Operation Failed",
                str(exc)
            )
        else:
            messagebox.showerror(
                "Unexpected Error",
                f"An unexpected error occurred:\n\n{exc}"
            )

    # ========================================================
    # DASHBOARD
    # ========================================================

    def show_dashboard(self):

        self.current_page = "Dashboard"
        self.set_active_sidebar("Dashboard")
        self.clear_content()

        self.page_header(
            "Dashboard",
            "Professional Services Management Overview"
        )

        try:
            clients = client_service.list_clients()
            consultants = consultant_service.list_consultants()
            engagements = engagement_service.list_engagements()

            try:
                revenue = reporting_service.firm_revenue_summary()
            except Exception:
                revenue = {}

        except Exception as exc:
            self.show_error(exc)
            return

        cards = tk.Frame(
            self.content,
            bg=BG
        )
        cards.pack(
            fill="x",
            pady=(0, 20)
        )

        for i in range(4):
            cards.grid_columnconfigure(
                i,
                weight=1
            )

        revenue_value = revenue.get(
            "total_revenue",
            revenue.get("revenue", "N/A")
        )

        card_data = [
            ("Clients", len(clients)),
            ("Consultants", len(consultants)),
            ("Engagements", len(engagements)),
            ("Revenue", revenue_value),
        ]

        for i, (title, value) in enumerate(card_data):

            card = self.create_card(
                cards,
                title,
                value
            )

            card.grid(
                row=0,
                column=i,
                padx=6,
                sticky="nsew"
            )

        recent_frame = tk.Frame(
            self.content,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        recent_frame.pack(
            fill="both",
            expand=True
        )

        tk.Label(
            recent_frame,
            text="Engagement Overview",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(
            anchor="w",
            padx=20,
            pady=15
        )

        tree = self.create_tree(
            recent_frame,
            ("id", "title", "type", "status", "budget", "client"),
            ("ID", "Title", "Type", "Status", "Budget", "Client ID")
        )

        for e in engagements:

            tree.insert(
                "",
                "end",
                values=(
                    e.id,
                    e.title,
                    getattr(e.engagement_type, "value", e.engagement_type),
                    getattr(e.status, "value", e.status),
                    f"${e.budget}",
                    e.client_id,
                )
            )

    # ========================================================
    # CLIENTS
    # ========================================================

    def show_clients(self):

        self.current_page = "Clients"
        self.set_active_sidebar("Clients")
        self.clear_content()

        self.page_header(
            "Clients",
            "Manage client organizations"
        )

        toolbar = tk.Frame(
            self.content,
            bg=BG
        )
        toolbar.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Button(
            toolbar,
            text="Add Client",
            command=self.add_client_dialog,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        ttk.Button(
            toolbar,
            text="Refresh",
            command=self.show_clients
        ).pack(
            side="left",
            padx=8
        )

        frame = tk.Frame(
            self.content,
            bg=CARD
        )
        frame.pack(
            fill="both",
            expand=True
        )

        tree = self.create_tree(
            frame,
            ("id", "name", "industry", "email", "country"),
            ("ID", "Name", "Industry", "Contact Email", "Country")
        )

        try:
            clients = client_service.list_clients()

            for c in clients:

                tree.insert(
                    "",
                    "end",
                    values=(
                        c.id,
                        c.name,
                        c.industry,
                        c.contact_email,
                        c.country,
                    )
                )

        except Exception as exc:
            self.show_error(exc)

    def add_client_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Add Client")
        dialog.geometry("450x420")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(dialog, "Add New Client")

        fields = {}

        field_names = [
            "Client Name",
            "Industry",
            "Contact Email",
            "Country",
        ]

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        for i, field in enumerate(field_names):

            tk.Label(
                form,
                text=field,
                bg=BG,
                fg=TEXT,
                font=("Segoe UI", 10, "bold"),
            ).grid(
                row=i,
                column=0,
                sticky="w",
                pady=8
            )

            entry = ttk.Entry(form)
            entry.grid(
                row=i,
                column=1,
                sticky="ew",
                padx=(15, 0),
                pady=8
            )

            fields[field] = entry

        form.columnconfigure(
            1,
            weight=1
        )

        def save():

            try:

                name = fields["Client Name"].get().strip()
                industry = fields["Industry"].get().strip()
                email = fields["Contact Email"].get().strip()
                country = fields["Country"].get().strip() or "N/A"

                if not name:
                    raise ValueError("Client name is required.")

                if not industry:
                    raise ValueError("Industry is required.")

                if not email:
                    raise ValueError("Contact email is required.")

                client_service.create_client(
                    name,
                    industry,
                    email,
                    country
                )

                dialog.destroy()
                self.show_clients()

                messagebox.showinfo(
                    "Success",
                    "Client created successfully."
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            dialog,
            text="Create Client",
            command=save,
            style="Accent.TButton"
        ).pack(
            pady=20
        )

    # ========================================================
    # CONSULTANTS
    # ========================================================

    def show_consultants(self):

        self.current_page = "Consultants"
        self.set_active_sidebar("Consultants")
        self.clear_content()

        self.page_header(
            "Consultants",
            "Manage consultants and billing rates"
        )

        toolbar = tk.Frame(
            self.content,
            bg=BG
        )
        toolbar.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Button(
            toolbar,
            text="Add Consultant",
            command=self.add_consultant_dialog,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        ttk.Button(
            toolbar,
            text="Refresh",
            command=self.show_consultants
        ).pack(
            side="left",
            padx=8
        )

        frame = tk.Frame(
            self.content,
            bg=CARD
        )
        frame.pack(
            fill="both",
            expand=True
        )

        tree = self.create_tree(
            frame,
            ("id", "name", "role", "department", "rate", "email"),
            ("ID", "Name", "Role", "Department", "Hourly Rate", "Email")
        )

        try:
            consultants = consultant_service.list_consultants()

            for c in consultants:

                tree.insert(
                    "",
                    "end",
                    values=(
                        c.id,
                        c.name,
                        c.role,
                        c.department,
                        f"${c.hourly_rate}/hr",
                        c.email,
                    )
                )

        except Exception as exc:
            self.show_error(exc)

    def add_consultant_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Add Consultant")
        dialog.geometry("500x500")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(dialog, "Add New Consultant")

        fields = {}

        field_names = [
            "Name",
            "Role",
            "Department",
            "Hourly Rate",
            "Email",
        ]

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        for i, field in enumerate(field_names):

            tk.Label(
                form,
                text=field,
                bg=BG,
                fg=TEXT,
                font=("Segoe UI", 10, "bold"),
            ).grid(
                row=i,
                column=0,
                sticky="w",
                pady=8
            )

            entry = ttk.Entry(form)

            entry.grid(
                row=i,
                column=1,
                sticky="ew",
                padx=(15, 0),
                pady=8
            )

            fields[field] = entry

        form.columnconfigure(
            1,
            weight=1
        )

        def save():

            try:

                name = fields["Name"].get().strip()
                role = fields["Role"].get().strip()
                department = fields["Department"].get().strip()
                rate = safe_float(
                    fields["Hourly Rate"].get().strip(),
                    "Hourly rate"
                )
                email = fields["Email"].get().strip()

                if not name:
                    raise ValueError("Name is required.")

                if rate < 0:
                    raise ValueError("Hourly rate cannot be negative.")

                consultant_service.create_consultant(
                    name,
                    role,
                    department,
                    rate,
                    email
                )

                dialog.destroy()
                self.show_consultants()

                messagebox.showinfo(
                    "Success",
                    "Consultant created successfully."
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            dialog,
            text="Create Consultant",
            command=save,
            style="Accent.TButton"
        ).pack(
            pady=20
        )

    # ========================================================
    # ENGAGEMENTS
    # ========================================================

    def show_engagements(self):

        self.current_page = "Engagements"
        self.set_active_sidebar("Engagements")
        self.clear_content()

        self.page_header(
            "Engagements",
            "Manage client engagements"
        )

        toolbar = tk.Frame(
            self.content,
            bg=BG
        )
        toolbar.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Button(
            toolbar,
            text="Add Engagement",
            command=self.add_engagement_dialog,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        ttk.Button(
            toolbar,
            text="Refresh",
            command=self.show_engagements
        ).pack(
            side="left",
            padx=8
        )

        frame = tk.Frame(
            self.content,
            bg=CARD
        )
        frame.pack(
            fill="both",
            expand=True
        )

        tree = self.create_tree(
            frame,
            (
                "id",
                "title",
                "type",
                "status",
                "budget",
                "client",
                "lead"
            ),
            (
                "ID",
                "Title",
                "Type",
                "Status",
                "Budget",
                "Client ID",
                "Lead Consultant"
            )
        )

        try:
            engagements = engagement_service.list_engagements()

            for e in engagements:

                tree.insert(
                    "",
                    "end",
                    values=(
                        e.id,
                        e.title,
                        getattr(
                            e.engagement_type,
                            "value",
                            e.engagement_type
                        ),
                        getattr(
                            e.status,
                            "value",
                            e.status
                        ),
                        f"${e.budget}",
                        e.client_id,
                        getattr(
                            e,
                            "lead_consultant_id",
                            "N/A"
                        ),
                    )
                )

        except Exception as exc:
            self.show_error(exc)

    def add_engagement_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Add Engagement")
        dialog.geometry("550x650")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(dialog, "Add New Engagement")

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        fields = {}

        field_names = [
            "Client ID",
            "Title",
            "Type",
            "Start Date",
            "End Date",
            "Budget",
            "Lead Consultant ID",
        ]

        for i, field in enumerate(field_names):

            tk.Label(
                form,
                text=field,
                bg=BG,
                fg=TEXT,
                font=("Segoe UI", 10, "bold"),
            ).grid(
                row=i,
                column=0,
                sticky="w",
                pady=7
            )

            if field == "Type":

                widget = ttk.Combobox(
                    form,
                    values=[
                        "Audit",
                        "Tax",
                        "Advisory",
                        "Consulting",
                        "Risk Assurance",
                    ],
                    state="readonly"
                )

                widget.current(0)

            else:

                widget = ttk.Entry(form)

            widget.grid(
                row=i,
                column=1,
                sticky="ew",
                padx=(15, 0),
                pady=7
            )

            fields[field] = widget

        form.columnconfigure(
            1,
            weight=1
        )

        def save():

            try:

                client_id = safe_int(
                    fields["Client ID"].get().strip(),
                    "Client ID"
                )

                title = fields["Title"].get().strip()

                etype = fields["Type"].get().strip()

                start_date = fields["Start Date"].get().strip()

                end_date = fields["End Date"].get().strip()

                budget = safe_float(
                    fields["Budget"].get().strip(),
                    "Budget"
                )

                lead_raw = fields[
                    "Lead Consultant ID"
                ].get().strip()

                lead_id = (
                    safe_int(
                        lead_raw,
                        "Lead consultant ID"
                    )
                    if lead_raw
                    else None
                )

                if not title:
                    raise ValueError("Engagement title is required.")

                validate_date(
                    start_date,
                    "Start date"
                )

                if end_date:
                    validate_date(
                        end_date,
                        "End date"
                    )
                else:
                    end_date = None

                if budget < 0:
                    raise ValueError(
                        "Budget cannot be negative."
                    )

                engagement_service.create_engagement(
                    client_id,
                    title,
                    etype,
                    start_date,
                    budget,
                    end_date,
                    lead_id
                )

                dialog.destroy()
                self.show_engagements()

                messagebox.showinfo(
                    "Success",
                    "Engagement created successfully."
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            dialog,
            text="Create Engagement",
            command=save,
            style="Accent.TButton"
        ).pack(
            pady=20
        )

    # ========================================================
    # TIME ENTRIES
    # ========================================================

    def show_time_entries(self):

        self.current_page = "Time Entries"
        self.set_active_sidebar("Time Entries")
        self.clear_content()

        self.page_header(
            "Time Entries",
            "Record consultant working hours"
        )

        toolbar = tk.Frame(
            self.content,
            bg=BG
        )
        toolbar.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Button(
            toolbar,
            text="Log Time Entry",
            command=self.log_time_dialog,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        tk.Label(
            self.content,
            text=(
                "Time entries are stored through the existing "
                "billing service."
            ),
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10)
        ).pack(
            anchor="w",
            pady=20
        )

    def log_time_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Log Time Entry")
        dialog.geometry("500x520")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(
            dialog,
            "Log Consultant Time"
        )

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        fields = {}

        field_names = [
            "Engagement ID",
            "Consultant ID",
            "Work Date",
            "Hours",
            "Description",
        ]

        for i, field in enumerate(field_names):

            tk.Label(
                form,
                text=field,
                bg=BG,
                fg=TEXT,
                font=("Segoe UI", 10, "bold"),
            ).grid(
                row=i,
                column=0,
                sticky="w",
                pady=8
            )

            entry = ttk.Entry(form)

            entry.grid(
                row=i,
                column=1,
                sticky="ew",
                padx=(15, 0),
                pady=8
            )

            fields[field] = entry

        tk.Label(
            form,
            text="Billable",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 10, "bold"),
        ).grid(
            row=5,
            column=0,
            sticky="w",
            pady=8
        )

        billable_var = tk.BooleanVar(
            value=True
        )

        ttk.Checkbutton(
            form,
            text="Billable time",
            variable=billable_var
        ).grid(
            row=5,
            column=1,
            sticky="w",
            padx=(15, 0)
        )

        form.columnconfigure(
            1,
            weight=1
        )

        def save():

            try:

                engagement_id = safe_int(
                    fields["Engagement ID"].get().strip(),
                    "Engagement ID"
                )

                consultant_id = safe_int(
                    fields["Consultant ID"].get().strip(),
                    "Consultant ID"
                )

                work_date = fields[
                    "Work Date"
                ].get().strip()

                validate_date(
                    work_date,
                    "Work date"
                )

                hours = safe_float(
                    fields["Hours"].get().strip(),
                    "Hours"
                )

                if hours <= 0:
                    raise ValueError(
                        "Hours must be greater than zero."
                    )

                description = fields[
                    "Description"
                ].get().strip()

                te = billing_service.log_time(
                    engagement_id,
                    consultant_id,
                    work_date,
                    hours,
                    billable_var.get(),
                    description
                )

                dialog.destroy()

                messagebox.showinfo(
                    "Success",
                    f"Time entry #{te.id} created successfully."
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            dialog,
            text="Log Time",
            command=save,
            style="Accent.TButton"
        ).pack(
            pady=20
        )

    # ========================================================
    # INVOICES
    # ========================================================

    def show_invoices(self):

        self.current_page = "Invoices"
        self.set_active_sidebar("Invoices")
        self.clear_content()

        self.page_header(
            "Invoices",
            "Generate engagement invoices"
        )

        toolbar = tk.Frame(
            self.content,
            bg=BG
        )
        toolbar.pack(
            fill="x",
            pady=(0, 10)
        )

        ttk.Button(
            toolbar,
            text="Generate Invoice",
            command=self.generate_invoice_dialog,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        tk.Label(
            self.content,
            text=(
                "Generate an invoice using billable time "
                "recorded for an engagement."
            ),
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10)
        ).pack(
            anchor="w",
            pady=20
        )

    def generate_invoice_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Generate Invoice")
        dialog.geometry("450x280")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(
            dialog,
            "Generate Invoice"
        )

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=20
        )

        tk.Label(
            form,
            text="Engagement ID",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(
            anchor="w"
        )

        entry = ttk.Entry(form)
        entry.pack(
            fill="x",
            pady=10
        )

        def generate():

            try:

                engagement_id = safe_int(
                    entry.get().strip(),
                    "Engagement ID"
                )

                inv = billing_service.generate_invoice(
                    engagement_id
                )

                dialog.destroy()

                messagebox.showinfo(
                    "Invoice Generated",
                    (
                        f"Invoice #{inv.id} generated successfully.\n\n"
                        f"Amount: ${inv.amount}\n"
                        f"Due date: {inv.due_date}"
                    )
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            form,
            text="Generate Invoice",
            command=generate,
            style="Accent.TButton"
        ).pack(
            pady=15
        )

    # ========================================================
    # RISK ASSESSMENT
    # ========================================================

    def show_risk(self):

        self.current_page = "Risk Assessment"
        self.set_active_sidebar("Risk Assessment")
        self.clear_content()

        self.page_header(
            "Risk Assessment",
            "Assess engagement risk using the existing analytics service"
        )

        card = tk.Frame(
            self.content,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        card.pack(
            fill="x",
            padx=5,
            pady=10
        )

        tk.Label(
            card,
            text="Run New Risk Assessment",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold")
        ).pack(
            anchor="w",
            padx=25,
            pady=(20, 10)
        )

        ttk.Button(
            card,
            text="Run Assessment",
            command=self.risk_dialog,
            style="Accent.TButton"
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 20)
        )

    def risk_dialog(self):

        dialog = tk.Toplevel(self)
        dialog.title("Risk Assessment")
        dialog.geometry("500x350")
        dialog.configure(bg=BG)
        dialog.transient(self)
        dialog.grab_set()

        self.dialog_title(
            dialog,
            "Run Risk Assessment"
        )

        form = tk.Frame(
            dialog,
            bg=BG
        )
        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        tk.Label(
            form,
            text="Engagement ID",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(
            anchor="w"
        )

        engagement_entry = ttk.Entry(form)
        engagement_entry.pack(
            fill="x",
            pady=(5, 15)
        )

        tk.Label(
            form,
            text="Notes",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(
            anchor="w"
        )

        notes_entry = ttk.Entry(form)
        notes_entry.pack(
            fill="x",
            pady=(5, 20)
        )

        def assess():

            try:

                engagement_id = safe_int(
                    engagement_entry.get().strip(),
                    "Engagement ID"
                )

                notes = notes_entry.get().strip()

                ra = risk_analytics.assess_engagement_risk(
                    engagement_id,
                    notes
                )

                dialog.destroy()

                messagebox.showinfo(
                    "Risk Assessment Complete",
                    (
                        f"Assessment #{ra.id}\n\n"
                        f"Risk Score: {ra.risk_score}\n"
                        f"Risk Level: "
                        f"{getattr(ra.risk_level, 'value', ra.risk_level)}"
                    )
                )

            except Exception as exc:
                self.show_error(exc)

        ttk.Button(
            form,
            text="Run Assessment",
            command=assess,
            style="Accent.TButton"
        ).pack()

    # ========================================================
    # REPORTS
    # ========================================================

    def show_reports(self):

        self.current_page = "Reports"
        self.set_active_sidebar("Reports")
        self.clear_content()

        self.page_header(
            "Reports & Analytics",
            "Engagement and firm-level reporting"
        )

        buttons = tk.Frame(
            self.content,
            bg=BG
        )
        buttons.pack(
            fill="x",
            pady=(0, 15)
        )

        ttk.Button(
            buttons,
            text="Engagement Summary",
            command=self.show_engagement_report,
            style="Accent.TButton"
        ).pack(
            side="left"
        )

        ttk.Button(
            buttons,
            text="Firm Revenue Summary",
            command=self.show_revenue_report
        ).pack(
            side="left",
            padx=10
        )

        self.report_area = tk.Frame(
            self.content,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        self.report_area.pack(
            fill="both",
            expand=True
        )

        tk.Label(
            self.report_area,
            text="Select a report above.",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 11)
        ).pack(
            pady=50
        )

    def clear_report_area(self):

        for widget in self.report_area.winfo_children():
            widget.destroy()

    def show_engagement_report(self):

        self.clear_report_area()

        try:

            rows = reporting_service.engagement_summary_report()

        except Exception as exc:
            self.show_error(exc)
            return

        if not rows:

            tk.Label(
                self.report_area,
                text="No engagements to report on.",
                bg=CARD,
                fg=MUTED,
                font=("Segoe UI", 11)
            ).pack(
                pady=50
            )

            return

        top = tk.Frame(
            self.report_area,
            bg=CARD
        )
        top.pack(
            fill="x"
        )

        tk.Label(
            top,
            text="Engagement Summary",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 14, "bold")
        ).pack(
            side="left",
            padx=20,
            pady=15
        )

        ttk.Button(
            top,
            text="Export CSV",
            command=lambda: self.export_engagement_report(rows)
        ).pack(
            side="right",
            padx=20
        )

        tree = self.create_tree(
            self.report_area,
            (
                "id",
                "title",
                "client",
                "status",
                "budget",
                "spend",
                "remaining",
                "risk"
            ),
            (
                "ID",
                "Engagement",
                "Client",
                "Status",
                "Budget",
                "Billable Spend",
                "Remaining",
                "Risk"
            )
        )

        for r in rows:

            tree.insert(
                "",
                "end",
                values=(
                    r.get("engagement_id"),
                    r.get("title"),
                    r.get("client_name"),
                    r.get("status"),
                    f"${r.get('budget', 0)}",
                    f"${r.get('billable_spend', 0)}",
                    f"${r.get('remaining_budget', 0)}",
                    r.get("latest_risk_level"),
                )
            )

    def export_engagement_report(self, rows):

        try:

            path = reporting_service.export_report_to_csv(
                rows,
                "engagement_summary.csv"
            )

            messagebox.showinfo(
                "Export Complete",
                f"Report exported successfully:\n\n{path}"
            )

        except Exception as exc:
            self.show_error(exc)

    def show_revenue_report(self):

        self.clear_report_area()

        try:

            summary = reporting_service.firm_revenue_summary()

        except Exception as exc:
            self.show_error(exc)
            return

        tk.Label(
            self.report_area,
            text="Firm Revenue Summary",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 16, "bold")
        ).pack(
            anchor="w",
            padx=25,
            pady=(25, 15)
        )

        tree = self.create_tree(
            self.report_area,
            ("metric", "value"),
            ("Metric", "Value")
        )

        for key, value in summary.items():

            tree.insert(
                "",
                "end",
                values=(
                    key,
                    value
                )
            )

    # ========================================================
    # DEMO DATA
    # ========================================================

    def load_demo_data(self):

        confirm = messagebox.askyesno(
            "Load Demo Data",
            (
                "This will RESET the database and replace "
                "existing data with demo data.\n\n"
                "Continue?"
            )
        )

        if not confirm:
            return

        try:

            reset_db()

            acme = client_service.create_client(
                "Acme Manufacturing",
                "Manufacturing",
                "cfo@acme.com",
                "USA"
            )

            globex = client_service.create_client(
                "Globex Retail",
                "Retail",
                "finance@globex.com",
                "UK"
            )

            alice = consultant_service.create_consultant(
                "Alice Chen",
                "Manager",
                "Audit",
                150.0,
                "alice.chen@firm.com"
            )

            bob = consultant_service.create_consultant(
                "Bob Smith",
                "Senior Associate",
                "Advisory",
                110.0,
                "bob.smith@firm.com"
            )

            eng1 = engagement_service.create_engagement(
                acme.id,
                "FY2026 Statutory Audit",
                "Audit",
                "2026-01-05",
                50000,
                end_date="2026-04-30",
                lead_consultant_id=alice.id,
                status="In Progress",
            )

            eng2 = engagement_service.create_engagement(
                globex.id,
                "Digital Transformation Advisory",
                "Advisory",
                "2026-02-01",
                80000,
                end_date="2026-08-01",
                lead_consultant_id=bob.id,
                status="In Progress",
            )

            billing_service.log_time(
                eng1.id,
                alice.id,
                "2026-01-10",
                8,
                True,
                "Planning meeting"
            )

            billing_service.log_time(
                eng1.id,
                alice.id,
                "2026-01-15",
                6,
                True,
                "Fieldwork"
            )

            billing_service.log_time(
                eng2.id,
                bob.id,
                "2026-02-05",
                7,
                True,
                "Requirements gathering"
            )

            billing_service.generate_invoice(
                eng1.id
            )

            risk_analytics.assess_engagement_risk(
                eng1.id,
                "Initial planning-stage assessment"
            )

            risk_analytics.assess_engagement_risk(
                eng2.id,
                "Initial planning-stage assessment"
            )

            messagebox.showinfo(
                "Demo Data Loaded",
                (
                    "Demo data loaded successfully.\n\n"
                    "2 clients\n"
                    "2 consultants\n"
                    "2 engagements\n"
                    "3 time entries\n"
                    "1 invoice\n"
                    "2 risk assessments"
                )
            )

            self.show_dashboard()

        except Exception as exc:
            self.show_error(exc)

    # ========================================================
    # DIALOG HELPERS
    # ========================================================

    def dialog_title(self, parent, title):

        tk.Label(
            parent,
            text=title,
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 18, "bold")
        ).pack(
            anchor="w",
            padx=30,
            pady=(25, 10)
        )


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

def main():

    app = ProfessionalServicesGUI()
    app.mainloop()


if __name__ == "__main__":
    main()