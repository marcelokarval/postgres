import 'dart:convert';
import 'package:karval_sdk/api.dart';

void check(bool condition, String message) { if (!condition) throw StateError(message); }
Future<void> expectError(DefaultApi api, int status, String code) async {
  try {
    await api.getItem('itm_00000000-0000-0000-0000-000000000000', authorization: 'Bearer mock-a');
    throw StateError('expected error');
  } on ApiException catch (e) {
    check(e.code == status, 'status');
    final body = jsonDecode(e.message!) as Map<String, dynamic>;
    check(body['code'] == code && body['request_id'] != null, 'error envelope');
  }
}
Future<void> main() async {
  var missingRejected = false;
  try { Page.fromJson({'items': <dynamic>[]}); } on AssertionError { missingRejected = true; }
  check(missingRejected, 'missing required nullable key must fail with assertions enabled');
  check(Page.fromJson({'items': <dynamic>[], 'next_cursor': null})!.nextCursor == null, 'required nullable key');
  const auth = 'Bearer mock-a';
  final api = DefaultApi(ApiClient(basePath: 'http://127.0.0.1:18761'));
  final first = (await api.listItems(limit: 2, authorization: auth))!;
  check(first.items.length == 2 && first.nextCursor != null, 'first page');
  final second = (await api.listItems(limit: 2, cursor: first.nextCursor, authorization: auth))!;
  check(second.items.length == 1 && second.nextCursor == null, 'second page');
  check({...first.items.map((i) => i.publicRef), ...second.items.map((i) => i.publicRef)}.length == 3, 'duplicate');
  final item = (await api.getItem(first.items.first.publicRef, authorization: auth))!;
  check(item.metadata == null && item.createdAt.isUtc, 'item');
  final empty = (await api.listItems(name: 'no-such-item', authorization: auth))!;
  check(empty.items.isEmpty && empty.nextCursor == null, 'empty');
  final created = (await api.createItem('dart-smoke', ItemCreate(name: 'SDK Dart'), authorization: auth))!;
  check(created.metadata == null, 'null');
  final response = await api.enrichItemWithHttpInfo(item.publicRef, authorization: auth);
  check(response.statusCode == 202 && response.headers['location'] != null, '202');
  final operation = Operation.fromJson(jsonDecode(response.body))!;
  check((await api.getOperation(operation.publicRef, authorization: auth))!.status == OperationStatusEnum.pending, 'operation');
  try { Operation.fromJson({'public_ref': operation.publicRef, 'status': 'new-state'}); throw StateError('unknown enum accepted'); }
  on TypeError { /* Generator signals an unsupported enum. */ }
  await expectError(api, 404, 'not_found');
  await expectError(DefaultApi(ApiClient(basePath: 'http://127.0.0.1:18762')), 503, 'unavailable');
  print('Dart SDK smoke passed');
}
