//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//
// @dart=2.18

// ignore_for_file: unused_element, unused_import
// ignore_for_file: always_put_required_named_parameters_first
// ignore_for_file: constant_identifier_names
// ignore_for_file: lines_longer_than_80_chars

part of openapi.api;


class DefaultApi {
  DefaultApi([ApiClient? apiClient]) : apiClient = apiClient ?? defaultApiClient;

  final ApiClient apiClient;

  /// Create Item
  ///
  /// Note: This method returns the HTTP [Response].
  ///
  /// Parameters:
  ///
  /// * [String] idempotencyKey (required):
  ///
  /// * [ItemCreate] itemCreate (required):
  ///
  /// * [String] authorization:
  Future<Response> createItemWithHttpInfo(String idempotencyKey, ItemCreate itemCreate, { String? authorization, }) async {
    // ignore: prefer_const_declarations
    final path = r'/v1/items';

    // ignore: prefer_final_locals
    Object? postBody = itemCreate;

    final queryParams = <QueryParam>[];
    final headerParams = <String, String>{};
    final formParams = <String, String>{};

    headerParams[r'Idempotency-Key'] = parameterToString(idempotencyKey);
    if (authorization != null) {
      headerParams[r'authorization'] = parameterToString(authorization);
    }

    const contentTypes = <String>['application/json'];


    return apiClient.invokeAPI(
      path,
      'POST',
      queryParams,
      postBody,
      headerParams,
      formParams,
      contentTypes.isEmpty ? null : contentTypes.first,
    );
  }

  /// Create Item
  ///
  /// Parameters:
  ///
  /// * [String] idempotencyKey (required):
  ///
  /// * [ItemCreate] itemCreate (required):
  ///
  /// * [String] authorization:
  Future<Item?> createItem(String idempotencyKey, ItemCreate itemCreate, { String? authorization, }) async {
    final response = await createItemWithHttpInfo(idempotencyKey, itemCreate,  authorization: authorization, );
    if (response.statusCode >= HttpStatus.badRequest) {
      throw ApiException(response.statusCode, await _decodeBodyBytes(response));
    }
    // When a remote server returns no body with a status of 204, we shall not decode it.
    // At the time of writing this, `dart:convert` will throw an "Unexpected end of input"
    // FormatException when trying to decode an empty string.
    if (response.body.isNotEmpty && response.statusCode != HttpStatus.noContent) {
      return await apiClient.deserializeAsync(await _decodeBodyBytes(response), 'Item',) as Item;

    }
    return null;
  }

  /// Enrich Item
  ///
  /// Note: This method returns the HTTP [Response].
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Response> enrichItemWithHttpInfo(String publicRef, { String? authorization, }) async {
    // ignore: prefer_const_declarations
    final path = r'/v1/items/{public_ref}/enrich'
      .replaceAll('{public_ref}', publicRef);

    // ignore: prefer_final_locals
    Object? postBody;

    final queryParams = <QueryParam>[];
    final headerParams = <String, String>{};
    final formParams = <String, String>{};

    if (authorization != null) {
      headerParams[r'authorization'] = parameterToString(authorization);
    }

    const contentTypes = <String>[];


    return apiClient.invokeAPI(
      path,
      'POST',
      queryParams,
      postBody,
      headerParams,
      formParams,
      contentTypes.isEmpty ? null : contentTypes.first,
    );
  }

  /// Enrich Item
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Operation?> enrichItem(String publicRef, { String? authorization, }) async {
    final response = await enrichItemWithHttpInfo(publicRef,  authorization: authorization, );
    if (response.statusCode >= HttpStatus.badRequest) {
      throw ApiException(response.statusCode, await _decodeBodyBytes(response));
    }
    // When a remote server returns no body with a status of 204, we shall not decode it.
    // At the time of writing this, `dart:convert` will throw an "Unexpected end of input"
    // FormatException when trying to decode an empty string.
    if (response.body.isNotEmpty && response.statusCode != HttpStatus.noContent) {
      return await apiClient.deserializeAsync(await _decodeBodyBytes(response), 'Operation',) as Operation;

    }
    return null;
  }

  /// Get Item
  ///
  /// Note: This method returns the HTTP [Response].
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Response> getItemWithHttpInfo(String publicRef, { String? authorization, }) async {
    // ignore: prefer_const_declarations
    final path = r'/v1/items/{public_ref}'
      .replaceAll('{public_ref}', publicRef);

    // ignore: prefer_final_locals
    Object? postBody;

    final queryParams = <QueryParam>[];
    final headerParams = <String, String>{};
    final formParams = <String, String>{};

    if (authorization != null) {
      headerParams[r'authorization'] = parameterToString(authorization);
    }

    const contentTypes = <String>[];


    return apiClient.invokeAPI(
      path,
      'GET',
      queryParams,
      postBody,
      headerParams,
      formParams,
      contentTypes.isEmpty ? null : contentTypes.first,
    );
  }

