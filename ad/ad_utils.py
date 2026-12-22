import logging
import re

logger = logging.getLogger('onboarding')


class ADUtils:
    @staticmethod
    def generate_username(first_name, last_name, pattern, ad_conn):
        first_name = first_name.lower().strip()
        last_name = last_name.lower().strip()

        polish = {'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z'}
        for pl, en in polish.items():
            first_name = first_name.replace(pl, en)
            last_name = last_name.replace(pl, en)

        if pattern == "first.last":
            username = f"{first_name}.{last_name}"
        elif pattern == "firstinitial.lastname":
            username = f"{first_name[0]}{last_name}"
        elif pattern == "lastname.firstinitial":
            username = f"{last_name}.{first_name[0]}"
        else:
            username = f"{first_name}.{last_name}"

        username = re.sub(r'[^a-z0-9._-]', '', username)

        if ADUtils.user_exists(username, ad_conn):
            i = 1
            while ADUtils.user_exists(f"{username}{i}", ad_conn):
                i += 1
            username = f"{username}{i}"

        return username

    @staticmethod
    def user_exists(username, ad_conn):
        try:
            base_dn = ad_conn.config['domain']['base_dn']
            results = ad_conn.search(base_dn, f"(sAMAccountName={username})", attributes=['sAMAccountName'])
            return len(results) > 0
        except Exception:
            return False

    @staticmethod
    def sanitize_input(text):
        for ch in ['*', '(', ')', '\\', '\x00']:
            text = text.replace(ch, '')
        return text.strip()

    @staticmethod
    def get_user_by_username(username, ad_conn):
        try:
            if getattr(ad_conn, "mock_enabled", False):
                u = ad_conn.mock_users.get(username)
                if not u:
                    return None
                return {
                    'dn': u.get('dn', ''),
                    'sAMAccountName': u.get('sAMAccountName', ''),
                    'givenName': u.get('givenName', ''),
                    'sn': u.get('sn', ''),
                    'mail': u.get('mail', ''),
                    'displayName': u.get('displayName', ''),
                    'userAccountControl': u.get('userAccountControl', 512)
                }

            base_dn = ad_conn.config['domain']['base_dn']
            results = ad_conn.search(base_dn, f"(sAMAccountName={username})", attributes=['*'])
            if not results:
                return None

            entry = results[0]
            return {
                'dn': str(entry['distinguishedName']) if 'distinguishedName' in entry else '',
                'sAMAccountName': str(entry['sAMAccountName']) if 'sAMAccountName' in entry else '',
                'givenName': str(entry['givenName']) if 'givenName' in entry else '',
                'sn': str(entry['sn']) if 'sn' in entry else '',
                'mail': str(entry['mail']) if 'mail' in entry else '',
                'displayName': str(entry['displayName']) if 'displayName' in entry else '',
                'userAccountControl': int(str(entry['userAccountControl'])) if 'userAccountControl' in entry else 0
            }
        except Exception as e:
            logger.error(f"Błąd get_user_by_username: {e}")
            return None