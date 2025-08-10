from lexer import validar_cantidad, extraer_codigo_moneda

def parsear_entrada(cantidad_str, moneda_origen_str, moneda_destino_str):
    """
    Parsear la entrada y devolver (cantidad, código_origen, código_destino)
    o (None, None, None) si es inválida.
    """
    cantidad = validar_cantidad(cantidad_str)
    origen = extraer_codigo_moneda(moneda_origen_str)
    destino = extraer_codigo_moneda(moneda_destino_str)
    
    if cantidad is not None and origen and destino:
        return cantidad, origen, destino
    return None, None, None

def parser(tokens):
    """
    Analizador sintáctico simple que recibe tokens y devuelve:
    - resultado (texto)
    - árbol sintáctico (dict)
    """
    try:
        cantidad = float(tokens[0]['valor'])
        origen = tokens[1]['valor']
        destino = tokens[2]['valor']

        # Árbol sintáctico
        arbol = {
            "raiz": "CONVERSION",
            "nodos": {
                "cantidad": cantidad,
                "origen": origen,
                "destino": destino
            }
        }

        resultado = f"Convertir {cantidad} {origen} a {destino}"
        return resultado, arbol

    except Exception as e:
        return f"Error de análisis sintáctico: {str(e)}", {}
