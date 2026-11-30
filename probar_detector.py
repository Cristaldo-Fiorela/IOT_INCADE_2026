"""Prueba del detector: ¿los lugares marcados salen bien como libres u ocupados?

Instalación (una vez):
    pip install ultralytics opencv-python

Uso:
    python probar_detector.py --imagen cuadro.png --lugares lugares.json
    python probar_detector.py --video estacionamiento.mp4 --lugares lugares.json
(--lugares acepta tanto lugares.json como el .csv exportado de makesense)

Genera en la carpeta "salida":
    - una imagen por cuadro analizado, con los lugares en verde (libre) o rojo (ocupado)
    - estados.csv con el estado de cada lugar en cada cuadro
"""
import argparse
import csv
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import cv2

CLASES_AUTO = [2, 3, 5, 7]  # clases de COCO: auto, moto, colectivo, camión


# ---------- lógica (no depende de YOLO) ----------

def leer_config(ruta):
    """Devuelve (ancho_ref, alto_ref, lugares). Acepta lugares.json o el CSV que exporta makesense.
    Con el CSV, los lugares se nombran A1, A2... ordenados de izquierda a derecha dentro de cada etiqueta."""
    if str(ruta).lower().endswith(".csv"):
        filas = list(csv.DictReader(open(ruta, encoding="utf-8-sig")))
        if not filas or "bbox_x" not in filas[0]:
            sys.exit(f"'{ruta}' no parece el CSV exportado de makesense (faltan las columnas bbox_x, bbox_y...).")
        lugares = []
        for zona in sorted({f["label_name"] for f in filas}):
            de_zona = sorted((f for f in filas if f["label_name"] == zona), key=lambda f: int(f["bbox_x"]))
            for n, f in enumerate(de_zona, 1):
                lugares.append({"id": f"{zona}{n}", "zona": zona, "x": int(f["bbox_x"]), "y": int(f["bbox_y"]),
                                "w": int(f["bbox_width"]), "h": int(f["bbox_height"])})
        return int(filas[0]["image_width"]), int(filas[0]["image_height"]), lugares

    cfg = json.load(open(ruta, encoding="utf-8"))
    if not isinstance(cfg, dict) or "lugares" not in cfg or "frame_ancho" not in cfg:
        sys.exit(f"'{ruta}' no es el lugares.json que armamos: tiene que traer las claves "
                 "'frame_ancho', 'frame_alto' y 'lugares'. Si tenés el CSV de makesense, "
                 "pasalo directo con --lugares archivo.csv")
    return cfg["frame_ancho"], cfg["frame_alto"], cfg["lugares"]


def cargar_lugares(ruta, zonas, excluir, ancho, alto):
    """Lee los lugares y los escala si el video no mide lo mismo que el cuadro de referencia."""
    ancho_ref, alto_ref, todos = leer_config(ruta)
    sx, sy = ancho / ancho_ref, alto / alto_ref
    if abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01:
        print(f"Aviso: el video mide {ancho}x{alto} y el cuadro de referencia "
              f"{ancho_ref}x{alto_ref}. Escalo las cajas.")
    return [
        {"id": l["id"], "x": l["x"] * sx, "y": l["y"] * sy, "w": l["w"] * sx, "h": l["h"] * sy}
        for l in todos
        if l["zona"] in zonas and l["id"] not in excluir
    ]


def base_del_auto(caja, fraccion):
    """Se queda con la parte de abajo del auto (ruedas y carrocería).
    Así el techo de un auto de adelante no 'ocupa' el lugar de atrás."""
    x1, y1, x2, y2 = caja
    return (x1, y2 - (y2 - y1) * fraccion, x2, y2)


def fraccion_cubierta(lugar, caja):
    """Qué parte del lugar queda tapada por la caja de un auto (0 a 1)."""
    x1, y1 = max(lugar["x"], caja[0]), max(lugar["y"], caja[1])
    x2 = min(lugar["x"] + lugar["w"], caja[2])
    y2 = min(lugar["y"] + lugar["h"], caja[3])
    return max(0, x2 - x1) * max(0, y2 - y1) / (lugar["w"] * lugar["h"])


def evaluar(lugares, autos, umbral, base):
    bases = [base_del_auto(a, base) for a in autos]
    return {
        l["id"]: max((fraccion_cubierta(l, b) for b in bases), default=0.0) >= umbral
        for l in lugares
    }


