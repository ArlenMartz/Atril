"""Atril: editor de partituras dentro de Streamlit.

El editor (notación, sonido, exportaciones) corre en el navegador dentro del
componente `atril_component/`. Python solo guarda y borra las partituras en la
carpeta `partituras/` como archivos .json.

Para correrlo:  streamlit run app.py
"""

import json
import re
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

BASE = Path(__file__).parent
SCORES_DIR = BASE / "partituras"
SCORES_DIR.mkdir(exist_ok=True)

atril = components.declare_component("atril", path=str(BASE / "atril_component"))

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
EDITOR_HEIGHT = 900

st.set_page_config(page_title="Atril", page_icon="🎼", layout="wide")
st.markdown(
    """
    <style>
      header[data-testid="stHeader"], footer {display: none;}
      .block-container {padding: 0.5rem 0.75rem 0; max-width: 100%;}
      iframe {border: 0;}
    </style>
    """,
    unsafe_allow_html=True,
)


def load_library():
    """Todas las partituras guardadas, la más reciente primero."""
    items = []
    for f in SCORES_DIR.glob("*.json"):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        doc["id"] = f.stem
        items.append(doc)
    return sorted(items, key=lambda d: d.get("updated", 0), reverse=True)


def handle(msg):
    """Aplica una vez cada petición del editor (guardar o borrar)."""
    if not isinstance(msg, dict):
        return
    nonce = msg.get("nonce")
    if not nonce or nonce == st.session_state.get("ack"):
        return
    st.session_state.ack = nonce
    st.session_state.ack_error = None

    score_id = str(msg.get("id", ""))
    if not SAFE_ID.match(score_id):
        st.session_state.ack_error = "nombre de archivo no válido"
        return
    path = SCORES_DIR / f"{score_id}.json"
    try:
        if msg.get("action") == "save":
            path.write_text(json.dumps(msg.get("doc", {}), ensure_ascii=False), encoding="utf-8")
        elif msg.get("action") == "delete":
            path.unlink(missing_ok=True)
    except OSError as err:
        st.session_state.ack_error = f"no se pudo escribir el archivo ({err.strerror})"


# La respuesta del editor llega en session_state; se procesa antes de dibujarlo
# para que la biblioteca que recibe ya incluya el cambio.
handle(st.session_state.get("atril"))

atril(
    library=load_library(),
    ack=st.session_state.get("ack"),
    ack_error=st.session_state.get("ack_error"),
    height=EDITOR_HEIGHT,
    key="atril",
    default=None,
)
