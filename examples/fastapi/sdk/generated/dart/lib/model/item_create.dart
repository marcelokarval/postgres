//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//
// @dart=2.18

// ignore_for_file: unused_element, unused_import
// ignore_for_file: always_put_required_named_parameters_first
// ignore_for_file: constant_identifier_names
// ignore_for_file: lines_longer_than_80_chars

part of openapi.api;

class ItemCreate {
  /// Returns a new [ItemCreate] instance.
  ItemCreate({
    this.metadata,
    required this.name,
  });

  String? metadata;

  String name;

  @override
  bool operator ==(Object other) => identical(this, other) || other is ItemCreate &&
    other.metadata == metadata &&
    other.name == name;

  @override
  int get hashCode =>
    // ignore: unnecessary_parenthesis
    (metadata == null ? 0 : metadata!.hashCode) +
    (name.hashCode);

  @override
  String toString() => 'ItemCreate[metadata=$metadata, name=$name]';

  Map<String, dynamic> toJson() {
    final json = <String, dynamic>{};
    if (this.metadata != null) {
      json[r'metadata'] = this.metadata;
    } else {
      json[r'metadata'] = null;
    }
      json[r'name'] = this.name;
    return json;
  }

  /// Returns a new [ItemCreate] instance and imports its values from
  /// [value] if it's a [Map], null otherwise.
  // ignore: prefer_constructors_over_static_methods
  static ItemCreate? fromJson(dynamic value) {
    if (value is Map) {
      final json = value.cast<String, dynamic>();

      // Ensure that the map contains the required keys.
      // Note 1: the values aren't checked for validity beyond being non-null.
      // Note 2: this code is stripped in release mode!
      assert(() {
        requiredKeys.forEach((key) {
          assert(json.containsKey(key), 'Required key "ItemCreate[$key]" is missing from JSON.');
          if (<String>{ r'name', }.contains(key)) {
            assert(json[key] != null, 'Required key "ItemCreate[$key]" has a null value in JSON.');
          }
        });
        return true;
      }());

      return ItemCreate(
        metadata: mapValueOfType<String>(json, r'metadata'),
        name: mapValueOfType<String>(json, r'name')!,
      );
    }
    return null;
  }

  static List<ItemCreate> listFromJson(dynamic json, {bool growable = false,}) {
    final result = <ItemCreate>[];
    if (json is List && json.isNotEmpty) {
      for (final row in json) {
        final value = ItemCreate.fromJson(row);
        if (value != null) {
          result.add(value);
        }
      }
    }
    return result.toList(growable: growable);
  }

  static Map<String, ItemCreate> mapFromJson(dynamic json) {
    final map = <String, ItemCreate>{};
    if (json is Map && json.isNotEmpty) {
      json = json.cast<String, dynamic>(); // ignore: parameter_assignments
      for (final entry in json.entries) {
        final value = ItemCreate.fromJson(entry.value);
        if (value != null) {
          map[entry.key] = value;
        }
      }
    }
    return map;
  }

  // maps a json object with a list of ItemCreate-objects as value to a dart map
  static Map<String, List<ItemCreate>> mapListFromJson(dynamic json, {bool growable = false,}) {
    final map = <String, List<ItemCreate>>{};
    if (json is Map && json.isNotEmpty) {
      // ignore: parameter_assignments
      json = json.cast<String, dynamic>();
      for (final entry in json.entries) {
        map[entry.key] = ItemCreate.listFromJson(entry.value, growable: growable,);
      }
    }
    return map;
  }

  /// The list of required keys that must be present in a JSON.
  static const requiredKeys = <String>{
    'name',
  };
}
