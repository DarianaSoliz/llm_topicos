import time
import requests

# Configuración
API_KEY = "sk-155f28e94ba74c68931599e0b09eb0d3"  # Reemplaza con tu API key de veo3api.com
BASE_URL = "https://veo3api.com"

prompt = """Persona corriendo de unos monstruos en un bosque oscuro. La persona se ve asustada y los monstruos tienen ojos brillantes."""

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# Paso 1: Iniciar la generación del video
print("Iniciando generación de video...")
response = requests.post(
    f"{BASE_URL}/generate",
    headers=headers,
    json={
        "prompt": prompt,
        "model": "veo3-fast",
        "watermark": "veo"
    }
)

if response.status_code != 200:
    print(f"Error al iniciar generación: {response.status_code}")
    print(response.text)
    exit(1)

data = response.json()
task_id = data["data"]["task_id"]
print(f"Task ID: {task_id}")

# Paso 2: Esperar a que el video esté listo
print("Esperando a que el video se genere...")
while True:
    feed_response = requests.get(
        f"{BASE_URL}/feed?task_id={task_id}",
        headers=headers
    )
    
    if feed_response.status_code != 200:
        print(f"Error al verificar estado: {feed_response.status_code}")
        print(feed_response.text)
        exit(1)
    
    feed_data = feed_response.json()
    status = feed_data.get("data", {}).get("status", "")
    
    print(f"Estado: {status}")
    
    if status == "completed":
        video_url = feed_data["data"]["video_url"]
        print(f"Video listo: {video_url}")
        break
    elif status == "failed":
        print("Error: La generación del video falló")
        print(feed_data)
        exit(1)
    
    time.sleep(10)

# Paso 3: Descargar el video
print("Descargando video...")
video_response = requests.get(video_url)
with open("dialogue_example.mp4", "wb") as f:
    f.write(video_response.content)

print("Video guardado como dialogue_example.mp4")
