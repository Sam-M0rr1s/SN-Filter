import customtkinter as ctk
from tkinter import ttk, simpledialog, messagebox, filedialog


from SN_filter import parse_scan
from device_type import get_warranty_info
from database import save_serial, get_all_rows
from export import export_batch, OUTPUT_DIR
from bulk_import import bulk_import
from Clipboard_export import copy_serials_to_clipboard


ctk.set_appearance_mode("system")  # "light", "dark", or "system"
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SN Filter for buyback")
        self.geometry("760x520")

        self.pending_serial = None  # holds serial that's waiting on manual make/model entry
        self.pending_warranty = {}  # preserves existing warranty fields while editing make/model only
        self.rows_by_serial = {}    # cache of the current batch's rows, keyed by serial, for pre-filling edits

        ctk.CTkInputDialog._text_label_font = ("Segoe UI", 16)
        ctk.CTkInputDialog._entry_font = ("Segoe UI", 16)

        dialog = ctk.CTkInputDialog(text="Enter buyback batch name:", title="Buyback batch")
        self.batch_name = dialog.get_input() or "default"

        self._build_widgets()
        self.refresh_table()

    def _build_widgets(self):
        # Top bar, current batch + change button
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=8)

        self.batch_label = ctk.CTkLabel(top, text=f"Batch: {self.batch_name}", font=("Segoe UI", 20, "bold"))
        self.batch_label.pack(side="left")

        ctk.CTkButton(top, text="Change batch", width=110, command=self.change_batch).pack(side="right")
        ctk.CTkButton(top, text="Copy serials to clipboard", width=180, command=self.copy_serials).pack(side="right", padx=(0, 6))

        # Scan and lookup row
        scan_frame = ctk.CTkFrame(self, fg_color="transparent")
        scan_frame.pack(fill="x", padx=10, pady=4)

        ctk.CTkLabel(scan_frame, text="Scan or enter serial:").pack(side="left")

        self.scan_entry = ctk.CTkEntry(scan_frame)
        self.scan_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.scan_entry.bind("<Return>", lambda event: self.lookup())
        self.scan_entry.focus()

        ctk.CTkButton(scan_frame, text="Lookup", width=90, command=self.lookup).pack(side="left")
        ctk.CTkButton(scan_frame, text="Import CSV", width=100, command=self.import_csv).pack(side="left", padx=(6, 0))
        ctk.CTkButton(scan_frame, text="Export batch", width=100, command=self.export).pack(side="left", padx=(6, 0))
        ctk.CTkButton(scan_frame, text="Edit selected", width=110, command=self.edit_selected).pack(side="left", padx=(6, 0))

        # Status banner
        self.status_label = ctk.CTkLabel(self, text="", anchor="w", padx=8, corner_radius=6, fg_color=("#e6e6e6", "#2b2b2b"))
        self.status_label.pack(fill="x", padx=10, pady=(0, 4))

        # Manual make/model fallback form (hidden until a lookup comes back empty)
        self.manual_frame = ctk.CTkFrame(self, border_width=1)

        self.manual_reason_label = ctk.CTkLabel(
            self.manual_frame,
            text="Enter the details manually:"
        )
        self.manual_reason_label.grid(row=0, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 2))

        ctk.CTkLabel(self.manual_frame, text="Make:").grid(row=1, column=0, sticky="e", padx=6)
        self.make_entry = ctk.CTkEntry(self.manual_frame)
        self.make_entry.grid(row=1, column=1, sticky="ew", padx=6, pady=2)

        ctk.CTkLabel(self.manual_frame, text="Model:").grid(row=2, column=0, sticky="e", padx=6)
        self.model_entry = ctk.CTkEntry(self.manual_frame)
        self.model_entry.grid(row=2, column=1, sticky="ew", padx=6, pady=2)

        ctk.CTkButton(self.manual_frame, text="Save device", command=self.save_manual).grid(
            row=3, column=0, columnspan=2, pady=6
        )
        self.manual_frame.columnconfigure(1, weight=1)
        # not packed here, only shown when a lookup fails, via manual_frame.pack(...)

        # Table of everything saved in this file
        # customtkinter has no themed Treeview, so this stays as ttk but gets
        # a dark-friendly style applied in _style_treeview() below.
        self._style_treeview()
        columns = ("serial_number", "make", "model", "warranty_status", "warranty_end_date", "days_remaining")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", style="Custom.Treeview")
        for col in columns:
            self.tree.heading(col, text=col.replace("_", " ").title())
            self.tree.column(col, width=120)
        self.tree.pack(fill="both", expand=True, padx=10, pady=8)
        self.tree.bind("<Double-1>", lambda event: self.edit_selected())

    def _style_treeview(self):
        # Roughly matches the Treeview colors to whichever CTk appearance
        # mode is active, since ttk widgets don't pick this up automatically.
        style = ttk.Style()
        style.theme_use("default")
        is_dark = ctk.get_appearance_mode() == "Dark"
        bg = "#2b2b2b" if is_dark else "#ffffff"
        fg = "#ffffff" if is_dark else "#000000"
        header_bg = "#3a3a3a" if is_dark else "#e5e5e5"
        style.configure("Custom.Treeview", background=bg, fieldbackground=bg, foreground=fg, rowheight=24, borderwidth=0)
        style.configure("Custom.Treeview.Heading", background=header_bg, foreground=fg, relief="flat")
        style.map("Custom.Treeview", background=[("selected", "#1f6aa5")])

    def set_status(self, text, kind="info"):
        colors = {
            "info": ("#e6f1fb", "#274156"),
            "success": ("#eaf3de", "#2e4023"),
            "error": ("#fcebeb", "#4a2626"),
        }
        light, dark = colors.get(kind, ("#eeeeee", "#2b2b2b"))
        self.status_label.configure(text=text, fg_color=(light, dark))

    def refresh_table(self):
        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        rows = get_all_rows(self.batch_name)
        self.rows_by_serial = {row["serial_number"]: row for row in rows}

        def blank_if_none(value):
            return "" if value is None else value

        for row in rows:
            self.tree.insert("", "end", values=(
                row.get("serial_number"),
                blank_if_none(row.get("make")),
                blank_if_none(row.get("model")),
                blank_if_none(row.get("warranty_status")),
                blank_if_none(row.get("warranty_end_date")),
                blank_if_none(row.get("days_remaining")),
            ))

    def change_batch(self):
        dialog = ctk.CTkInputDialog(text="Enter buyback batch name:", title="Change batch")
        new_batch = dialog.get_input()
        if new_batch:
            self.batch_name = new_batch
            self.batch_label.configure(text=f"Batch: {self.batch_name}")
            self.refresh_table()

    def copy_serials(self):
        count = copy_serials_to_clipboard(self.batch_name)
        self.set_status(f"Copied {count} serial(s) to clipboard.", "success")

    def lookup(self):
        raw = self.scan_entry.get().strip()
        if not raw:
            return
        self.scan_entry.delete(0, "end")

        # Try to parse it as a full barcode scan first; if that fails, treat the raw text itself as a directly-typed serial (covers both scanning and manual typing).
        serial = parse_scan(raw)
        if serial is None:
            serial = raw.upper()

        self.process_serial(serial)

    def process_serial(self, serial):
        try:
            result = get_warranty_info(serial)
        except Exception as e:
            self.set_status(f"Lookup failed: {e}", "error")
            return

        info = result.get("data")

        if not info:
            existing = self.rows_by_serial.get(serial, {})
            self.open_manual_form(
                serial,
                make=existing.get("make") or "",
                model=existing.get("model") or "",
                warranty_status=existing.get("warranty_status"),
                warranty_end_date=existing.get("warranty_end_date"),
                days_remaining=existing.get("days_remaining"),
                reason=f"No warranty info found for {serial} — enter details below:"
            )
            self.set_status(f"No warranty info found for {serial} — enter details below.", "error")
            return

        machine = info["machineInfo"]
        warranty = info["currentWarranty"]

        save_serial(
            self.batch_name, serial,
            make="Lenovo",
            model=machine["productName"],
            warranty_status=info["warrantyStatus"],
            warranty_end_date=warranty["endDate"],
            days_remaining=warranty["remainingDays"]
        )

        self.set_status(
            f"{machine['productName']} — {info['warrantyStatus']} ({warranty['remainingDays']} days remaining)",
            "success"
        )
        self.refresh_table()

    def open_manual_form(self, serial, make="", model="", warranty_status=None,
                          warranty_end_date=None, days_remaining=None,
                          reason="Enter the details manually:"):
        #Shows the make/model form, pre-filled if this serial already has data. Any warranty fields already on record are held in pending_warranty sosaving make/model here doesn't wipe them out.
        self.pending_serial = serial
        self.pending_warranty = {
            "warranty_status": warranty_status,
            "warranty_end_date": warranty_end_date,
            "days_remaining": days_remaining,
        }

        self.manual_reason_label.configure(text=reason)

        self.make_entry.delete(0, "end")
        self.make_entry.insert(0, make)
        self.model_entry.delete(0, "end")
        self.model_entry.insert(0, model)

        self.manual_frame.pack(fill="x", padx=10, pady=4)

    def edit_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a device in the table first.")
            return

        serial = self.tree.item(selection[0], "values")[0]
        row = self.rows_by_serial.get(serial, {})

        self.open_manual_form(
            serial,
            make=row.get("make") or "",
            model=row.get("model") or "",
            warranty_status=row.get("warranty_status"),
            warranty_end_date=row.get("warranty_end_date"),
            days_remaining=row.get("days_remaining"),
            reason=f"Editing {serial} — update make/model and save:"
        )

    def save_manual(self):
        make = self.make_entry.get().strip().title()
        model = self.model_entry.get().strip()

        if not make or not model:
            messagebox.showerror("Missing info", "Please enter both make and model.")
            return

        save_serial(
            self.batch_name, self.pending_serial,
            make=make, model=model,
            **self.pending_warranty
        )
        self.set_status(f"Saved {self.pending_serial}.", "success")

        self.make_entry.delete(0, "end")
        self.model_entry.delete(0, "end")
        self.manual_frame.pack_forget()
        self.pending_serial = None
        self.pending_warranty = {}
        self.refresh_table()

    def import_csv(self):  # import external CSV
        path = filedialog.askopenfilename(title="Select CSV to import", filetypes=[("CSV files", "*.csv")])
        if not path:
            return

        self.set_status("Importing — this may take a moment for larger files...", "info")
        self.update_idletasks()  # forces the status message to actually redraw before the import blocks the window

        try:
            recognised, unrecognised = bulk_import(path, self.batch_name)
        except Exception as e:
            self.set_status(f"Import failed: {e}", "error")
            messagebox.showerror("Import failed", str(e))
            return

        self.refresh_table()

        summary = f"Imported {len(recognised)} device(s) with full details."
        if unrecognised:
            summary += f"\n\n{len(unrecognised)} not recognised by Lenovo — added with make/model left blank:\n" + "\n".join(unrecognised)
            summary += "\n\nDouble-click any row in the table (or select it and click 'Edit selected') to fill in its details."

        self.set_status(
            f"Import complete — {len(recognised)} added, {len(unrecognised)} skipped.",
            "success" if not unrecognised else "error"
        )
        messagebox.showinfo("Import complete", summary)

    def export(self):
        target = simpledialog.askstring(
            "Export batch",
            f"Table to export (leave blank for current batch '{self.batch_name}'):",
            parent=self
        )
        target = target.strip() if target else self.batch_name
        export_batch(target)
        messagebox.showinfo("Export complete", f"Exported '{target}' to {OUTPUT_DIR}")


if __name__ == "__main__":
    app = App()
    app.mainloop()