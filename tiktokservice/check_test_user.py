import os
from dotenv import load_dotenv

load_dotenv()

def check_test_user():
    """
    Muestra información del token actual
    """
    token = os.getenv("TIKTOK_TOKEN")
    refresh_token = os.getenv("TIKTOK_REFRESH_TOKEN")
    
    if not token:
        print("❌ TIKTOK_TOKEN no configurado")
        return
    
    print("="*60)
    print("INFORMACIÓN DEL TOKEN ACTUAL")
    print("="*60)
    print()
    
    print(f"✅ Access Token: {token[:30]}...")
    print(f"✅ Refresh Token: {refresh_token[:30] if refresh_token else 'N/A'}...")
    print()
    
    # Extraer open_id del token si está disponible
    # (normalmente necesitas hacer una llamada a la API para obtenerlo)
    
    print("📋 SIGUIENTE PASO:")
    print()
    print("1. Ve a: https://developers.tiktok. com/apps")
    print("2. Tu app → 'Test Users' o 'Testing'")
    print("3. Verifica que tu cuenta de TikTok esté en la lista")
    print("4.  Si NO está, agrégala:")
    print("   • Click en 'Add Test User'")
    print("   • Ingresa tu @username de TikTok")
    print("   • Acepta la invitación en la app de TikTok")
    print()
    print("5. Después de agregar Test User, obtén un nuevo token:")
    print("   • Abre: http://localhost:8000/auth/tiktok/login")
    print("   • Autoriza con la MISMA cuenta que agregaste como Test User")
    print()
    print("6. Una vez autorizado, intenta subir el video nuevamente")
    print()
    
    print("⚠️  IMPORTANTE:")
    print("   • El token debe ser de la cuenta que es Test User")
    print("   • Si autorizaste con otra cuenta, NO funcionará")
    print("   • Debes volver a autorizar con la cuenta correcta")

if __name__ == "__main__":
    check_test_user()