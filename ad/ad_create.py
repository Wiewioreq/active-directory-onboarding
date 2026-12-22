import logging
import os
import shutil
import csv
import json
from datetime import datetime
from ldap3 import MODIFY_ADD, MODIFY_REPLACE
import subprocess

from ldap3.utils import config 

logger = logging.getLogger('onboarding')


class ADCreate:
    @staticmethod
    def _resolve_ou_base(role_key, config):
        ou_cfg = config.get('ou', {})
        k = f"{role_key}_base"
        if k in ou_cfg:
            return ou_cfg[k]
        return None

    @staticmethod
    def _audit(action, result, config, details):
        if not config.get('audit', {}).get('enabled', True):
            return

        audit_dir = config.get('audit', {}).get('dir', 'audit')
        os.makedirs(audit_dir, exist_ok=True)

        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        month = datetime.now().strftime("%Y-%m")
        csv_path = os.path.join(audit_dir, f"audit-{month}.csv")
        jsonl_path = os.path.join(audit_dir, f"audit-{month}.jsonl")

        row = {
            'timestamp': ts,
            'action': action,
            'result': result,
            **details
        }

        file_exists = os.path.exists(csv_path)
        with open(csv_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(row.keys()))
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)

        with open(jsonl_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    @staticmethod
    def force_password_change_at_logon(dn, ad_conn):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                return True
            conn = ad_conn.get_connection()
            conn.modify(dn, {'pwdLastSet': [(MODIFY_REPLACE, [0])]})
            return conn.result['result'] == 0
        except Exception:
            return False

    @staticmethod
    def create_user(username, first_name, last_name, role_key, sub_ou=None, ad_conn=None, config=None):
        created = False
        dn = ''
        try:
            if not ad_conn or not config:
                return {'success': False, 'message': '❌ Brak połączenia AD lub konfiguracji', 'dn': ''}

            # ✅ email_domain z config (fallback do domain.name)
            email_domain = config.get('domain', {}).get('email_domain') or config.get('domain', {}).get('name')

            ou_base = ADCreate._resolve_ou_base(role_key, config)
            if not ou_base:
                return {'success': False, 'message': f'❌ Brak OU dla roli: {role_key}', 'dn': ''}

            ou = f"OU={sub_ou},{ou_base}" if sub_ou else ou_base
            dn = f"CN={first_name} {last_name},{ou}"

            if getattr(ad_conn, "mock_enabled", False):
                if username in ad_conn.mock_users:
                    return {'success': False, 'message': '❌ Użytkownik już istnieje', 'dn': ''}

                ad_conn.mock_users[username] = {
                    'dn': dn,
                    'distinguishedName': dn,
                    'sAMAccountName': username,
                    'givenName': first_name,
                    'sn': last_name,
                    'displayName': f"{first_name} {last_name}",
                    'mail': f"{username}@{email_domain}",
                    'userPrincipalName': f"{username}@{config['domain']['name']}",
                    'userAccountControl': 512,
                }
                created = True

                # groups (krytyczne)
                for g in config.get('groups', {}).get(role_key, []):
                    if not ADCreate.add_to_group(dn, g, ad_conn, config):
                        raise RuntimeError(f"Nie udało się dodać do grupy: {g}")

                # home folder (niekrytyczne)
                ADCreate.create_home_folder(username, role_key, ad_conn, config)

                ADCreate._audit("create_user", "success", config, {
                    'username': username, 'role': role_key, 'dn': dn, 'mode': 'mock'
                })
                return {'success': True, 'message': f"✅ [MOCK] Konto {username} utworzone", 'dn': dn}

            conn = ad_conn.get_connection()
            attributes = {
                'objectClass': ['top', 'person', 'organizationalPerson', 'user'],
                'sAMAccountName': username,
                'userPrincipalName': f"{username}@{config['domain']['name']}",
                'givenName': first_name,
                'sn': last_name,
                'displayName': f"{first_name} {last_name}",
                'mail': f"{username}@{email_domain}",
                'accountExpires': '0',
            }

            conn.add(dn, attributes=attributes)
            if conn.result['result'] != 0:
                raise RuntimeError(f"Błąd add: {conn.result.get('description', 'unknown')}")

            created = True

            default_pwd = config['passwords'].get('default', 'ChangeMe123!')
            if not ADCreate.set_password(dn, default_pwd, ad_conn):
                raise RuntimeError("Błąd ustawiania hasła")

            # ✅ wymuszenie zmiany hasła przy pierwszym logowaniu
            if config.get('passwords', {}).get('change_at_logon', False):
                if not ADCreate.force_password_change_at_logon(dn, ad_conn):
                    raise RuntimeError("Błąd wymuszenia zmiany hasła")

            if not ADCreate.enable_account(dn, ad_conn):
                raise RuntimeError("Błąd aktywacji konta")

            # groups (krytyczne)
            for g in config.get('groups', {}).get(role_key, []):
                if not ADCreate.add_to_group(dn, g, ad_conn, config):
                    raise RuntimeError(f"Nie udało się dodać do grupy: {g}")

            # home folder (niekrytyczne)
            ADCreate.create_home_folder(username, role_key, ad_conn, config)

            ADCreate._audit("create_user", "success", config, {
                'username': username, 'role': role_key, 'dn': dn, 'mode': 'real'
            })
            return {'success': True, 'message': f"✅ Konto {username} utworzone pomyślnie", 'dn': dn}

        except Exception as e:
            # rollback
            if created and dn:
                try:
                    ADCreate.delete_user(dn, ad_conn, config)
                    logger.warning(f"↩️ Rollback: usunięto {dn}")
                except Exception as rb_e:
                    logger.error(f"Rollback failed: {rb_e}")

            ADCreate._audit("create_user", "failed", config or {}, {
                'username': username, 'role': role_key, 'dn': dn, 'error': str(e)
            })
            logger.error(f"❌ Błąd create_user: {e}", exc_info=True)
            return {'success': False, 'message': f'❌ Błąd: {e}', 'dn': ''}

    @staticmethod
    def set_password(dn, password, ad_conn):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                return True
            conn = ad_conn.get_connection()
            encoded_pass = f'"{password}"'.encode('utf-16-le')
            conn.modify(dn, {'unicodePwd': [(MODIFY_REPLACE, [encoded_pass])]})
            return conn.result['result'] == 0
        except Exception:
            return False

    @staticmethod
    def enable_account(dn, ad_conn):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                return True
            conn = ad_conn.get_connection()
            conn.modify(dn, {'userAccountControl': [(MODIFY_REPLACE, [512])]})
            return conn.result['result'] == 0
        except Exception:
            return False

    @staticmethod
    def add_to_group(user_dn, group_name, ad_conn, config):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                ad_conn.mock_groups.setdefault(group_name, [])
                if user_dn not in ad_conn.mock_groups[group_name]:
                    ad_conn.mock_groups[group_name].append(user_dn)
                return True

            conn = ad_conn.get_connection()
            base_dn = config['domain']['base_dn']
            conn.search(base_dn, f'(cn={group_name})', attributes=['distinguishedName'])
            if not conn.entries:
                return False
            group_dn = conn.entries[0]['distinguishedName']
            conn.modify(group_dn, {'member': [(MODIFY_ADD, [user_dn])]})
            return conn.result['result'] == 0
        except Exception:
            return False

    @staticmethod
    def delete_user(dn, ad_conn, config=None):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                target = None
                for u, d in ad_conn.mock_users.items():
                    if d.get('dn') == dn:
                        target = u
                        break
                if target:
                    del ad_conn.mock_users[target]
                for g in ad_conn.mock_groups:
                    ad_conn.mock_groups[g] = [m for m in ad_conn.mock_groups[g] if m != dn]
                return True

            conn = ad_conn.get_connection()
            conn.delete(dn)
            ok = conn.result['result'] == 0
            if ok and config:
                ADCreate._audit("delete_user", "success", config, {'dn': dn})
            return ok
        except Exception as e:
            if config:
                ADCreate._audit("delete_user", "failed", config, {'dn': dn, 'error': str(e)})
            return False

    @staticmethod
    def create_home_folder(username, role_key, ad_conn, config):
        try:
            hf = config.get('home_folders', {})
            if not hf.get('enabled', False):
                return False

            base = hf.get('base_path', r'\\server\homes')
            by_role = hf.get('by_role', True)
            if by_role:
                folder = os.path.join(base, role_key, username)
            else:
                folder = os.path.join(base, 'users', username)

            os.makedirs(folder, exist_ok=True)
            if not getattr(ad_conn, "mock_enabled", False):
                domain_cfg = config.get("domain", {})
                netbios = domain_cfg.get("netbios_name", "").strip()

                if not netbios:
                    fqdn = domain_cfg.get("name", "").strip()  # np. charity.local
                    netbios = fqdn.split('.')[0].upper() if fqdn else ""

                principal = f"{netbios}\\{username}" if netbios else username

                cmd = [
                    "icacls",
                    folder,
                    "/grant",
                    f"{principal}:(OI)(CI)F",
                    "/T"
                ]

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    shell=False
                )

                if result.returncode != 0:
                    logger.warning(
                        f"icacls failed for {folder} (code={result.returncode}): "
                        f"{(result.stderr or result.stdout).strip()}"
                    )
                    return False

            return True     
        except Exception as e:
            logger.warning(f"Home folder warning: {e}")
            return False
    
    @staticmethod
    def delete_home_folder(username, role_key, config):
        try:
            hf = config.get('home_folders', {})
            if not hf.get('enabled', False):
                return False
            base = hf.get('base_path', r'\\server\homes')
            by_role = hf.get('by_role', True)

            if by_role:
                folder = os.path.join(base, role_key, username)
            else:
                folder = os.path.join(base, 'users', username)

            if os.path.exists(folder):
                shutil.rmtree(folder)
            return True
        except Exception:
            return False