  /// Get Item
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Item?> getItem(String publicRef, { String? authorization, }) async {
    final response = await getItemWithHttpInfo(publicRef,  authorization: authorization, );
    if (response.statusCode >= HttpStatus.badRequest) {
      throw ApiException(response.statusCode, await _decodeBodyBytes(response));
    }
    // When a remote server returns no body with a status of 204, we shall not decode it.
    // At the time of writing this, `dart:convert` will throw an "Unexpected end of input"
    // FormatException when trying to decode an empty string.
    if (response.body.isNotEmpty && response.statusCode != HttpStatus.noContent) {
      return await apiClient.deserializeAsync(await _decodeBodyBytes(response), 'Item',) as Item;

    }
    return null;
  }

  /// Get Operation
  ///
  /// Note: This method returns the HTTP [Response].
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Response> getOperationWithHttpInfo(String publicRef, { String? authorization, }) async {
    // ignore: prefer_const_declarations
    final path = r'/v1/operations/{public_ref}'
      .replaceAll('{public_ref}', publicRef);

    // ignore: prefer_final_locals
    Object? postBody;

    final queryParams = <QueryParam>[];
    final headerParams = <String, String>{};
    final formParams = <String, String>{};

    if (authorization != null) {
      headerParams[r'authorization'] = parameterToString(authorization);
    }

    const contentTypes = <String>[];


    return apiClient.invokeAPI(
      path,
      'GET',
      queryParams,
      postBody,
      headerParams,
      formParams,
      contentTypes.isEmpty ? null : contentTypes.first,
    );
  }

  /// Get Operation
  ///
  /// Parameters:
  ///
  /// * [String] publicRef (required):
  ///
  /// * [String] authorization:
  Future<Operation?> getOperation(String publicRef, { String? authorization, }) async {
    final response = await getOperationWithHttpInfo(publicRef,  authorization: authorization, );
    if (response.statusCode >= HttpStatus.badRequest) {
      throw ApiException(response.statusCode, await _decodeBodyBytes(response));
    }
    // When a remote server returns no body with a status of 204, we shall not decode it.
    // At the time of writing this, `dart:convert` will throw an "Unexpected end of input"
    // FormatException when trying to decode an empty string.
    if (response.body.isNotEmpty && response.statusCode != HttpStatus.noContent) {
      return await apiClient.deserializeAsync(await _decodeBodyBytes(response), 'Operation',) as Operation;

    }
    return null;
  }

  /// List Items
  ///
  /// Note: This method returns the HTTP [Response].
  ///
  /// Parameters:
  ///
  /// * [int] limit:
  ///
  /// * [String] name:
  ///
  /// * [String] cursor:
  ///
  /// * [String] authorization:
  Future<Response> listItemsWithHttpInfo({ int? limit, String? name, String? cursor, String? authorization, }) async {
    // ignore: prefer_const_declarations
    final path = r'/v1/items';

    // ignore: prefer_final_locals
    Object? postBody;

    final queryParams = <QueryParam>[];
    final headerParams = <String, String>{};
    final formParams = <String, String>{};

    if (limit != null) {
      queryParams.addAll(_queryParams('', 'limit', limit));
    }
    if (name != null) {
      queryParams.addAll(_queryParams('', 'name', name));
    }
    if (cursor != null) {
      queryParams.addAll(_queryParams('', 'cursor', cursor));
    }

    if (authorization != null) {
      headerParams[r'authorization'] = parameterToString(authorization);
    }

    const contentTypes = <String>[];


    return apiClient.invokeAPI(
      path,
      'GET',
      queryParams,
      postBody,
      headerParams,
      formParams,
      contentTypes.isEmpty ? null : contentTypes.first,
    );
  }

  /// List Items
  ///
  /// Parameters:
  ///
  /// * [int] limit:
  ///
  /// * [String] name:
  ///
  /// * [String] cursor:
  ///
  /// * [String] authorization:
  Future<Page?> listItems({ int? limit, String? name, String? cursor, String? authorization, }) async {
    final response = await listItemsWithHttpInfo( limit: limit, name: name, cursor: cursor, authorization: authorization, );
    if (response.statusCode >= HttpStatus.badRequest) {
      throw ApiException(response.statusCode, await _decodeBodyBytes(response));
    }
    // When a remote server returns no body with a status of 204, we shall not decode it.
    // At the time of writing this, `dart:convert` will throw an "Unexpected end of input"
    // FormatException when trying to decode an empty string.
    if (response.body.isNotEmpty && response.statusCode != HttpStatus.noContent) {
      return await apiClient.deserializeAsync(await _decodeBodyBytes(response), 'Page',) as Page;

    }
    return null;
  }
}
