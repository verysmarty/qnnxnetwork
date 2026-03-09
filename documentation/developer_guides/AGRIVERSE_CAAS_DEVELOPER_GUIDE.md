# Agriverse CaaS Developer Guide

Version: 1.2.0 | Date: April 26, 2025

## Introduction

This developer guide provides comprehensive instructions for integrating Agriverse Capability as a Service (CaaS) into your applications. It covers authentication, API usage, error handling, optimization techniques, and best practices for working with agricultural capabilities.

## Authentication

### API Key Management

#### Obtaining API Keys

1. Log in to the [Agriverse Developer Portal](https://developers.agriverse.example.com)
2. Navigate to API Keys → Create New API Key
3. Configure key permissions and restrictions
4. Store the generated key securely; it cannot be retrieved later

#### Key Security Best Practices

- Never embed API keys in client-side code or mobile applications
- Use environment variables or secret management services to store keys
- Create separate API keys for development, staging, and production environments
- Implement key rotation policies (recommended: every 90 days)
- Set appropriate permissions and restrictions for each key

#### Including API Keys in Requests

For REST API calls, include your API key in the `Authorization` header:

```
Authorization: Bearer YOUR_API_KEY
```

For SDK usage, provide the key during client initialization:

```python
client = agriverse.Client(api_key="YOUR_API_KEY")
```

## Core Concepts

### Capability Model

In the Agriverse CaaS platform, each agricultural technology function is exposed as a "capability" with:

- Standardized API endpoints
- Consistent request/response formats
- Well-defined schemas and validation
- Independent versioning
- Specific pricing and rate limits

### Data Models

#### Field Representation

Fields are represented using GeoJSON with additional metadata:

```json
{
  "field_id": "12345",
  "name": "North Field",
  "geometry": {
    "type": "Polygon",
    "coordinates": [[[lon1, lat1], [lon2, lat2], ... [lon1, lat1]]]
  },
  "area_hectares": 42.5,
  "crop_type": "wheat",
  "planting_date": "2025-03-15"
}
```

#### Imagery and Analysis Results

Satellite imagery analysis results include:

```json
{
  "field_id": "12345",
  "analysis_date": "2025-04-15",
  "indices": {
    "NDVI": {
      "mean": 0.76,
      "min": 0.45,
      "max": 0.89,
      "std_dev": 0.08,
      "histogram": [/* distribution values */]
    }
  },
  "zones": [
    {
      "id": "zone_1",
      "geometry": {/* GeoJSON */},
      "area_hectares": 2.5,
      "mean_ndvi": 0.82,
      "status": "healthy"
    }
  ],
  "raster_url": "https://storage.agriverse.example.com/fields/12345/ndvi.tiff"
}
```

## Integration Patterns

### REST API

The primary integration method uses RESTful endpoints with JSON payloads:

```
POST https://api.agriverse.example.com/v1/satellite-analysis
```

Request body:
```json
{
  "field_id": "12345",
  "indices": ["NDVI", "EVI"],
  "resolution": "high"
}
```

Response:
```json
{
  "field_id": "12345",
  "analysis_date": "2025-04-15",
  "indices": {
    "NDVI": {
      "mean": 0.76,
      "min": 0.45,
      "max": 0.89,
      "std_dev": 0.08
    },
    "EVI": {
      "mean": 0.68,
      "min": 0.41,
      "max": 0.83,
      "std_dev": 0.09
    }
  }
}
```

### Webhooks

For asynchronous processing and event notifications:

1. Register a webhook URL:

```
POST https://api.agriverse.example.com/v1/webhooks
```

```json
{
  "url": "https://your-application.example.com/webhooks/agriverse",
  "events": ["analysis.complete", "field.updated"],
  "secret": "your_webhook_secret"
}
```

2. Receive event notifications:

```json
{
  "event": "analysis.complete",
  "timestamp": "2025-04-15T14:32:10Z",
  "data": {
    "field_id": "12345",
    "analysis_id": "a1b2c3d4",
    "status": "success",
    "result_url": "https://api.agriverse.example.com/v1/analyses/a1b2c3d4"
  }
}
```

3. Verify webhook signatures:

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    computed_signature = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(computed_signature, signature)
```

### Batch Processing

For high-volume operations:

1. Submit batch job:

```
POST https://api.agriverse.example.com/v1/batch/satellite-analysis
```

```json
{
  "field_ids": ["12345", "67890", "abcde"],
  "indices": ["NDVI", "EVI"],
  "resolution": "high",
  "callback_url": "https://your-application.example.com/callbacks/batch-complete"
}
```

2. Check batch status:

```
GET https://api.agriverse.example.com/v1/batch/jobs/{batch_id}
```

3. Retrieve results when complete:

```
GET https://api.agriverse.example.com/v1/batch/jobs/{batch_id}/results
```

## SDK Usage

### Python SDK

#### Installation

```bash
pip install agriverse-sdk
```

#### Basic Usage

```python
import agriverse

# Initialize client
client = agriverse.Client(api_key="YOUR_API_KEY")

# Satellite imagery analysis
result = client.satellite.analyze_field(
    field_id="12345",
    indices=["NDVI", "EVI"],
    resolution="high"
)

# Weather forecast
forecast = client.weather.get_forecast(
    latitude=42.123,
    longitude=-71.456,
    days=7
)

# Field management
field = client.fields.create(
    name="South Field",
    geometry={
        "type": "Polygon",
        "coordinates": [[[lon1, lat1], [lon2, lat2], ... [lon1, lat1]]]
    },
    crop_type="corn",
    planting_date="2025-04-10"
)
```

#### Error Handling

```python
try:
    result = client.satellite.analyze_field(field_id="12345")
except agriverse.exceptions.AuthError:
    # Handle authentication errors
    print("Invalid API key")
except agriverse.exceptions.RateLimitError as e:
    # Handle rate limiting
    print(f"Rate limit exceeded. Retry after {e.retry_after} seconds")
except agriverse.exceptions.ResourceNotFoundError:
    # Handle not found errors
    print("Field not found")
except agriverse.exceptions.ApiError as e:
    # Handle other API errors
    print(f"API error: {e.code} - {e.message}")
```

### JavaScript SDK

#### Installation

```bash
npm install agriverse-sdk
```

#### Basic Usage

```javascript
const Agriverse = require('agriverse-sdk');

// Initialize client
const client = new Agriverse.Client({
  apiKey: 'YOUR_API_KEY'
});

// Satellite imagery analysis
async function analyzeField() {
  try {
    const result = await client.satellite.analyzeField({
      fieldId: '12345',
      indices: ['NDVI', 'EVI'],
      resolution: 'high'
    });
    
    console.log(`Average NDVI: ${result.indices.NDVI.mean}`);
    return result;
  } catch (error) {
    console.error('Error analyzing field:', error);
  }
}

// Weather forecast
async function getWeatherForecast() {
  const forecast = await client.weather.getForecast({
    latitude: 42.123,
    longitude: -71.456,
    days: 7
  });
  
  return forecast;
}
```

#### Error Handling

```javascript
try {
  const result = await client.satellite.analyzeField({
    fieldId: '12345'
  });
} catch (error) {
  if (error instanceof Agriverse.AuthError) {
    // Handle authentication errors
    console.error('Invalid API key');
  } else if (error instanceof Agriverse.RateLimitError) {
    // Handle rate limiting
    console.error(`Rate limit exceeded. Retry after ${error.retryAfter} seconds`);
  } else if (error instanceof Agriverse.ResourceNotFoundError) {
    // Handle not found errors
    console.error('Field not found');
  } else {
    // Handle other errors
    console.error(`API error: ${error.code} - ${error.message}`);
  }
}
```

## Advanced Integration Topics

### Pagination

For endpoints that return lists of items:

```
GET https://api.agriverse.example.com/v1/fields?limit=10&offset=20
```

Response includes pagination metadata:

```json
{
  "items": [/* array of fields */],
  "pagination": {
    "total": 45,
    "limit": 10,
    "offset": 20,
    "next": "https://api.agriverse.example.com/v1/fields?limit=10&offset=30",
    "previous": "https://api.agriverse.example.com/v1/fields?limit=10&offset=10"
  }
}
```

### Filtering and Sorting

Many list endpoints support filtering and sorting:

```
GET https://api.agriverse.example.com/v1/fields?crop_type=wheat&sort=-planting_date
```

### Partial Updates

Update specific fields using PATCH:

```
PATCH https://api.agriverse.example.com/v1/fields/12345
```

```json
{
  "crop_type": "corn",
  "planting_date": "2025-04-10"
}
```

### Versioning

APIs are versioned in the URL:

```
https://api.agriverse.example.com/v1/satellite-analysis
```

When new incompatible versions are released, the version number is incremented:

```
https://api.agriverse.example.com/v2/satellite-analysis
```

## Performance Optimization

### Caching

Implement caching for frequently used and infrequently changing data:

```python
import redis
import json

cache = redis.Redis()

def get_field_data(field_id):
    # Try to get from cache
    cached_data = cache.get(f"field:{field_id}")
    if cached_data:
        return json.loads(cached_data)
    
    # If not in cache, get from API
    field_data = client.fields.get(field_id)
    
    # Store in cache for 30 minutes
    cache.setex(
        f"field:{field_id}",
        1800,  # 30 minutes in seconds
        json.dumps(field_data)
    )
    
    return field_data
```

### Request Batching

Combine multiple requests into a single batch:

```python
# Instead of multiple individual requests
for field_id in field_ids:
    result = client.satellite.analyze_field(field_id=field_id)
    # Process result

# Use batch processing
batch_result = client.satellite.analyze_fields(field_ids=field_ids)
for field_id, result in batch_result.items():
    # Process result
```

### Compression

Enable compression for large requests and responses:

```python
import requests
import gzip
import json

def compressed_request(url, data, api_key):
    # Compress payload
    compressed_data = gzip.compress(json.dumps(data).encode('utf-8'))
    
    # Send request with compression headers
    response = requests.post(
        url,
        data=compressed_data,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
            'Content-Encoding': 'gzip',
            'Accept-Encoding': 'gzip'
        }
    )
    
    # Handle compressed response
    if response.headers.get('Content-Encoding') == 'gzip':
        return json.loads(gzip.decompress(response.content))
    else:
        return response.json()
