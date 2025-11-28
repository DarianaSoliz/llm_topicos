import requests
import os
from dotenv import load_dotenv

load_dotenv()


def test_token_sync():
    """
    Test síncrono con requests (más estable en Windows)
    """
    token = os.getenv("TIKTOK_TOKEN")

    if not token:
        print("❌ TIKTOK_TOKEN no configurado")
        return

    print("=" * 60)
    print("TEST DE TOKEN CON REQUESTS (SYNC)")
    print("=" * 60)
    print()

    print(f"Token: {token[:30]}.. .\n")

    if token.startswith("act."):
        print("✅ Token tiene formato correcto\n")

    # Test 1: Conectividad
    print("🌐 Test 1: Conectividad...")
    try:
        response = requests.get("https://open.tiktokapis.com", timeout=10)
        print(f"✅ Conectividad OK: {response.status_code}\n")
    except Exception as e:
        print(f"❌ Error: {e}\n")
        return

    # Test 2: Token con API
    print("📤 Test 2: Probando token con Content Posting API.. .\n")

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
    }

    payload = {
        "post_info": {
            "title": "Test",
            "privacy_level": "SELF_ONLY",
            "disable_comment": True,
            "disable_duet": False,
            "disable_stitch": False,
            "video_cover_timestamp_ms": 1000,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": 1000,
            "chunk_size": 1000,
            "total_chunk_count": 1,
        },
    }

    try:
        response = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/video/init/",
            json=payload,
            headers=headers,
            timeout=30,
        )

        print(f"Status Code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}\n")
        print("Response Body:")
        print("=" * 60)
        print(response.text[:500])
        print("=" * 60)

        if response.status_code == 403:
            print("\n❌ ERROR 403: Token inválido o sin permisos")
            print("\n🔧 SOLUCIÓN:")
            print("1.  Obtén un token nuevo (puede haber expirado)")
            print("2. Ve a: http://localhost:8000/auth/tiktok/login")
            print("3. Verifica que Content Posting API esté habilitado")
        elif response.status_code == 200:
            print("\n✅✅✅ TOKEN VÁLIDO ✅✅✅")
            try:
                data = response.json()
                if "data" in data:
                    print(f"Publish ID: {data['data']. get('publish_id')}")
                elif "publish_id" in data:
                    print(f"Publish ID: {data.get('publish_id')}")
            except:
                pass
        else:
            print(f"\n⚠️ Status inesperado: {response.status_code}")

    except requests.exceptions.ConnectTimeout:
        print("\n❌ TIMEOUT: La API de TikTok tardó demasiado")
    except requests.exceptions.ConnectionError as e:
        print(f"\n❌ ERROR DE CONEXIÓN: {e}")
    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    test_token_sync()