def suavizar(historial, tiempos, n):
    """Un lugar cambia de estado solo cuando el estado nuevo se repite n cuadros seguidos.
    Así un cuadro suelto donde YOLO no vio un auto no cuenta como salida.
    Devuelve (historial suavizado, eventos, cambios sin confirmar al final)."""
    ids = list(historial[0])
    actual = dict(historial[0])
    suave = [dict(actual)]
    eventos = []
    cuenta = {i: 0 for i in ids}
    desde = {}
    for k in range(1, len(historial)):
        for i in ids:
            if historial[k][i] != actual[i]:
                if cuenta[i] == 0:
                    desde[i] = tiempos[k]  # el evento se fecha en el primer cuadro distinto
                cuenta[i] += 1
                if cuenta[i] >= n:
                    actual[i] = historial[k][i]
                    cuenta[i] = 0
                    eventos.append((desde[i], i, "entrada" if actual[i] else "salida"))
            else:
                cuenta[i] = 0
        suave.append(dict(actual))
    pendientes = [(desde[i], i) for i in ids if cuenta[i] > 0]
    return suave, eventos, pendientes


def enviar(url, lugar, ocupado, ts):
    """Manda el estado de un lugar al webhook de n8n. Devuelve el código HTTP o el error."""
    cuerpo = json.dumps({"lugar": lugar, "ocupado": ocupado, "ts": ts.strftime("%Y-%m-%dT%H:%M:%S")}).encode()
    req = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # sin conexión, dirección mal escrita, etc.
        return str(e)