```

## Error Handling and Logging

### Error Structure

API errors follow a standard format:

```json
{
  "error": {
    "code": "INVALID_FIELD_ID",
    "message": "The provided field ID is not valid",
    "details": {
      "field_id": "12345",
      "reason": "Field ID must be a UUID"
    }
  }
}
```

### Handling Transient Errors

Implement retry logic with exponential backoff:

```python
import time
import random

def retry_with_backoff(func, max_retries=5, base_delay=1, max_delay=60):
    retries = 0
    while True:
        try:
            return func()
        except (TimeoutError, ConnectionError) as e:
            if retries >= max_retries:
                raise e
            
            delay = min(max_delay, base_delay * (2 ** retries))
            jitter = random.uniform(0, 0.1 * delay)
            sleep_time = delay + jitter
            
            print(f"Retry {retries + 1}/{max_retries} after {sleep_time:.2f}s")
            time.sleep(sleep_time)
            retries += 1
```

### Comprehensive Logging

Implement detailed logging for debugging and monitoring:

```python
import logging
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agriverse-client")

def analyze_field(client, field_id):
    request_id = str(uuid.uuid4())
    logger.info(f"Starting analysis for field {field_id} (request_id: {request_id})")
    
    try:
        start_time = time.time()
        result = client.satellite.analyze_field(field_id=field_id)
        duration = time.time() - start_time
        
        logger.info(
            f"Analysis completed for field {field_id} "
            f"(request_id: {request_id}, duration: {duration:.2f}s)"
        )
        return result
    except Exception as e:
        logger.error(
            f"Analysis failed for field {field_id} "
            f"(request_id: {request_id}, error: {str(e)})",
            exc_info=True
        )
        raise
