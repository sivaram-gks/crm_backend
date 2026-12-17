import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crm_api.settings')
django.setup()

from adm.models import CollectionQuery

COLLECTION_QUERIES_DATA = [
    {'id': 1, 'key': 'D_ADMIN_DASHBOARD_BEST_PERFORMER', 'query': "SELECT u.id, COALESCE(NULLIF(TRIM(CONCAT(u.first_name, ' ', COALESCE(u.last_name, ''))), ''), u.username, '-') AS name, '' AS avatar, 0 AS deals_closed, 0 AS calls_made, '₹0' AS revenue FROM adm_user u WHERE u.is_active = TRUE LIMIT 1;"},
]
print('Ready')
