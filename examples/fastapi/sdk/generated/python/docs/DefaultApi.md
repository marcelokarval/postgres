# karval_sdk.DefaultApi

All URIs are relative to *http://localhost*

Method | HTTP request | Description
------------- | ------------- | -------------
[**create_item**](DefaultApi.md#create_item) | **POST** /v1/items | Create Item
[**enrich_item**](DefaultApi.md#enrich_item) | **POST** /v1/items/{public_ref}/enrich | Enrich Item
[**get_item**](DefaultApi.md#get_item) | **GET** /v1/items/{public_ref} | Get Item
[**get_operation**](DefaultApi.md#get_operation) | **GET** /v1/operations/{public_ref} | Get Operation
[**list_items**](DefaultApi.md#list_items) | **GET** /v1/items | List Items


# **create_item**
> Item create_item(idempotency_key, item_create, authorization=authorization)

Create Item

### Example


```python
import karval_sdk
from karval_sdk.models.item import Item
from karval_sdk.models.item_create import ItemCreate
from karval_sdk.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost
# See configuration.py for a list of all supported configuration parameters.
configuration = karval_sdk.Configuration(
    host = "http://localhost"
)


# Enter a context with an instance of the API client
with karval_sdk.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = karval_sdk.DefaultApi(api_client)
    idempotency_key = 'idempotency_key_example' # str |
    item_create = karval_sdk.ItemCreate() # ItemCreate |
    authorization = 'authorization_example' # str |  (optional)

    try:
        # Create Item
        api_response = api_instance.create_item(idempotency_key, item_create, authorization=authorization)
        print("The response of DefaultApi->create_item:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling DefaultApi->create_item: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **idempotency_key** | **str**|  |
 **item_create** | [**ItemCreate**](ItemCreate.md)|  |
 **authorization** | **str**|  | [optional]

### Return type

[**Item**](Item.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**201** | Successful Response |  -  |
**401** | Unauthorized |  -  |
**403** | Forbidden |  -  |
**404** | Not Found |  -  |
**409** | Conflict |  -  |
**422** | Unprocessable Entity |  -  |
**429** | Too Many Requests |  -  |
**500** | Internal Server Error |  -  |
**503** | Service Unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **enrich_item**
> Operation enrich_item(public_ref, authorization=authorization)

Enrich Item

### Example


```python
import karval_sdk
from karval_sdk.models.operation import Operation
from karval_sdk.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost
# See configuration.py for a list of all supported configuration parameters.
configuration = karval_sdk.Configuration(
    host = "http://localhost"
)


# Enter a context with an instance of the API client
with karval_sdk.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = karval_sdk.DefaultApi(api_client)
    public_ref = 'public_ref_example' # str |
    authorization = 'authorization_example' # str |  (optional)

    try:
        # Enrich Item
        api_response = api_instance.enrich_item(public_ref, authorization=authorization)
        print("The response of DefaultApi->enrich_item:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling DefaultApi->enrich_item: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **public_ref** | **str**|  |
 **authorization** | **str**|  | [optional]

### Return type

[**Operation**](Operation.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**202** | Simulada |  * Location -  <br>  |
**401** | Unauthorized |  -  |
**403** | Forbidden |  -  |
**404** | Not Found |  -  |
**409** | Conflict |  -  |
**422** | Unprocessable Entity |  -  |
**429** | Too Many Requests |  -  |
**500** | Internal Server Error |  -  |
**503** | Service Unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **get_item**
> Item get_item(public_ref, authorization=authorization)

Get Item

### Example


```python
import karval_sdk
from karval_sdk.models.item import Item
from karval_sdk.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost
# See configuration.py for a list of all supported configuration parameters.
configuration = karval_sdk.Configuration(
    host = "http://localhost"
)


# Enter a context with an instance of the API client
with karval_sdk.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = karval_sdk.DefaultApi(api_client)
    public_ref = 'public_ref_example' # str |
    authorization = 'authorization_example' # str |  (optional)

    try:
        # Get Item
        api_response = api_instance.get_item(public_ref, authorization=authorization)
        print("The response of DefaultApi->get_item:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling DefaultApi->get_item: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **public_ref** | **str**|  |
 **authorization** | **str**|  | [optional]

### Return type

[**Item**](Item.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful Response |  -  |
**401** | Unauthorized |  -  |
**403** | Forbidden |  -  |
**404** | Not Found |  -  |
**409** | Conflict |  -  |
**422** | Unprocessable Entity |  -  |
**429** | Too Many Requests |  -  |
**500** | Internal Server Error |  -  |
**503** | Service Unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **get_operation**
> Operation get_operation(public_ref, authorization=authorization)

Get Operation

### Example


```python
import karval_sdk
from karval_sdk.models.operation import Operation
from karval_sdk.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost
# See configuration.py for a list of all supported configuration parameters.
configuration = karval_sdk.Configuration(
    host = "http://localhost"
)


# Enter a context with an instance of the API client
with karval_sdk.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = karval_sdk.DefaultApi(api_client)
    public_ref = 'public_ref_example' # str |
    authorization = 'authorization_example' # str |  (optional)

    try:
        # Get Operation
        api_response = api_instance.get_operation(public_ref, authorization=authorization)
        print("The response of DefaultApi->get_operation:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling DefaultApi->get_operation: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **public_ref** | **str**|  |
 **authorization** | **str**|  | [optional]

### Return type

[**Operation**](Operation.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful Response |  -  |
**401** | Unauthorized |  -  |
**403** | Forbidden |  -  |
**404** | Not Found |  -  |
**409** | Conflict |  -  |
**422** | Unprocessable Entity |  -  |
**429** | Too Many Requests |  -  |
**500** | Internal Server Error |  -  |
**503** | Service Unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **list_items**
> Page list_items(limit=limit, name=name, cursor=cursor, authorization=authorization)

List Items

### Example


```python
import karval_sdk
from karval_sdk.models.page import Page
from karval_sdk.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to http://localhost
# See configuration.py for a list of all supported configuration parameters.
configuration = karval_sdk.Configuration(
    host = "http://localhost"
)


# Enter a context with an instance of the API client
with karval_sdk.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = karval_sdk.DefaultApi(api_client)
    limit = 20 # int |  (optional) (default to 20)
    name = 'name_example' # str |  (optional)
    cursor = 'cursor_example' # str |  (optional)
    authorization = 'authorization_example' # str |  (optional)

    try:
        # List Items
        api_response = api_instance.list_items(limit=limit, name=name, cursor=cursor, authorization=authorization)
        print("The response of DefaultApi->list_items:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling DefaultApi->list_items: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **limit** | **int**|  | [optional] [default to 20]
 **name** | **str**|  | [optional]
 **cursor** | **str**|  | [optional]
 **authorization** | **str**|  | [optional]

### Return type

[**Page**](Page.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Successful Response |  -  |
**401** | Unauthorized |  -  |
**403** | Forbidden |  -  |
**404** | Not Found |  -  |
**409** | Conflict |  -  |
**422** | Unprocessable Entity |  -  |
**429** | Too Many Requests |  -  |
**500** | Internal Server Error |  -  |
**503** | Service Unavailable |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)