```

## Testing and Debugging

### Sandbox Environment

Use the sandbox environment for testing:

```python
client = agriverse.Client(
    api_key="SANDBOX_API_KEY",
    environment="sandbox"
)
```

The sandbox provides:
- Non-billing usage
- Test data sets
- Simulation capabilities
- Error condition testing

### Request/Response Logging

Enable debug logging to see API interactions:

```python
client = agriverse.Client(
    api_key="YOUR_API_KEY",
    debug=True
)
```

### Mock Responses

For unit testing, use the mock mode:

```python
client = agriverse.Client(
    api_key="YOUR_API_KEY",
    mock=True
)

# Client will return realistic mock responses without making actual API calls
result = client.satellite.analyze_field(field_id="12345")
```

## Qnnex Integration

### Acting as a QAP (Qnnex Application Provider)

If your application needs to discover and use Agriverse capabilities through the Qnnex network:

```python
from qnnex import QnnexClient

# Initialize Qnnex client
qnnex_client = QnnexClient(qap_id="YOUR_QAP_ID", private_key="YOUR_PRIVATE_KEY")

# Discover Agriverse capabilities
capabilities = qnnex_client.search(
    domain="agriculture",
    category="satellite_imagery"
)

# Select a capability
selected = qnnex_client.select(capability_id=capabilities[0].id)

