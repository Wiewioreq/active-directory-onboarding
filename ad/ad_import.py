import logging
import csv
from ad.ad_utils import ADUtils
from ad.ad_create import ADCreate

logger = logging.getLogger('onboarding')


class ADImport:
    @staticmethod
    def import_from_csv(csv_path, role_key, ad_conn, config):
        try:
            results = []
            success_count = 0
            failed_count = 0

            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row_num, row in enumerate(reader, start=2):
                    try:
                        first_name = ADUtils.sanitize_input(row.get('first_name', '').strip())
                        last_name = ADUtils.sanitize_input(row.get('last_name', '').strip())
                        sub_ou = row.get('sub_ou', '').strip() or None

                        if not first_name or not last_name:
                            failed_count += 1
                            results.append({'row': row_num, 'status': 'BŁĄD', 'message': 'Brak imienia/nazwiska', 'username': ''})
                            continue

                        pattern = config['username_format'].get('pattern', 'firstinitial.lastname')
                        username = ADUtils.generate_username(first_name, last_name, pattern, ad_conn)

                        r = ADCreate.create_user(
                            username=username,
                            first_name=first_name,
                            last_name=last_name,
                            role_key=role_key,
                            sub_ou=sub_ou,
                            ad_conn=ad_conn,
                            config=config
                        )

                        if r['success']:
                            success_count += 1
                            results.append({'row': row_num, 'status': 'OK', 'message': 'Konto utworzone', 'username': username, 'first_name': first_name, 'last_name': last_name})
                        else:
                            failed_count += 1
                            results.append({'row': row_num, 'status': 'BŁĄD', 'message': r['message'], 'username': username})

                    except Exception as e:
                        failed_count += 1
                        results.append({'row': row_num, 'status': 'BŁĄD', 'message': str(e), 'username': ''})

            total = success_count + failed_count
            return {'total': total, 'success': success_count, 'failed': failed_count, 'results': results}
        except Exception as e:
            logger.error(f"Błąd importu CSV: {e}")
            return {'total': 0, 'success': 0, 'failed': 1, 'results': [{'status': 'BŁĄD', 'message': str(e)}]}