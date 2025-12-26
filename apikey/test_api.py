"""
Test Gemini API key and list available models using only Python standard library.
No external dependencies required - uses urllib instead of requests.
"""

import os
import json
import urllib.request
import urllib.error


def get_api_key():
    """Get API key from .env file or environment."""
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key:
        # Try to read from .env file manually
        try:
            with open(".env", "r") as f:
                for line in f:
                    if line.startswith("GOOGLE_API_KEY="):
                        api_key = line.split("=", 1)[1].strip()
                        # Remove quotes if present
                        api_key = api_key.strip('"').strip("'")
                        break
        except FileNotFoundError:
            pass
    
    return api_key


def list_models(api_key):
    """List all available Gemini models."""
    url = f"https://generativelanguage.googleapis.com/v1/models?key={api_key}"
    
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = response.read()
            return json.loads(data)
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.reason}"}
    except Exception as e:
        return {"error": str(e)}


def test_generation(api_key, model_name):
    """Test text generation with a specific model."""
    url = f"https://generativelanguage.googleapis.com/v1/models/{model_name}:generateContent?key={api_key}"
    
    payload = {
        "contents": [{
            "parts": [{
                "text": "Say 'Hello from Gemini!' in one sentence."
            }]
        }],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 100,
        }
    }
    
    try:
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = response.read()
            return json.loads(result)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else ''
        return {
            "error": f"HTTP {e.code}: {e.reason}",
            "status_code": e.code,
            "details": error_body[:200]
        }
    except Exception as e:
        return {"error": str(e)}


def main():
    """Main test function."""
    print("=" * 70)
    print("GEMINI API KEY TEST (Using REST API - Standard Library Only)")
    print("=" * 70)
    
    # Get API key
    api_key = get_api_key()
    
    if not api_key:
        print("\n❌ ERROR: GOOGLE_API_KEY not found.")
        print("Please set it in your .env file or environment variables.")
        return
    
    print(f"\n✓ API Key found: {api_key[:10]}...{api_key[-4:]}")
    
    # List available models
    print("\n" + "=" * 70)
    print("LISTING AVAILABLE MODELS")
    print("=" * 70)
    
    models_data = list_models(api_key)
    
    if "error" in models_data:
        print(f"\n❌ Error listing models: {models_data['error']}")
        if "401" in str(models_data.get('error', '')):
            print("💡 Your API key may be invalid.")
        elif "403" in str(models_data.get('error', '')):
            print("💡 Your API key may not have permission to access the API.")
        return
    
    if "models" not in models_data:
        print("\n❌ No models found in API response")
        print(f"Response: {json.dumps(models_data, indent=2)}")
        return
    
    # Categorize models
    generative_models = []
    embedding_models = []
    other_models = []
    
    for model in models_data.get("models", []):
        supported_methods = model.get("supportedGenerationMethods", [])
        
        if "generateContent" in supported_methods:
            generative_models.append(model)
        elif "embedContent" in supported_methods:
            embedding_models.append(model)
        else:
            other_models.append(model)
    
    # Display generative models
    if generative_models:
        print(f"\n📝 GENERATIVE MODELS ({len(generative_models)}):")
        print("-" * 70)
        for model in generative_models:
            print(f"\n  Model ID: {model.get('name', 'N/A')}")
            print(f"  Display Name: {model.get('displayName', 'N/A')}")
            desc = model.get('description', 'N/A')
            if len(desc) > 100:
                desc = desc[:97] + "..."
            print(f"  Description: {desc}")
            print(f"  Input Token Limit: {model.get('inputTokenLimit', 'N/A')}")
            print(f"  Output Token Limit: {model.get('outputTokenLimit', 'N/A')}")
            print(f"  Supported Methods: {', '.join(model.get('supportedGenerationMethods', []))}")
    
    # Display embedding models
    if embedding_models:
        print(f"\n\n🔢 EMBEDDING MODELS ({len(embedding_models)}):")
        print("-" * 70)
        for model in embedding_models:
            print(f"\n  Model ID: {model.get('name', 'N/A')}")
            print(f"  Display Name: {model.get('displayName', 'N/A')}")
            print(f"  Supported Methods: {', '.join(model.get('supportedGenerationMethods', []))}")
    
    # Display other models
    if other_models:
        print(f"\n\n🔧 OTHER MODELS ({len(other_models)}):")
        print("-" * 70)
        for model in other_models:
            print(f"\n  Model ID: {model.get('name', 'N/A')}")
            print(f"  Display Name: {model.get('displayName', 'N/A')}")
            print(f"  Supported Methods: {', '.join(model.get('supportedGenerationMethods', []))}")
    
    # Test generation with available models
    print("\n" + "=" * 70)
    print("CONNECTION TEST")
    print("=" * 70)
    print("\nTesting text generation...")
    
    if not generative_models:
        print("\n⚠  No generative models available to test.")
        return
    
    # Try the first few available generative models
    success = False
    for model in generative_models[:3]:  # Try up to 3 models
        model_id = model.get('name', '').replace('models/', '')
        
        if not model_id:
            continue
        
        print(f"\nAttempting with model: {model_id}...")
        
        result = test_generation(api_key, model_id)
        
        if "error" in result:
            error_msg = result['error']
            status_code = result.get('status_code', 'N/A')
            print(f"⚠  Failed (Status: {status_code}): {error_msg[:100]}")
            
            if result.get('details'):
                print(f"   Details: {result['details']}")
            
            if "quota" in str(error_msg).lower() or "429" in str(status_code):
                print("   💡 You may have exceeded your API quota.")
            elif "404" in str(status_code):
                print("   💡 Model not available.")
            continue
        
        # Extract the generated text
        try:
            generated_text = result['candidates'][0]['content']['parts'][0]['text']
            print(f"\n✓ Model: {model_id}")
            print(f"✓ Response: {generated_text}")
            
            print("\n" + "=" * 70)
            print("✅ SUCCESS: Gemini API key is working correctly!")
            print("=" * 70)
            success = True
            break
        except (KeyError, IndexError) as e:
            print(f"⚠  Unexpected response format: {e}")
            print(f"   Response: {json.dumps(result, indent=2)[:300]}")
            continue
    
    if not success:
        print("\n❌ All test models failed.")
        print("Your API key may not have access to any models or quota is exceeded.")
    
    print(f"\n\n{'=' * 70}")
    print("SUMMARY")
    print("=" * 70)
    print(f"Total models found: {len(models_data.get('models', []))}")
    print(f"  - Generative: {len(generative_models)}")
    print(f"  - Embedding: {len(embedding_models)}")
    print(f"  - Other: {len(other_models)}")


if __name__ == "__main__":
    main()
