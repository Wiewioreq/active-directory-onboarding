import tkinter as tk
from tkinter import ttk
import tkinter.font as tkFont

class Styles:
    """Definiuje style komponentów GUI."""
    
    # Kolory
    PRIMARY_COLOR = "#667eea"
    SECONDARY_COLOR = "#764ba2"
    SUCCESS_COLOR = "#4CAF50"
    ERROR_COLOR = "#f44336"
    WARNING_COLOR = "#ff9800"
    INFO_COLOR = "#2196F3"
    BACKGROUND_COLOR = "#f5f5f5"
    TEXT_COLOR = "#333333"
    LIGHT_TEXT_COLOR = "#666666"
    BORDER_COLOR = "#dddddd"
    
    # Fonty
    TITLE_FONT = ("Segoe UI", 16, "bold")
    SUBTITLE_FONT = ("Segoe UI", 12, "bold")
    LABEL_FONT = ("Segoe UI", 10)
    BUTTON_FONT = ("Segoe UI", 10, "bold")
    
    @staticmethod
    def configure_ttk_style():
        """Konfiguruje style TTK."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Combobox
        style.configure(
            'TCombobox',
            fieldbackground='white',
            background='white',
            foreground=Styles.TEXT_COLOR,
            font=Styles.LABEL_FONT
        )
        
        # Label
        style.configure(
            'TLabel',
            background=Styles.BACKGROUND_COLOR,
            foreground=Styles.TEXT_COLOR,
            font=Styles.LABEL_FONT
        )
        
        return style

class LabelInput(tk.Frame):
    """Pole z labelką."""
    
    def __init__(self, parent, label, **kwargs):
        super().__init__(parent, bg=Styles.BACKGROUND_COLOR)
        
        # Label
        label_widget = tk.Label(
            self,
            text=label,
            font=Styles.LABEL_FONT,
            fg=Styles.TEXT_COLOR,
            bg=Styles.BACKGROUND_COLOR
        )
        label_widget.pack(anchor="w", pady=(5, 2))
        
        # Input
        self.input = tk.Entry(
            self,
            font=Styles.LABEL_FONT,
            relief=tk.FLAT,
            bd=1,
            bg="white",
            fg=Styles.TEXT_COLOR,
            **kwargs
        )
        self.input.pack(fill=tk.X, pady=(0, 10))
        
        # Border
        self.config(
            highlightbackground=Styles.BORDER_COLOR,
            highlightthickness=1,
            bg=Styles.BACKGROUND_COLOR
        )
    
    def get(self):
        """Zwraca wartość pola."""
        return self.input.get()
    
    def set(self, value):
        """Ustawia wartość pola."""
        self.input.delete(0, tk.END)
        self.input.insert(0, value)
    
    def clear(self):
        """Czyści pole."""
        self.input.delete(0, tk.END)

class ComboboxInput(tk.Frame):
    """Dropdown z labelką."""
    
    def __init__(self, parent, label, values, **kwargs):
        super().__init__(parent, bg=Styles.BACKGROUND_COLOR)
        
        # Label
        label_widget = tk.Label(
            self,
            text=label,
            font=Styles.LABEL_FONT,
            fg=Styles.TEXT_COLOR,
            bg=Styles.BACKGROUND_COLOR
        )
        label_widget.pack(anchor="w", pady=(5, 2))
        
        # Combobox
        self.combo = ttk.Combobox(
            self,
            values=values,
            state='readonly',
            font=Styles.LABEL_FONT,
            **kwargs
        )
        self.combo.pack(fill=tk.X, pady=(0, 10))
    
    def get(self):
        """Zwraca wybraną wartość."""
        return self.combo.get()
    
    def set(self, value):
        """Ustawia wartość."""
        self.combo.set(value)
    
    def clear(self):
        """Czyści wybór."""
        self.combo.set('')

class StyledButton(tk.Button):
    """Stylizowany przycisk."""
    
    def __init__(self, parent, text, color=Styles.PRIMARY_COLOR, **kwargs):
        super().__init__(
            parent,
            text=text,
            font=Styles.BUTTON_FONT,
            bg=color,
            fg="white",
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground=Styles.SECONDARY_COLOR,
            activeforeground="white",
            **kwargs
        )

class StatusFrame(tk.Frame):
    """Ramka do wyświetlania statusu i logów."""
    
    def __init__(self, parent, height=150):
        super().__init__(parent, bg=Styles.BACKGROUND_COLOR)
        
        # Label
        title = tk.Label(
            self,
            text="📋 Status",
            font=Styles.SUBTITLE_FONT,
            fg=Styles.TEXT_COLOR,
            bg=Styles.BACKGROUND_COLOR
        )
        title.pack(anchor="w", pady=(10, 5))
        
        # Text widget
        self.text = tk.Text(
            self,
            height=int(height/20),
            font=("Courier New", 9),
            bg="white",
            fg=Styles.TEXT_COLOR,
            relief=tk.FLAT,
            bd=1,
            padx=10,
            pady=10
        )
        self.text.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Scrollbar
        scrollbar = tk.Scrollbar(
            self.text,
            command=self.text.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.config(yscrollcommand=scrollbar.set)
        
        # Disable editing
        self.text.config(state=tk.DISABLED)
    
    def add_message(self, message, level='info'):
        """Dodaje wiadomość do statusu."""
        self.text.config(state=tk.NORMAL)
        
        # Kolory wg poziomu
        if level == 'success':
            tag = 'success'
            color = Styles.SUCCESS_COLOR
        elif level == 'error':
            tag = 'error'
            color = Styles.ERROR_COLOR
        elif level == 'warning':
            tag = 'warning'
            color = Styles.WARNING_COLOR
        else:
            tag = 'info'
            color = Styles.LIGHT_TEXT_COLOR
        
        # Konfigurowanie tagów
        self.text.tag_config(tag, foreground=color)
        
        # Dodawanie tekstu
        self.text.insert(tk.END, f"{message}\n", tag)
        self.text.see(tk.END)
        
        self.text.config(state=tk.DISABLED)
    
    def clear(self):
        """Czyści status."""
        self.text.config(state=tk.NORMAL)
        self.text.delete(1.0, tk.END)
        self.text.config(state=tk.DISABLED)