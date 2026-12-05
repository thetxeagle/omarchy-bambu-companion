"""Model identities used by the printer cards."""

MODELS = {
    "N1": "A1 Mini", "N2S": "A1", "N9": "A2L",
    "C11": "P1P", "C12": "P1S", "N7": "P2S", "N11": "P3C",
    "BL-P002": "X1", "BL-P001": "X1 Carbon", "C13": "X1E", "N6": "X2D",
    "O1S": "H2S", "O1D": "H2D", "O1E": "H2D Pro", "O1C": "H2C",
    "O1C2": "H2C", "N10": "H3C",
}

PREFIXES = {
    "030": "N1", "039": "N2S", "26A": "N9",
    "01S": "C11", "01P": "C12", "22E": "N7", "331": "N11",
    "03W": "C13", "20P": "N6", "31B": "O1C2", "32X": "N10",
}

ALIASES = {"A1MINI": "N1", "N2": "N2S", "X1C": "BL-P001",
           "H2DPRO": "O1E", "O2D": "O1E"}


def model_code(value):
    if not isinstance(value, str):
        return ""
    name = value.strip().upper().removeprefix("BAMBU LAB ")
    if name in MODELS:
        return name
    canonical = next((code for code, label in MODELS.items() if label.upper() == name), "")
    return canonical or ALIASES.get(name, "")


def reported_model(data):
    if not isinstance(data, dict) or data.get("command") != "get_version":
        return ""
    modules = data.get("module")
    if not isinstance(modules, list):
        return ""
    for module in modules:
        if isinstance(module, dict) and module.get("name") == "ota":
            return model_code(module.get("product_name"))
    return ""


def printer_identity(code):
    return {"model": code, "modelName": MODELS.get(code, ""), "cameraAvailable": code == "O1S"}
