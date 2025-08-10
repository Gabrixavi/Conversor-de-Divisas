import re

def extraer_codigo_moneda(texto):
    """Extrae el código de moneda del texto del combobox."""
    match = re.search(r'\(([^)]+)\)', texto)
    return match.group(1) if match else None

def validar_cantidad(cadena):
    """Valida que la cantidad sea un número válido positivo."""
    try:
        val = float(cadena)
        return val if val >= 0 else None
    except:
        return None
    
def lexer(cantidad_str, origen_str, destino_str):
    """
    Analizador léxico: devuelve lista de tokens con información para mostrar.
    """
    tokens = []
    linea = 1

    # Token cantidad
    tokens.append({
        "linea": linea,
        "tipo": "NUMERO",
        "valor": cantidad_str,
        "posicion": (0, len(cantidad_str))
    })

    # Token moneda origen
    cod_origen = extraer_codigo_moneda(origen_str)
    tokens.append({
        "linea": linea,
        "tipo": "MONEDA_ORIGEN",
        "valor": cod_origen,
        "posicion": (len(cantidad_str)+1, len(cantidad_str)+1+len(cod_origen) if cod_origen else 0)
    })

    # Token moneda destino
    cod_destino = extraer_codigo_moneda(destino_str)
    tokens.append({
        "linea": linea,
        "tipo": "MONEDA_DESTINO",
        "valor": cod_destino,
        "posicion": (len(cantidad_str)+1+len(cod_origen)+1 if cod_origen else 0, 
                     len(cantidad_str)+1+len(cod_origen)+1+len(cod_destino) if cod_destino else 0)
    })

    return tokens
