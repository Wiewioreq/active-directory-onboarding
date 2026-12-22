import os
import logging
from ldap3 import Server, Connection, ALL, SUBTREE, Tls
import ssl

logger = logging.getLogger('onboarding')


class ADConnection:
    """Połączenie AD: LDAPS(use_ssl=True) + fallback LDAP, albo MOCK."""

    def __init__(self, config):
        self.config = config
        self.connection = None
        self.server = None
        self.domain_config = config['domain']
        self.security_cfg = config.get('security', {})
        self.mock_enabled = bool(config.get('mock_ad', {}).get('enabled', False))

        # mock storage
        self.mock_users = {}
        self.mock_groups = {}
        if self.mock_enabled:
            for g_list in config.get('groups', {}).values():
                for g in g_list:
                    self.mock_groups.setdefault(g, [])

        # Sekrety: ENV > config
        self.bind_user = os.getenv(self.security_cfg.get('bind_user_env', 'AD_BIND_USER'), self.domain_config.get('user', ''))
        self.bind_password = os.getenv(self.security_cfg.get('bind_password_env', 'AD_BIND_PASSWORD'), self.domain_config.get('password', ''))

    def connect(self):
        if self.mock_enabled:
            logger.info("🧪 MOCK AD: połączenie symulowane")
            return True

        controller = self.domain_config['controller']
        port_ssl = int(self.security_cfg.get('ldaps_port', 636))
        port_ldap = int(self.security_cfg.get('ldap_port', 389))
        verify_cert = bool(self.security_cfg.get('verify_server_cert', False))
        allow_fallback = bool(self.security_cfg.get('allow_plain_ldap_fallback', True))

        tls = Tls(validate=ssl.CERT_REQUIRED if verify_cert else ssl.CERT_NONE)

        try:
            logger.info(f"Próba LDAPS: {controller}:{port_ssl}")
            self.server = Server(controller, port=port_ssl, use_ssl=True, get_info=ALL, tls=tls)
            self.connection = Connection(self.server, self.bind_user, self.bind_password, auto_bind=True)
            logger.info("✅ Połączono przez LDAPS")
            return True
        except Exception as e:
            logger.warning(f"⚠️ LDAPS nieudane: {e}")

        if not allow_fallback:
            logger.error("❌ Fallback LDAP wyłączony.")
            return False

        try:
            logger.info(f"Próba fallback LDAP: {controller}:{port_ldap}")
            self.server = Server(controller, port=port_ldap, use_ssl=False, get_info=ALL)
            self.connection = Connection(self.server, self.bind_user, self.bind_password, auto_bind=True)
            logger.info("✅ Połączono przez LDAP (fallback)")
            return True
        except Exception as e:
            logger.error(f"❌ LDAP fallback nieudany: {e}")
            return False

    def disconnect(self):
        if self.mock_enabled:
            logger.info("🧪 MOCK AD: rozłączono")
            return
        try:
            if self.connection:
                self.connection.unbind()
        except Exception as e:
            logger.error(f"Błąd disconnect: {e}")

    def search(self, search_base, search_filter, attributes=None):
        if self.mock_enabled:
            return self._mock_search(search_filter)

        try:
            if not self.connection or not self.connection.bound:
                if not self.connect():
                    return []

            self.connection.search(
                search_base,
                search_filter,
                search_scope=SUBTREE,
                attributes=attributes or ALL
            )
            return self.connection.entries
        except Exception as e:
            logger.error(f"Błąd search AD: {e}")
            return []

    def get_connection(self):
        if self.mock_enabled:
            return None
        if not self.connection or not self.connection.bound:
            self.connect()
        return self.connection

    def _mock_search(self, ldap_filter):
        try:
            if ldap_filter.startswith("(sAMAccountName="):
                username = ldap_filter.replace("(sAMAccountName=", "").rstrip(")")
                u = self.mock_users.get(username)
                return [u] if u else []

            if ldap_filter.startswith("(cn="):
                group = ldap_filter.replace("(cn=", "").rstrip(")")
                if group in self.mock_groups:
                    return [{'distinguishedName': f"CN={group},{self.config['domain']['base_dn']}"}]
                return []

            return []
        except Exception:
            return []