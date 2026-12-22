import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import logging
from gui.widgets import Styles, LabelInput, ComboboxInput, StyledButton, StatusFrame
from ad.ad_utils import ADUtils
from ad.ad_create import ADCreate
from ad.ad_import import ADImport

logger = logging.getLogger('onboarding')


class MainWindow:
    def __init__(self, root, config, ad_conn):
        self.root = root
        self.config = config
        self.ad_conn = ad_conn

        self.roles = list(config.get('groups', {}).keys())
        self.role_display_map = {self._pretty_role(r): r for r in self.roles}
        self.role_sub_ou_map = {r: config.get('ou', {}).get(f"{r}_sub_ou", []) for r in self.roles}

        Styles.configure_ttk_style()

        self.main_frame = tk.Frame(root, bg=Styles.BACKGROUND_COLOR)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        self.create_header()
        self.create_tabs()
        self.create_status()

    def _pretty_role(self, r):
        return r.replace('_', ' ').title()

    def _display_to_role_key(self, d):
        return self.role_display_map.get(d, '').lower().strip()

    def create_header(self):
        header = tk.Frame(self.main_frame, bg=Styles.PRIMARY_COLOR)
        header.pack(fill=tk.X, padx=0, pady=(0, 20))

        tk.Label(header, text="🎓 Active Directory Onboarding System", font=Styles.TITLE_FONT,
                 fg="white", bg=Styles.PRIMARY_COLOR, padx=20, pady=15).pack()

        tk.Label(header, text="Zarządzanie kontami użytkowników w Active Directory", font=("Segoe UI", 9),
                 fg="white", bg=Styles.PRIMARY_COLOR, padx=20).pack(pady=(0, 15))

    def create_tabs(self):
        notebook = ttk.Notebook(self.main_frame)
        notebook.pack(fill=tk.BOTH, expand=False, pady=20)

        tab1 = tk.Frame(notebook, bg=Styles.BACKGROUND_COLOR)
        tab2 = tk.Frame(notebook, bg=Styles.BACKGROUND_COLOR)
        tab3 = tk.Frame(notebook, bg=Styles.BACKGROUND_COLOR)

        notebook.add(tab1, text="➕ Nowe konto")
        notebook.add(tab2, text="📥 Import CSV")
        notebook.add(tab3, text="⚙️  Zarządzaj kontem")

        self.create_create_tab(tab1)
        self.create_import_tab(tab2)
        self.create_manage_tab(tab3)

    def create_create_tab(self, parent):
        frame = tk.Frame(parent, bg=Styles.BACKGROUND_COLOR)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)

        role_labels = list(self.role_display_map.keys())
        self.user_type_combo = ComboboxInput(frame, "📌 Typ użytkownika:", role_labels)
        self.user_type_combo.pack(fill=tk.X, pady=5)
        self.user_type_combo.set(role_labels[0] if role_labels else "")
        self.user_type_combo.combo.bind('<<ComboboxSelected>>', self.on_user_type_changed)

        self.first_name_input = LabelInput(frame, "✍️  Imię:")
        self.first_name_input.pack(fill=tk.X, pady=5)

        self.last_name_input = LabelInput(frame, "✍️  Nazwisko:")
        self.last_name_input.pack(fill=tk.X, pady=5)

        self.sub_ou_combo = ComboboxInput(frame, "🏷️ Podgrupa OU (opcjonalnie):", [])
        self.sub_ou_combo.pack(fill=tk.X, pady=5)

        self.on_user_type_changed()

        btn_frame = tk.Frame(frame, bg=Styles.BACKGROUND_COLOR)
        btn_frame.pack(fill=tk.X, pady=20)

        StyledButton(btn_frame, "✅ Utwórz konto", color=Styles.SUCCESS_COLOR, command=self.on_create_account).pack(side=tk.LEFT, padx=5)
        StyledButton(btn_frame, "🔄 Wyczyść", color=Styles.WARNING_COLOR, command=self.on_clear_create_form).pack(side=tk.LEFT, padx=5)

    def create_import_tab(self, parent):
        frame = tk.Frame(parent, bg=Styles.BACKGROUND_COLOR)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)

        tk.Label(frame, text="Format CSV: first_name,last_name,sub_ou (opcjonalnie)",
                 font=("Segoe UI", 9), fg=Styles.LIGHT_TEXT_COLOR, bg=Styles.BACKGROUND_COLOR).pack(anchor="w", pady=(0, 15))

        role_labels = list(self.role_display_map.keys())
        self.import_user_type = ComboboxInput(frame, "📌 Typ użytkownika:", role_labels)
        self.import_user_type.pack(fill=tk.X, pady=5)
        self.import_user_type.set(role_labels[0] if role_labels else "")

        btn_frame = tk.Frame(frame, bg=Styles.BACKGROUND_COLOR)
        btn_frame.pack(fill=tk.X, pady=20)

        StyledButton(btn_frame, "📂 Wybierz plik CSV", color=Styles.INFO_COLOR, command=self.on_import_csv).pack(side=tk.LEFT, padx=5)

    def create_manage_tab(self, parent):
        frame = tk.Frame(parent, bg=Styles.BACKGROUND_COLOR)
        frame.pack(fill=tk.BOTH, padx=20, pady=20)

        self.search_username = LabelInput(frame, "🔍 Szukaj użytkownika (login):")
        self.search_username.pack(fill=tk.X, pady=5)

        btn_frame = tk.Frame(frame, bg=Styles.BACKGROUND_COLOR)
        btn_frame.pack(fill=tk.X, pady=20)

        StyledButton(btn_frame, "🔍 Wyszukaj", color=Styles.INFO_COLOR, command=self.on_search_user).pack(side=tk.LEFT, padx=5)

        self.search_result_label = tk.Label(frame, text="", font=Styles.LABEL_FONT, fg=Styles.TEXT_COLOR, bg=Styles.BACKGROUND_COLOR, justify=tk.LEFT)
        self.search_result_label.pack(anchor="w", pady=(20, 10))

        op_frame = tk.Frame(frame, bg=Styles.BACKGROUND_COLOR)
        op_frame.pack(fill=tk.X, pady=10)

        StyledButton(op_frame, "🔐 Reset hasła", color=Styles.WARNING_COLOR, command=self.on_reset_password).pack(side=tk.LEFT, padx=5)
        StyledButton(op_frame, "❌ Usuń konto", color=Styles.ERROR_COLOR, command=self.on_delete_account).pack(side=tk.LEFT, padx=5)

        self.current_user = None

    def create_status(self):
        self.status_frame = StatusFrame(self.main_frame, height=200)
        self.status_frame.pack(fill=tk.BOTH, expand=True)
        self.status_frame.add_message("✅ Aplikacja uruchomiona", "success")

    def on_user_type_changed(self, event=None):
        role_key = self._display_to_role_key(self.user_type_combo.get())
        subs = self.role_sub_ou_map.get(role_key, [])
        if subs:
            self.sub_ou_combo.combo.config(state='readonly')
            self.sub_ou_combo.combo['values'] = subs
            self.sub_ou_combo.set(subs[0])
        else:
            self.sub_ou_combo.combo['values'] = []
            self.sub_ou_combo.clear()
            self.sub_ou_combo.combo.config(state='disabled')

    def on_clear_create_form(self):
        self.first_name_input.clear()
        self.last_name_input.clear()
        self.sub_ou_combo.clear()
        self.status_frame.add_message("🔄 Formularz wyczyszczony", "info")

    def on_create_account(self):
        first = ADUtils.sanitize_input(self.first_name_input.get().strip())
        last = ADUtils.sanitize_input(self.last_name_input.get().strip())
        role_key = self._display_to_role_key(self.user_type_combo.get())
        sub_ou = self.sub_ou_combo.get().strip() or None

        if not first or not last or not role_key:
            messagebox.showerror("Błąd", "Uzupełnij imię, nazwisko i rolę.")
            return

        username = ADUtils.generate_username(first, last, self.config['username_format'].get('pattern', 'firstinitial.lastname'), self.ad_conn)

        result = ADCreate.create_user(
            username=username, first_name=first, last_name=last, role_key=role_key,
            sub_ou=sub_ou, ad_conn=self.ad_conn, config=self.config
        )

        if result['success']:
            self.status_frame.add_message(result['message'], 'success')
            self.status_frame.add_message(f"👤 Login: {username}", 'success')
            messagebox.showinfo("Sukces", result['message'])
            self.on_clear_create_form()
        else:
            self.status_frame.add_message(result['message'], 'error')
            messagebox.showerror("Błąd", result['message'])

    def on_import_csv(self):
        path = filedialog.askopenfilename(title="Wybierz CSV", filetypes=[("CSV", "*.csv"), ("All", "*.*")])
        if not path:
            return
        role_key = self._display_to_role_key(self.import_user_type.get())
        if not role_key:
            messagebox.showerror("Błąd", "Wybierz rolę.")
            return

        result = ADImport.import_from_csv(path, role_key, self.ad_conn, self.config)
        self.status_frame.add_message(f"✅ Import: {result['success']}/{result['total']}", 'success')
        if result['failed']:
            self.status_frame.add_message(f"❌ Błędy: {result['failed']}", 'warning')
        messagebox.showinfo("Import", f"Pomyślnie: {result['success']}\nBłędy: {result['failed']}")

    def on_search_user(self):
        username = self.search_username.get().strip()
        if not username:
            messagebox.showerror("Błąd", "Podaj login.")
            return
        user = ADUtils.get_user_by_username(username, self.ad_conn)
        if not user:
            self.current_user = None
            self.search_result_label.config(text="❌ Nie znaleziono użytkownika", fg=Styles.ERROR_COLOR)
            return
        self.current_user = user
        self.search_result_label.config(
            text=f"👤 {user['displayName']}\nLogin: {user['sAMAccountName']}\nEmail: {user['mail']}",
            fg=Styles.SUCCESS_COLOR
        )

    def on_reset_password(self):
        if not self.current_user:
            messagebox.showerror("Błąd", "Najpierw wyszukaj użytkownika.")
            return

        pwd = self.config.get('passwords', {}).get('default', 'ChangeMe123!')
        dn = self.current_user['dn']
        login = self.current_user['sAMAccountName']

        ok = ADCreate.set_password(dn, pwd, self.ad_conn)

        if ok and self.config.get('passwords', {}).get('change_at_logon', False):
            ok = ADCreate.force_password_change_at_logon(dn, self.ad_conn)

        if ok:
            ADCreate._audit("reset_password", "success", self.config, {'dn': dn, 'login': login})
            messagebox.showinfo("Sukces", f"Hasło zresetowane.\nNowe: {pwd}")
        else:
            ADCreate._audit("reset_password", "failed", self.config, {'dn': dn, 'login': login})
            messagebox.showerror("Błąd", "Reset hasła nieudany.")

    def on_delete_account(self):
        if not self.current_user:
            messagebox.showerror("Błąd", "Najpierw wyszukaj użytkownika.")
            return
        if not messagebox.askyesno("Potwierdzenie", f"Usunąć konto {self.current_user['displayName']}?"):
            return
        dn = self.current_user['dn']
        login = self.current_user['sAMAccountName']
        ok = ADCreate.delete_user(dn, self.ad_conn, self.config)
        if ok:
            self.status_frame.add_message(f"✅ Usunięto: {login}", 'success')
            self.current_user = None
            self.search_result_label.config(text="")
            self.search_username.clear()
            messagebox.showinfo("Sukces", "Konto usunięte.")
        else:
            self.status_frame.add_message("❌ Błąd usuwania", 'error')
            messagebox.showerror("Błąd", "Nie udało się usunąć konta.")