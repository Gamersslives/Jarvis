# test_api.py
import requests
import json

def test_deepseek_api(api_key):
    """Test DeepSeek API connection"""
    
    print("Testing DeepSeek API...")
    print(f"API Key: {api_key[:5]}...{api_key[-5:] if len(api_key) > 10 else 'too short'}")
    
    url = "https://api.deepseek.com/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "user", "content": "Say 'Hello' in one word"}
        ],
        "temperature": 0.1,
        "max_tokens": 10
    }
    
    try:
        print("📡 Sending request...")
        response = requests.post(url, headers=headers, json=data, timeout=10)
        
        print(f"📥 Status code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            answer = result['choices'][0]['message']['content']
            print(f"✅ Response: {answer}")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Timeout - server not responding")
    except requests.exceptions.ConnectionError:
        print("❌ Connection error - check internet")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    return False

if __name__ == "__main__":
    # Загрузи ключ из config.json
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
            api_key = config.get('api_key', '')
    except:
        api_key = input("Enter your DeepSeek API key: ")
    
    test_deepseek_api(api_key)