r"""Detector en vivo: reproduce el video, marca los lugares, avisa a n8n y transmite la imagen para la web.

Instalación (la misma de probar_detector.py):
    pip install ultralytics opencv-python

Uso (los dos archivos .py tienen que estar en la misma carpeta):
    python detector_en_vivo.py --video MATERIAL\estacionamiento.mp4 --lugares MATERIAL\lugares.csv ^
        --webhook http://192.168.0.210:5678/webhook/garage-iot ^
        --reset-webhook http://192.168.0.210:5678/webhook/garage-reset

Después:
    - abrí http://localhost:5000 para ver el video con los lugares marcados
    - en la web, poné http://localhost:5000/video en NEXT_PUBLIC_STREAM_URL (archivo .env.local)
Para cortar: Ctrl+C.
"""
import argparse
import json
import queue
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

from probar_detector import CLASES_AUTO, cargar_lugares, enviar, evaluar

PAGINA = """<!doctype html><meta charset="utf-8"><title>Detector en vivo</title>
<body style="margin:0;background:#0f1419"><img src="/video" style="width:100%;max-height:100vh;object-fit:contain"></body>"""


class Compartido:
    """Datos que comparten el reproductor, el analizador y el servidor."""

    def __init__(self, fps):
        self.fps = fps
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.corriendo = True
        self.frame = None   # último cuadro sin dibujar (el que analiza YOLO)
        self.idx = -1       # número de cuadro dentro de la vuelta actual
        self.ciclo = 0      # cuántas veces arrancó el video
        self.estado = {}    # estado confirmado de cada lugar (True = ocupado)
        self.jpeg = None    # último cuadro dibujado, listo para transmitir
        self.version = 0


def post_json(url, cuerpo):
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return str(e)


def enviador(cola, args):
    """Manda los avisos a n8n en orden, sin frenar el video."""
    while True:
        tipo, lugar, ocupado, ts = cola.get()
        if tipo == "reset":
            if args.reset_webhook:
                print(f"\n--- video desde el principio: reinicio de la base -> {post_json(args.reset_webhook, {})}")
            else:
                print("\n--- video desde el principio (sin --reset-webhook: la base NO se reinicia)")
        elif args.webhook:
            print(f"  {ts:%H:%M}  {lugar:3s} {'ocupado' if ocupado else 'libre  '} -> {enviar(args.webhook, lugar, ocupado, ts)}")
        else:
            print(f"  {ts:%H:%M}  {lugar:3s} {'ocupado' if ocupado else 'libre  '} (sin --webhook: no se envía)")


class Analizador(threading.Thread):
    """Corre YOLO sobre el cuadro más reciente cada tanto y confirma los cambios de estado."""

    def __init__(self, comp, lugares, modelo, args, cola):
        super().__init__(daemon=True)
        self.comp, self.lugares, self.modelo, self.args, self.cola = comp, lugares, modelo, args, cola
        self.inicio = datetime.fromisoformat(args.inicio)
        self.ciclo, self.ultimo_idx = -1, -1
        self.confirmado, self.cuenta, self.desde = {}, {}, {}

    def hora(self, t):
        return self.inicio + timedelta(minutes=t * self.args.min_por_seg)

    def run(self):
        while self.comp.corriendo:
            with self.comp.lock:
                frame, idx, ciclo = self.comp.frame, self.comp.idx, self.comp.ciclo
            if frame is None or (ciclo == self.ciclo and idx == self.ultimo_idx):
                time.sleep(0.02)
                continue
            t0 = time.perf_counter()
            self.analizar(frame, idx, ciclo)
            resto = self.args.analizar_cada - (time.perf_counter() - t0)
            if resto > 0:
                time.sleep(resto)

    def analizar(self, frame, idx, ciclo):
        t = idx / self.comp.fps
        if ciclo != self.ciclo:  # arrancó una vuelta nueva del video: se empieza de cero
            self.ciclo = ciclo
            self.confirmado, self.cuenta, self.desde = {}, {}, {}
            self.cola.put(("reset", None, None, None))
        self.ultimo_idx = idx

        r = self.modelo.predict(frame, conf=self.args.conf, classes=CLASES_AUTO,
                                imgsz=self.args.imgsz, verbose=False)[0]
        autos = [tuple(float(v) for v in b) for b in r.boxes.xyxy.tolist()]
        est = evaluar(self.lugares, autos, self.args.umbral, self.args.base)

        if not self.confirmado:  # primer análisis de la vuelta: es el estado inicial
            self.confirmado = dict(est)
            self.cuenta = {i: 0 for i in est}
            for i, ocupado in est.items():
                if ocupado:
                    self.cola.put(("estado", i, True, self.hora(t)))
        else:
            for i, ocupado in est.items():
                if ocupado != self.confirmado[i]:
                    if self.cuenta[i] == 0:
                        self.desde[i] = t  # el cambio se fecha en el primer análisis distinto
                    self.cuenta[i] += 1
                    if self.cuenta[i] >= self.args.confirmar:
                        self.confirmado[i], self.cuenta[i] = ocupado, 0
                        self.cola.put(("estado", i, ocupado, self.hora(self.desde[i])))
                else:
                    self.cuenta[i] = 0
        with self.comp.lock:
            self.comp.estado = dict(self.confirmado)


