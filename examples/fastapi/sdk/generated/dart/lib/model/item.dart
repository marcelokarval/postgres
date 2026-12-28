//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//
// @dart=2.18

// ignore_for_file: unused_element, unused_import
// ignore_for_file: always_put_required_named_parameters_first
// ignore_for_file: constant_identifier_names
// ignore_for_file: lines_longer_than_80_chars

part of openapi.api;

class Item {
  /// Returns a new [Item] instance.
  Item({
    required this.createdAt,
    required this.metadata,
    required this.name,
    required this.publicRef,
  });

  DateTime createdAt;

  String? metadata;

  String name;

  String publicRef;

  @override
  bool operator ==(Object other) => identical(this, other) || other is Item &&
    other.createdAt == createdAt &&
    other.metadata == metadata &&
    other.name == name &&
    other.publicRef == publicRef;

  @override
  int get hashCode =>
    // ignore: unnecessary_parenthesis
    (createdAt.hashCode) +
    (metadata == null ? 0 : metadata!.hashCode) +
    (name.hashCode) +
    (publicRef.hashCode);

  @override
  String toString() => 'Item[createdAt=$createdAt, metadata=$metadata, name=$name, publicRef=$publicRef]';

  Map<String, dynamic> toJson() {
    final json = <String, dynamic>{};
      json[r'created_at'] = this.createdAt.toUtc().toIso8601String();
    if (this.metadata != null) {
      json[r'metadata'] = this.metadata;
    } else {
      json[r'metadata'] = null;
    }
      json[r'name'] = this.name;
      json[r'public_ref'] = this.publicRef;
    return json;
  }

  /// Returns a new [Item] instance and imports its values from
  /// [value] if it's a [Map], null otherwise.
  // ignore: prefer_constructors_over_static_methods
  static Item? fromJson(dynamic value) {
    if (value is Map) {
      final json = value.cast<String, dynamic>();

      // Ensure that the map contains the required keys.
      // Note 1: the values aren't checked for validity beyond being non-null.
      // Note 2: this code is stripped in release mode!
      assert(() {
        requiredKeys.forEach((key) {
          assert(json.containsKey(key), 'Required key "Item[$key]" is missing from JSON.');
          if (<String>{ r'created_at', r'name', r'public_ref', }.contains(key)) {
            assert(json[key] != null, 'Required key "Item[$key]" has a null value in JSON.');
          }
        });
        return true;
      }());

      return Item(
        createdAt: mapDateTime(json, r'created_at', r'')!,
        metadata: mapValueOfType<String>(json, r'metadata'),
        name: mapValueOfType<String>(json, r'name')!,
        publicRef: mapValueOfType<String>(json, r'public_ref')!,
      );
    }
    return null;
  }

  static List<Item> listFromJson(dynamic json, {bool growable = false,}) {
    final result = <Item>[];
    if (json is List && json.isNotEmpty) {
      for (final row in json) {
        final value = Item.fromJson(row);
        if (value != null) {
          result.add(value);
        }
      }
    }
    return result.toList(growable: growable);
  }

  static Map<String, Item> mapFromJson(dynamic json) {
    final map = <String, Item>{};
    if (json is Map && json.isNotEmpty) {
      json = json.cast<String, dynamic>(); // ignore: parameter_assignments
      for (final entry in json.entries) {
        final value = Item.fromJson(entry.value);
        if (value != null) {
          map[entry.key] = value;
        }
      }
    }
    return map;
  }

  // maps a json object with a list of Item-objects as value to a dart map
  static Map<String, List<Item>> mapListFromJson(dynamic json, {bool growable = false,}) {
    final map = <String, List<Item>>{};
    if (json is Map && json.isNotEmpty) {
      // ignore: parameter_assignments
      json = json.cast<String, dynamic>();
      for (final entry in json.entries) {
        map[entry.key] = Item.listFromJson(entry.value, growable: growable,);
      }
    }
    return map;
  }

  /// The list of required keys that must be present in a JSON.
  static const requiredKeys = <String>{
    'created_at',
    'metadata',
    'name',
    'public_ref',
  };
}
