from flask import Flask, redirect, url_for, render_template_string, request, jsonify
import requests
import threading
import time

app = Flask(__name__)

luces_controladas = []

class SemaforoController:
    def __init__(self, ip, id_unico):
        self.ip = ip
        if not self.ip.startswith("http"):
            self.ip = f"http://{self.ip}:5000"
        
        self.id = id_unico
        self.mode = "OFF"
        self.hilo = None
        
        self.MAP_RED = "1"
        self.MAP_GREEN = "3"
        self.MAP_YELLOW = "2"

    def ciclo_automatico(self, t_rojo, t_amarillo, t_verde):
        """Hilo independiente para este semáforo específico"""
        while self.mode == "AUTOMÁTICO":
            try:
                requests.get(f"{self.ip}/immediate/red", timeout=0.5)
                for _ in range(t_rojo * 2): 
                    if self.mode != "AUTOMÁTICO": return
                    time.sleep(0.5)

                requests.get(f"{self.ip}/immediate/green", timeout=0.5)
                for _ in range(t_verde * 2):
                    if self.mode != "AUTOMÁTICO": return
                    time.sleep(0.5)

                requests.get(f"{self.ip}/immediate/yellow", timeout=0.5)
                for _ in range(t_amarillo * 2):
                    if self.mode != "AUTOMÁTICO": return
                    time.sleep(0.5)
            except:
                print(f"Error conexión semáforo ID {self.id}")
                break

    def get_status(self):
        """Consulta el estado real del sensor"""
        try:
            r = requests.get(f"{self.ip}/status", timeout=0.3)
            code = r.text.strip()
            
            if code == self.MAP_RED: return "RED"
            if code == self.MAP_GREEN: return "GREEN"
            if code == self.MAP_YELLOW: return "YELLOW"
            
            s = code.lower()
            if "red" in s: return "RED"
            if "green" in s: return "GREEN"
            if "yellow" in s: return "YELLOW"
            return "OFF"
        except:
            return "OFFLINE"

    def set_manual(self, color):
        self.mode = "MANUAL"
        time.sleep(0.1)
        try: requests.get(f"{self.ip}/immediate/{color}", timeout=0.5)
        except: pass

    def set_auto(self, r, y, g):
        self.mode = "OFF"
        time.sleep(0.2) # Limpieza
        self.mode = "AUTOMÁTICO"
        self.hilo = threading.Thread(target=self.ciclo_automatico, args=(r, y, g))
        self.hilo.daemon = True
        self.hilo.start()

    def set_off(self):
        self.mode = "OFF"
        time.sleep(0.1)
        try: requests.get(f"{self.ip}/immediate/off", timeout=0.5)
        except: pass

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Control Multi-Semáforo</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background:#121212; color:white; text-align:center; margin:0; }
        
        /* BARRA SUPERIOR */
        .top-bar { background:#1f1f1f; padding:20px; box-shadow:0 0 15px black; margin-bottom:30px; }
        input[type="text"] { padding:10px; width:250px; border-radius:5px; border:none; text-align:center; }
        .btn-add { background:#00d2ff; padding:10px 20px; border:none; border-radius:5px; font-weight:bold; cursor:pointer; }
        
        /* GRILLA DE TARJETAS */
        .container { display: flex; flex-wrap: wrap; justify-content: center; gap: 20px; padding: 20px; }
        
        .card { background:#2c2c2c; width:300px; padding:20px; border-radius:15px; box-shadow:0 5px 15px rgba(0,0,0,0.5); position: relative; }
        .card h2 { color: #aaa; font-size: 16px; margin-top:0; }
        .ip-label { font-size: 12px; color: #555; margin-bottom: 10px; display:block;}
        
        /* SEMÁFORO VISUAL */
        .traffic-light { background:#111; width:100px; padding:10px; border-radius:15px; margin:10px auto; border: 2px solid #444; }
        .light { width:50px; height:50px; margin:8px auto; border-radius:50%; background:#333; transition: 0.2s; }
        
        /* ESTADOS */
        .red.on { background:#ff3333; box-shadow:0 0 25px #ff3333; }
        .yellow.on { background:#ffcc00; box-shadow:0 0 25px #ffcc00; }
        .green.on { background:#33ff33; box-shadow:0 0 25px #33ff33; }

        /* BOTONES */
        button { width:30%; padding:10px; margin:2px; border-radius:5px; border:none; font-weight:bold; cursor:pointer; font-size:12px; }
        .btn-red { background:#cc0000; color:white; }
        .btn-yellow { background:#e6b800; color:black; }
        .btn-green { background:#009900; color:white; }
        .btn-auto { background:#3498db; color:white; width: 95%; margin-top:10px;}
        .btn-off { background:#444; color:white; width: 95%; margin-top:5px;}
        
        .mode-text { font-weight:bold; color: #00eaff; }
    </style>
</head>
<body>

    <div class="top-bar">
        <h1>🚦 Centre de côntrole Quanser</h1>
        <form action="/add_light" method="POST">
            <input type="text" name="ip" placeholder="Ej: 192.168.2.XXX" required>
            <button class="btn-add">Ajouter feu de circulation</button>
        </form>
    </div>

    <div class="container">
        {% for light in lights %}
        <div class="card">
            <h2>ID: {{ light.id }}</h2>
            <span class="ip-label">{{ light.ip }}</span>
            <div>Modo: <span id="mode-{{ light.id }}" class="mode-text">{{ light.mode }}</span></div>

            <div class="traffic-light">
                <div id="led-red-{{ light.id }}" class="light red"></div>
                <div id="led-yellow-{{ light.id }}" class="light yellow"></div>
                <div id="led-green-{{ light.id }}" class="light green"></div>
            </div>

            <div>
                <a href="/control/{{ light.id }}/manual/red"><button class="btn-red">Rouge</button></a>
                <a href="/control/{{ light.id }}/manual/yellow"><button class="btn-yellow">Jaune</button></a>
                <a href="/control/{{ light.id }}/manual/green"><button class="btn-green">Vert</button></a>
            </div>
            
            <a href="/control/{{ light.id }}/auto"><button class="btn-auto">Automatique</button></a>
            <a href="/control/{{ light.id }}/off"><button class="btn-off">éteindre</button></a>
        </div>
        {% endfor %}
    </div>

    <script>
        function updateAllLights() {
            fetch('/get_all_status')
                .then(r => r.json())
                .then(data => {
                    data.forEach(light => {
                        // 1. Actualizar Texto Modo
                        let modeTxt = document.getElementById(`mode-${light.id}`);
                        if(modeTxt) modeTxt.innerText = light.mode;

                        // 2. Resetear luces
                        let r = document.getElementById(`led-red-${light.id}`);
                        let y = document.getElementById(`led-yellow-${light.id}`);
                        let g = document.getElementById(`led-green-${light.id}`);
                        
                        if(r) r.classList.remove('on');
                        if(y) y.classList.remove('on');
                        if(g) g.classList.remove('on');

                        // 3. Encender según estado real
                        if (light.active === 'RED' && r) r.classList.add('on');
                        if (light.active === 'YELLOW' && y) y.classList.add('on');
                        if (light.active === 'GREEN' && g) g.classList.add('on');
                    });
                });
        }
        setInterval(updateAllLights, 500);
    </script>
</body>
</html>
"""
@app.route("/")
def index():
    return render_template_string(HTML, lights=luces_controladas)

@app.route("/add_light", methods=["POST"])
def add_light():
    ip = request.form["ip"]
    nuevo_id = len(luces_controladas)
    nueva_luz = SemaforoController(ip, nuevo_id)
    luces_controladas.append(nueva_luz)
    return redirect(url_for("index"))

@app.route("/control/<int:lid>/manual/<color>")
def manual(lid, color):
    if lid < len(luces_controladas):
        luces_controladas[lid].set_manual(color)
    return redirect(url_for("index"))

@app.route("/control/<int:lid>/auto")
def auto(lid):
    if lid < len(luces_controladas):
        luces_controladas[lid].set_auto(5, 2, 5)
    return redirect(url_for("index"))

@app.route("/control/<int:lid>/off")
def off(lid):
    if lid < len(luces_controladas):
        luces_controladas[lid].set_off()
    return redirect(url_for("index"))

@app.route("/get_all_status")
def get_all_status():
    """Devuelve JSON con el estado de TODOS los semáforos para AJAX"""
    data = []
    for luz in luces_controladas:
        estado_real = luz.get_status()
        data.append({
            "id": luz.id,
            "mode": luz.mode,
            "active": estado_real
        })
    return jsonify(data)

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000, debug=True)