# Initialize a transaction
transaction = qnnex_client.init(
    capability_id=selected.id,
    parameters={
        "field_id": "12345",
        "indices": ["NDVI"]
    }
)

# Confirm and execute
result = qnnex_client.confirm(transaction.id)
```

### Acting as a QPP (Qnnex Platform Provider)

If you're offering agricultural capabilities through the Qnnex network:

```python
from qnnex import QnnexProvider

# Initialize Qnnex provider
provider = QnnexProvider(
    qpp_id="YOUR_QPP_ID",
    private_key="YOUR_PRIVATE_KEY",
    callback_url="https://your-application.example.com/qnnex/callback"
)

# Register a capability
provider.register_capability(
    name="Crop Disease Detection",
    category="agricultural_ai",
    description="AI-powered detection of crop diseases from field images",
    version="1.0.3",
    parameters_schema={
        "type": "object",
        "properties": {
            "image_url": {
                "type": "string",
                "format": "url"
            },
            "crop_type": {
                "type": "string",
                "enum": ["wheat", "corn", "soybean", "rice"]
            }
        },
        "required": ["image_url"]
    }
)

# Handle Qnnex callbacks in your web application
def handle_qnnex_callback(request_data):
    # Verify the request
    if not provider.verify_request(request_data):
        return {"error": "Invalid request"}
    
    # Process based on action
    action = request_data.get("context", {}).get("action")
    
    if action == "search":
        return provider.respond_to_search(request_data)
    elif action == "select":
        return provider.respond_to_select(request_data)
    elif action == "init":
        # Process actual capability execution
        parameters = request_data.get("message", {}).get("order", {}).get("items", [])
        
        # Call your actual implementation
        result = your_disease_detection_function(parameters)
        
        return provider.respond_to_init(request_data, result)
    # ...other action handlers
```

## Reference Material

### API Status Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Success |
| 400 | Bad Request - Invalid parameters |
| 401 | Unauthorized - Missing or invalid API key |
| 403 | Forbidden - API key doesn't have permission |
| 404 | Not Found - Resource doesn't exist |
| 422 | Validation Error - Request validation failed |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error - Server-side error |
| 503 | Service Unavailable - Temporary outage |

### Common Error Codes

| Error Code | Description |
|------------|-------------|
| INVALID_API_KEY | The provided API key is invalid |
| EXPIRED_API_KEY | The API key has expired |
| RATE_LIMIT_EXCEEDED | Rate limit has been exceeded |
| INSUFFICIENT_PERMISSIONS | API key doesn't have required permissions |
| INVALID_PARAMETERS | The request contains invalid parameters |
| RESOURCE_NOT_FOUND | The requested resource doesn't exist |
| VALIDATION_ERROR | Request validation failed |
| INTERNAL_ERROR | An internal server error occurred |

### Support and Resources

- [Developer Portal](https://developers.agriverse.example.com)
- [API Reference](https://developers.agriverse.example.com/api-reference)
- [SDKs and Libraries](https://developers.agriverse.example.com/sdks)
- [Sample Applications](https://github.com/agriverse/examples)
- [Community Forum](https://community.agriverse.example.com)
- [Support Email](mailto:caas-support@agriverse.example.com)