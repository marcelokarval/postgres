# ItemCreate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**metadata** | **str** |  | [optional]
**name** | **str** |  |

## Example

```python
from karval_sdk.models.item_create import ItemCreate

# TODO update the JSON string below
json = "{}"
# create an instance of ItemCreate from a JSON string
item_create_instance = ItemCreate.from_json(json)
# print the JSON string representation of the object
print(ItemCreate.to_json())

# convert the object into a dict
item_create_dict = item_create_instance.to_dict()
# create an instance of ItemCreate from a dict
item_create_from_dict = ItemCreate.from_dict(item_create_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
