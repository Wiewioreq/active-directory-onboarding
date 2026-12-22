import os
import sys
import yaml
import logging
from logging.handlers import RotatingFileHandler
import tkinter as tk
from tkinter import messagebox

from gui.window_main import MainWindow
from ad.ad_connect import ADConnection

logger = None


def setup_logging(log_cfg=None):
    log_cfg = log_cfg or {}
    enabled = bool(log_cfg.get('enabled', True))
    file_path = log_cfg.get('file', 'logs/onboarding.log')

    logger_local = logging.getLogger('onboarding')
    logger_local.setLevel(logging.DEBUG)

    # nie dokładaj handlerów drugi raz
    if logger_local.handlers:
        return logger_local

    if not enabled:
        logger_local.addHandler(logging.NullHandler())
        return logger_local

    log_dir = os.path.dirname(file_path) or '.'
    os.makedirs(log_dir, exist_ok=True)

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger_local.addHandler(console_handler)

    file_handler = RotatingFileHandler(
        file_path,
        maxBytes=5 * 1024 * 1024,
        backupCount=10,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger_local.addHandler(file_handler)

    return logger_local


def load_config(config_path='config.yaml'):
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"❌ Plik konfiguracji nie znaleziony: {config_path}")

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config


def validate_config(config):
    required_keys = ['domain', 'ou', 'groups', 'username_format', 'home_folders', 'logging', 'security', 'audit', 'mock_ad']
    for key in required_keys:
        if key not in config:
            raise ValueError(f"Brak wymaganego klucza w konfiguracji: {key}")

    if not isinstance(config.get('groups', {}), dict) or not config['groups']:
        raise ValueError("Sekcja groups musi być niepusta i typu dict.")

    logger.info("✅ Konfiguracja zatwierdzona")
    return True


class OnboardingApp:
    def __init__(self, root, config):
        self.root = root
        self.config = config

        self.root.title("🎓 Active Directory Onboarding System")
        self.root.geometry("900x760")
        self.root.resizable(True, True)

        try:
            validate_config(self.config)
        except Exception as e:
            messagebox.showerror("Błąd", f"Błąd konfiguracji:\n{e}")
            self.root.destroy()
            return

        try:
            self.ad_conn = ADConnection(self.config)
            if self.ad_conn.connect():
                logger.info("✅ Połączenie z AD pomyślne")
            else:
                raise Exception("Nie udało się połączyć z AD")
        except Exception as e:
            logger.error(f"Błąd połączenia z AD: {e}")
            messagebox.showerror("Błąd AD", f"Błąd połączenia z Active Directory:\n{e}")
            self.root.destroy()
            return

        self.main_window = MainWindow(self.root, self.config, self.ad_conn)
        logger.info("✅ Aplikacja uruchomiona pomyślnie")


def main():
    global logger
    try:
        # 1) Wczytaj config raz
        config = load_config('config.yaml')

        # 2) Skonfiguruj logger wg config.yaml
        logger = setup_logging(config.get('logging', {}))

        logger.info("=" * 80)
        logger.info("🎓 Active Directory Onboarding System - Start")
        logger.info("=" * 80)
        logger.info("Konfiguracja załadowana z: config.yaml")

        # 3) Uruchom GUI z przekazaną konfiguracją
        root = tk.Tk()
        OnboardingApp(root, config)
        root.mainloop()

        logger.info("=" * 80)
        logger.info("🎓 Active Directory Onboarding System - Stop")
        logger.info("=" * 80)

    except Exception as e:
        if logger:
            logger.error(f"Błąd aplikacji: {e}", exc_info=True)
        try:
            messagebox.showerror("Błąd", f"Błąd aplikacji:\n{e}")
        except Exception:
            pass


if __name__ == "__main__":
    main()