def dibujar(frame, lugares, estado, autos, titulo):
    out = frame.copy()
    for a in autos:
        cv2.rectangle(out, (int(a[0]), int(a[1])), (int(a[2]), int(a[3])), (255, 255, 255), 1)
    for l in lugares:
        color = (60, 60, 255) if estado[l["id"]] else (80, 220, 80)  # BGR: rojo / verde
        p1 = (int(l["x"]), int(l["y"]))
        p2 = (int(l["x"] + l["w"]), int(l["y"] + l["h"]))
        cv2.rectangle(out, p1, p2, color, 3)
        cv2.putText(out, l["id"], (p1[0], p1[1] - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    cv2.putText(out, titulo, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    return out


# ---------- lectura de cuadros ----------

def abrir_fuente(args):
    """Devuelve (ancho, alto, generador de (segundo, cuadro))."""
    if args.imagen:
        img = cv2.imread(args.imagen)
        if img is None:
            sys.exit(f"No pude abrir la imagen {args.imagen}")
        return img.shape[1], img.shape[0], iter([(0.0, img)])

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        sys.exit(f"No pude abrir el video {args.video}")
    ancho, alto = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if args.cada:
        indices = range(0, total, max(1, int(fps * args.cada)))
    elif args.cuadros > 1:
        indices = [round(i * (total - 1) / (args.cuadros - 1)) for i in range(args.cuadros)]
    else:
        indices = [0]

    def cuadros():
        for i in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if ok:
                yield i / fps, frame
        cap.release()

    return ancho, alto, cuadros()


# ---------- programa principal ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video")
    ap.add_argument("--imagen")
    ap.add_argument("--lugares", default="lugares.json")
    ap.add_argument("--zonas", default="A,B", help="filas a analizar (por defecto A,B)")
    ap.add_argument("--excluir", default="A1", help="lugares a saltear, separados por coma")
    ap.add_argument("--cuadros", type=int, default=6, help="cuántos cuadros repartidos en el video")
    ap.add_argument("--cada", type=float, help="en vez de --cuadros: uno cada N segundos de video")
    ap.add_argument("--conf", type=float, default=0.25, help="confianza mínima de YOLO")
    ap.add_argument("--umbral", type=float, default=0.30, help="cuánto del lugar tiene que estar tapado")
    ap.add_argument("--base", type=float, default=0.5, help="parte de abajo del auto que cuenta (0 a 1)")
    ap.add_argument("--modelo", default="yolov8n.pt", help="probá yolov8s.pt o yolov8m.pt si no ve autos chicos")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--confirmar", type=int, default=2,
                    help="cuántos cuadros seguidos tiene que repetirse un cambio para darlo por cierto")
    ap.add_argument("--webhook", help="URL del webhook de n8n; si la ponés, se envían los estados y eventos")
    ap.add_argument("--inicio", default="2026-01-01 08:00:00", help="hora simulada a la que arranca el video")
    ap.add_argument("--min-por-seg", type=float, default=15.0,
                    help="minutos simulados que representa cada segundo de video")
    ap.add_argument("--salida", default="salida")
    args = ap.parse_args()
    if bool(args.video) == bool(args.imagen):
        sys.exit("Indicá --video o --imagen (solo uno de los dos).")

    from ultralytics import YOLO  # se importa acá para que los errores de instalación se entiendan

    ancho, alto, cuadros = abrir_fuente(args)
    lugares = cargar_lugares(args.lugares, set(args.zonas.split(",")),
                             set(args.excluir.split(",")) - {""}, ancho, alto)
    if not lugares:
        sys.exit("No quedó ningún lugar para analizar: revisá --zonas y --excluir.")
    modelo = YOLO(args.modelo)

    salida = Path(args.salida)
    salida.mkdir(exist_ok=True)
    ids = [l["id"] for l in lugares]
    historial = []
    tiempos = []

    with open(salida / "estados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["segundo", "libres", "ocupados"] + ids)
        for n, (seg, frame) in enumerate(cuadros, 1):
            r = modelo.predict(frame, conf=args.conf, classes=CLASES_AUTO,
                               imgsz=args.imgsz, verbose=False)[0]
            autos = [tuple(float(v) for v in b) for b in r.boxes.xyxy.tolist()]
            estado = evaluar(lugares, autos, args.umbral, args.base)
            ocup = sum(estado.values())
            historial.append(estado)
            tiempos.append(seg)
            w.writerow([round(seg, 1), len(ids) - ocup, ocup] + [int(estado[i]) for i in ids])
            titulo = f"t={seg:.1f}s  libres={len(ids) - ocup}  ocupados={ocup}  autos detectados={len(autos)}"
            cv2.imwrite(str(salida / f"cuadro_{n:02d}_{seg:.1f}s.jpg"), dibujar(frame, lugares, estado, autos, titulo))
            print(f"[{n}] t={seg:6.1f}s  autos detectados={len(autos):2d}  ocupados={ocup:2d}  libres={len(ids) - ocup:2d}")

    if len(historial) > 2:
        inestables = [i for i in ids if sum(historial[k][i] != historial[k - 1][i] for k in range(1, len(historial))) >= 3]
        if inestables:
            print("Lugares que cambian de estado muchas veces (revisalos):", ", ".join(inestables))
    if len(historial) > 1:
        suave, eventos, pendientes = suavizar(historial, tiempos, args.confirmar)
        with open(salida / "estados_suavizado.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["segundo", "libres", "ocupados"] + ids)
            for t, est in zip(tiempos, suave):
                oc = sum(est.values())
                w.writerow([round(t, 1), len(ids) - oc, oc] + [int(est[i]) for i in ids])
        with open(salida / "eventos.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["segundo", "lugar", "tipo"])
            for t, i, tipo in eventos:
                w.writerow([round(t, 1), i, tipo])
        print(f"\nEventos (un cambio vale si se repite {args.confirmar} cuadros seguidos):")
        for t, i, tipo in eventos:
            print(f"  t={t:6.1f}s  {i:3s} {tipo}")
        if not eventos:
            print("  (ninguno)")
        if pendientes:
            print("Cambios sin confirmar al final del video:", ", ".join(f"{i} (desde t={t:.1f}s)" for t, i in pendientes))
        if args.webhook:
            inicio = datetime.fromisoformat(args.inicio)
            # primero el estado inicial (los lugares que ya estaban ocupados), después los eventos
            envios = [(tiempos[0], i, True) for i in ids if suave[0][i]]
            envios += sorted(((t, i, tipo == "entrada") for t, i, tipo in eventos), key=lambda e: e[0])
            print(f"\nEnviando {len(envios)} mensajes a {args.webhook}")
            errores = 0
            for t, i, ocupado in envios:
                ts = inicio + timedelta(minutes=t * args.min_por_seg)
                res = enviar(args.webhook, i, ocupado, ts)
                errores += res != 200
                print(f"  {ts:%H:%M}  {i:3s} {'ocupado' if ocupado else 'libre  '}  -> {res}")
            print(f"Enviados: {len(envios) - errores}  con error: {errores}")
        else:
            print("\n(Para mandar esto a n8n, agregá --webhook URL)")
    elif args.webhook:
        print("Con una imagen suelta no se envía nada: usá --video.")
    print(f"\nListo. Mirá las imágenes, estados.csv, estados_suavizado.csv y eventos.csv en la carpeta '{salida}'.")


if __name__ == "__main__":
    main()
