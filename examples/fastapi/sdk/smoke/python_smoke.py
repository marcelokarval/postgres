import json
import os
from karval_sdk import ApiClient, Configuration, DefaultApi, ItemCreate
from karval_sdk.exceptions import ApiException

base = os.environ['MOCK_URL']
auth = 'Bearer mock-a'
api = DefaultApi(ApiClient(Configuration(host=base)))
first = api.list_items(limit=2, authorization=auth)
assert len(first.items) == 2 and first.next_cursor
second = api.list_items(limit=2, cursor=first.next_cursor, authorization=auth)
assert len(second.items) == 1 and second.next_cursor is None
assert len({item.public_ref for item in first.items + second.items}) == 3
item = api.get_item(first.items[0].public_ref, authorization=auth)
assert item.metadata is None and item.created_at.utcoffset().total_seconds() == 0
empty = api.list_items(name='no-such-item', authorization=auth)
assert empty.items == [] and empty.next_cursor is None
created = api.create_item('python-smoke', ItemCreate(name='SDK Python', metadata=None), authorization=auth)
assert created.metadata is None
accepted = api.enrich_item_with_http_info(item.public_ref, authorization=auth)
assert accepted.status_code == 202 and accepted.headers.get('location')
assert api.get_operation(accepted.data.public_ref, authorization=auth).status == 'pending'

def error(client, expected):
    try:
        client.get_item('itm_00000000-0000-0000-0000-000000000000', authorization=auth)
        raise AssertionError('expected error')
    except ApiException as exc:
        assert exc.status == expected
        data = json.loads(exc.body)
        assert data['code'] == ('not_found' if expected == 404 else 'unavailable') and data['request_id']
error(api, 404)
error(DefaultApi(ApiClient(Configuration(host=os.environ['UNAVAILABLE_URL']))), 503)
print('Python SDK smoke passed')