def dibujar(frame, lugares, estado, hora, ancho_stream, calidad):
    out = frame.copy()
    for l in lugares:
        ocup = estado.get(l["id"])  # None = todavía sin analizar
        color = (150, 150, 150) if ocup is None else ((60, 60, 255) if ocup else (80, 220, 80))
        p1, p2 = (int(l["x"]), int(l["y"])), (int(l["x"] + l["w"]), int(l["y"] + l["h"]))
        cv2.rectangle(out, p1, p2, color, 3)
        cv2.putText(out, l["id"], (p1[0], p1[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    if estado:
        ocupados = sum(estado.values())
        titulo = f"{hora:%H:%M}   libres {len(estado) - ocupados}   ocupados {ocupados}"
        cv2.putText(out, titulo, (20, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 5)
        cv2.putText(out, titulo, (20, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    if out.shape[1] > ancho_stream:
        out = cv2.resize(out, (ancho_stream, round(out.shape[0] * ancho_stream / out.shape[1])))
    ok, buf = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, calidad])
    return buf.tobytes() if ok else None


def reproducir(comp, cap, lugares, args):
    """Lee el video a su velocidad, lo dibuja y lo publica."""
    inicio = datetime.fromisoformat(args.inicio)
    paso = 1.0 / (comp.fps * args.velocidad)
    siguiente = time.perf_counter()
    idx = 0
    vuelta_nueva = False
    while comp.corriendo:
        ok, frame = cap.read()
        if not ok:
            if args.sin_bucle:
                time.sleep(0.2)  # se queda mostrando el último cuadro
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            idx = 0
            vuelta_nueva = True
            continue
        with comp.lock:
            if vuelta_nueva:  # el cambio de vuelta, el cuadro y su número se publican juntos
                comp.ciclo += 1
                comp.estado = {}
                vuelta_nueva = False
            comp.frame, comp.idx, estado = frame, idx, dict(comp.estado)
        hora = inicio + timedelta(minutes=(idx / comp.fps) * args.min_por_seg)
        jpeg = dibujar(frame, lugares, estado, hora, args.ancho_stream, args.calidad)
        if jpeg:
            with comp.cond:
                comp.jpeg, comp.version = jpeg, comp.version + 1
                comp.cond.notify_all()
        idx += 1
        siguiente += paso
        espera = siguiente - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
        elif espera < -1:  # se atrasó mucho (YOLO o la PC no dan abasto): no intenta recuperar
            siguiente = time.perf_counter()


def crear_servidor(comp, host, puerto):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/video"):
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                version = -1
                try:
                    while comp.corriendo:
                        with comp.cond:
                            comp.cond.wait_for(lambda: comp.version != version or not comp.corriendo, timeout=2)
                            if comp.jpeg is None or comp.version == version:
                                continue
                            jpeg, version = comp.jpeg, comp.version
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
            elif self.path.startswith("/estado"):
                with comp.lock:
                    cuerpo = json.dumps({"ciclo": comp.ciclo, "cuadro": comp.idx, "estado": comp.estado}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(cuerpo)
            elif self.path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(PAGINA.encode())
            else:
                self.send_error(404)

    return ThreadingHTTPServer((host, puerto), Manejador)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True)
    ap.add_argument("--lugares", required=True, help="lugares.json o el .csv exportado de makesense")
    ap.add_argument("--zonas", default="A,B")
    ap.add_argument("--excluir", default="A1")
    ap.add_argument("--webhook", help="URL del webhook de n8n que recibe los estados (garage-iot)")
    ap.add_argument("--reset-webhook", help="URL del webhook de n8n que deja la base como al principio")
    ap.add_argument("--inicio", default="2026-01-01 08:00:00", help="hora simulada a la que arranca el video")
    ap.add_argument("--min-por-seg", type=float, default=15.0, help="minutos simulados por cada segundo de video")
    ap.add_argument("--confirmar", type=int, default=2, help="análisis seguidos que tiene que repetirse un cambio")
    ap.add_argument("--analizar-cada", type=float, default=0.5, help="segundos entre un análisis de YOLO y el siguiente")
    ap.add_argument("--velocidad", type=float, default=1.0, help="0.5 = el video va a la mitad (si YOLO no da abasto)")
    ap.add_argument("--sin-bucle", action="store_true", help="no repetir el video al terminar")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--umbral", type=float, default=0.30)
    ap.add_argument("--base", type=float, default=0.5)
    ap.add_argument("--modelo", default="yolov8n.pt")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=5000)
    ap.add_argument("--ancho-stream", type=int, default=1280)
    ap.add_argument("--calidad", type=int, default=75)
    args = ap.parse_args()

    from ultralytics import YOLO  # se importa acá para que los errores de instalación se entiendan

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        sys.exit(f"No pude abrir el video {args.video}")
    ancho, alto = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    lugares = cargar_lugares(args.lugares, set(args.zonas.split(",")),
                             set(args.excluir.split(",")) - {""}, ancho, alto)
    if not lugares:
        sys.exit("No quedó ningún lugar para analizar: revisá --zonas y --excluir.")

    modelo = YOLO(args.modelo)
    ok, primero = cap.read()  # una pasada de prueba para que el modelo arranque "caliente"
    if ok:
        modelo.predict(primero, conf=args.conf, classes=CLASES_AUTO, imgsz=args.imgsz, verbose=False)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    comp, cola = Compartido(fps), queue.Queue()
    threading.Thread(target=enviador, args=(cola, args), daemon=True).start()
    Analizador(comp, lugares, modelo, args, cola).start()
    servidor = crear_servidor(comp, args.host, args.puerto)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()

    print(f"{len(lugares)} lugares, video de {ancho}x{alto} a {fps:.0f} cuadros por segundo.")
    print(f"Video con los lugares marcados: http://localhost:{args.puerto}   (para la web: http://localhost:{args.puerto}/video)")
    print("Ctrl+C para cortar.")
    try:
        reproducir(comp, cap, lugares, args)
    except KeyboardInterrupt:
        print("\nCortado.")
    finally:
        comp.corriendo = False
        with comp.cond:
            comp.cond.notify_all()
        servidor.shutdown()


if __name__ == "__main__":
    main()
