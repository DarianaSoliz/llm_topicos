import socket
import subprocess
import sys


def test_dns():
    """
    Test completo de DNS y conectividad
    """
    print("=" * 60)
    print("TEST DE DNS Y CONECTIVIDAD")
    print("=" * 60)
    print()

    # Test 1: DNS del sistema
    print("1️⃣ Probando DNS del sistema:")
    try:
        ip = socket.gethostbyname("open.tiktokapis.com")
        print(f"   ✅ DNS OK: open.tiktokapis.com → {ip}\n")
    except socket.gaierror as e:
        print(f"   ❌ DNS FALLA: {e}")
        print(
            f"   🔧 Ejecuta: Set-DnsClientServerAddress -InterfaceAlias 'Wi-Fi' -ServerAddresses ('8.8.8.8','8.8.4.4')\n"
        )

        # Intentar con DNS alternativo
        print("2️⃣ Probando con Google DNS (8.8.8.8):")
        try:
            result = subprocess.run(
                ["nslookup", "open.tiktokapis.com", "8.8.8.8"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            print(result.stdout)

            if "Address:" in result.stdout:
                print("   ✅ Google DNS funciona correctamente")
                print("   💡 SOLUCIÓN: Cambia tu DNS a 8.8.8.8\n")
            else:
                print("   ❌ Incluso Google DNS falla")
                print("   💡 Puede ser un problema de ISP o proxy corporativo\n")
        except Exception as e:
            print(f"   ❌ Error: {e}\n")
        return False

    # Test 2: Conectividad TCP
    print("2️⃣ Probando conexión TCP al puerto 443:")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((ip, 443))
        sock.close()

        if result == 0:
            print(f"   ✅ Puerto 443 (HTTPS) accesible\n")
        else:
            print(f"   ❌ Puerto 443 bloqueado (error: {result})")
            print(f"   💡 Firewall o antivirus puede estar bloqueando\n")
            return False
    except Exception as e:
        print(f"   ❌ Error TCP: {e}\n")
        return False

    # Test 3: HTTP Request con httpx
    print("3️⃣ Probando request HTTPS con httpx:")
    try:
        import httpx
        import asyncio

        async def test_http():
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://open.tiktokapis.com")
                return response.status_code

        status = asyncio.run(test_http())
        print(f"   ✅ HTTPS OK: Status {status}\n")
    except ImportError:
        print("   ⚠️  httpx no instalado, saltando test\n")
    except Exception as e:
        print(f"   ❌ HTTPS FALLA: {e}")
        print(f"   💡 Tipo de error: {type(e).__name__}\n")
        return False

    print("=" * 60)
    print("✅ TODOS LOS TESTS PASARON")
    print("=" * 60)
    print("\n💡 Tu conectividad a TikTok funciona correctamente.")
    print("   Si sigues teniendo error 403, es problema del token.")

    return True


if __name__ == "__main__":
    success = test_dns()
    sys.exit(0 if success else 1)
