//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//
// @dart=2.18

// ignore_for_file: unused_element, unused_import
// ignore_for_file: always_put_required_named_parameters_first
// ignore_for_file: constant_identifier_names
// ignore_for_file: lines_longer_than_80_chars

part of openapi.api;

class Operation {
  /// Returns a new [Operation] instance.
  Operation({
    required this.publicRef,
    required this.status,
  });

  String publicRef;

  OperationStatusEnum status;

  @override
  bool operator ==(Object other) => identical(this, other) || other is Operation &&
    other.publicRef == publicRef &&
    other.status == status;

  @override
  int get hashCode =>
    // ignore: unnecessary_parenthesis
    (publicRef.hashCode) +
    (status.hashCode);

  @override
  String toString() => 'Operation[publicRef=$publicRef, status=$status]';

  Map<String, dynamic> toJson() {
    final json = <String, dynamic>{};
      json[r'public_ref'] = this.publicRef;
      json[r'status'] = this.status;
    return json;
  }

  /// Returns a new [Operation] instance and imports its values from
  /// [value] if it's a [Map], null otherwise.
  // ignore: prefer_constructors_over_static_methods
  static Operation? fromJson(dynamic value) {
    if (value is Map) {
      final json = value.cast<String, dynamic>();

      // Ensure that the map contains the required keys.
      // Note 1: the values aren't checked for validity beyond being non-null.
      // Note 2: this code is stripped in release mode!
      assert(() {
        requiredKeys.forEach((key) {
          assert(json.containsKey(key), 'Required key "Operation[$key]" is missing from JSON.');
          if (<String>{ r'public_ref', r'status', }.contains(key)) {
            assert(json[key] != null, 'Required key "Operation[$key]" has a null value in JSON.');
          }
        });
        return true;
      }());

      return Operation(
        publicRef: mapValueOfType<String>(json, r'public_ref')!,
        status: OperationStatusEnum.fromJson(json[r'status'])!,
      );
    }
    return null;
  }

  static List<Operation> listFromJson(dynamic json, {bool growable = false,}) {
    final result = <Operation>[];
    if (json is List && json.isNotEmpty) {
      for (final row in json) {
        final value = Operation.fromJson(row);
        if (value != null) {
          result.add(value);
        }
      }
    }
    return result.toList(growable: growable);
  }

  static Map<String, Operation> mapFromJson(dynamic json) {
    final map = <String, Operation>{};
    if (json is Map && json.isNotEmpty) {
      json = json.cast<String, dynamic>(); // ignore: parameter_assignments
      for (final entry in json.entries) {
        final value = Operation.fromJson(entry.value);
        if (value != null) {
          map[entry.key] = value;
        }
      }
    }
    return map;
  }

  // maps a json object with a list of Operation-objects as value to a dart map
  static Map<String, List<Operation>> mapListFromJson(dynamic json, {bool growable = false,}) {
    final map = <String, List<Operation>>{};
    if (json is Map && json.isNotEmpty) {
      // ignore: parameter_assignments
      json = json.cast<String, dynamic>();
      for (final entry in json.entries) {
        map[entry.key] = Operation.listFromJson(entry.value, growable: growable,);
      }
    }
    return map;
  }

  /// The list of required keys that must be present in a JSON.
  static const requiredKeys = <String>{
    'public_ref',
    'status',
  };
}


class OperationStatusEnum {
  /// Instantiate a new enum with the provided [value].
  const OperationStatusEnum._(this.value);

  /// The underlying value of this enum member.
  final String value;

  @override
  String toString() => value;

  String toJson() => value;

  static const pending = OperationStatusEnum._(r'pending');
  static const completed = OperationStatusEnum._(r'completed');
  static const failed = OperationStatusEnum._(r'failed');

  /// List of all possible values in this [enum][OperationStatusEnum].
  static const values = <OperationStatusEnum>[
    pending,
    completed,
    failed,
  ];

  static OperationStatusEnum? fromJson(dynamic value) => OperationStatusEnumTypeTransformer().decode(value);

  static List<OperationStatusEnum> listFromJson(dynamic json, {bool growable = false,}) {
    final result = <OperationStatusEnum>[];
    if (json is List && json.isNotEmpty) {
      for (final row in json) {
        final value = OperationStatusEnum.fromJson(row);
        if (value != null) {
          result.add(value);
        }
      }
    }
    return result.toList(growable: growable);
  }
}

/// Transformation class that can [encode] an instance of [OperationStatusEnum] to String,
/// and [decode] dynamic data back to [OperationStatusEnum].
class OperationStatusEnumTypeTransformer {
  factory OperationStatusEnumTypeTransformer() => _instance ??= const OperationStatusEnumTypeTransformer._();

  const OperationStatusEnumTypeTransformer._();

  String encode(OperationStatusEnum data) => data.value;

  /// Decodes a [dynamic value][data] to a OperationStatusEnum.
  ///
  /// If [allowNull] is true and the [dynamic value][data] cannot be decoded successfully,
  /// then null is returned. However, if [allowNull] is false and the [dynamic value][data]
  /// cannot be decoded successfully, then an [UnimplementedError] is thrown.
  ///
  /// The [allowNull] is very handy when an API changes and a new enum value is added or removed,
  /// and users are still using an old app with the old code.
  OperationStatusEnum? decode(dynamic data, {bool allowNull = true}) {
    if (data != null) {
      switch (data) {
        case r'pending': return OperationStatusEnum.pending;
        case r'completed': return OperationStatusEnum.completed;
        case r'failed': return OperationStatusEnum.failed;
        default:
          if (!allowNull) {
            throw ArgumentError('Unknown enum value to decode: $data');
          }
      }
    }
    return null;
  }

  /// Singleton [OperationStatusEnumTypeTransformer] instance.
  static OperationStatusEnumTypeTransformer? _instance;
}
