import os
from pathlib import Path


def update_token_manual():
    """
    Actualiza manualmente el token en . env
    """
    print("=" * 60)
    print("ACTUALIZACIÓN MANUAL DEL TOKEN")
    print("=" * 60)
    print()

    # Solicitar tokens
    print("Pega el NUEVO access_token (debe empezar con 'act.'):")
    new_token = input("> ").strip()

    print("\nPega el NUEVO refresh_token (debe empezar con 'rft.'):")
    new_refresh = input("> ").strip()

    if not new_token.startswith("act."):
        print("\n❌ ERROR: El access_token debe empezar con 'act.'")
        return

    if not new_refresh.startswith("rft."):
        print("\n❌ ERROR: El refresh_token debe empezar con 'rft.'")
        return

    # Actualizar .env
    env_path = Path(".env")

    if not env_path.exists():
        print(f"\n❌ Archivo .env no existe en: {env_path. absolute()}")
        return

    # Leer . env
    with open(env_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # Actualizar tokens
    token_found = False
    refresh_found = False
    new_lines = []

    for line in lines:
        if line.strip().startswith("TIKTOK_TOKEN="):
            new_lines.append(f"TIKTOK_TOKEN={new_token}\n")
            token_found = True
            print(f"\n✅ TIKTOK_TOKEN actualizado")
        elif line.strip().startswith("TIKTOK_REFRESH_TOKEN="):
            new_lines.append(f"TIKTOK_REFRESH_TOKEN={new_refresh}\n")
            refresh_found = True
            print(f"✅ TIKTOK_REFRESH_TOKEN actualizado")
        else:
            new_lines.append(line)

    # Agregar si no existían
    if not token_found:
        new_lines.append(f"\nTIKTOK_TOKEN={new_token}\n")
        print(f"✅ TIKTOK_TOKEN agregado")

    if not refresh_found:
        new_lines.append(f"TIKTOK_REFRESH_TOKEN={new_refresh}\n")
        print(f"✅ TIKTOK_REFRESH_TOKEN agregado")

    # Escribir .env
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    print(f"\n✅ Archivo .env actualizado correctamente")
    print(f"\n📋 SIGUIENTE PASO:")
    print(f"   1.   Reinicia el servidor: python app/main. py")
    print(f"   2.  Prueba el upload")


if __name__ == "__main__":
    update_token_manual()
