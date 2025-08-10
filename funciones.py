import requests
from datetime import datetime, timedelta
import numpy as np

# Tasas de cambio de respaldo usadas si la API falla
TASAS_RESPALDO = {
    "USD": 1.0, "EUR": 0.85, "HNL": 24.7, "MXN": 17.2, "JPY": 149.5,
    "GBP": 0.79, "AUD": 1.52, "CAD": 1.36, "CHF": 0.88, "CNY": 7.24,
    "SEK": 10.8, "BRL": 5.0, "INR": 83.2, "KRW": 1340.0
}

# Diccionario que mapea períodos de tiempo a número de días para gráficos históricos
PERIODOS = {
    "1D": 1,
    "7D": 7, 
    "1M": 30,
    "3M": 90,
    "6M": 180,
    "1A": 365
}

MONEDAS = {
    "USD": "Dólar estadounidense",
    "EUR": "Euro", 
    "HNL": "Lempira hondureña",
    "MXN": "Peso mexicano",
    "JPY": "Yen japonés",
    "GBP": "Libra esterlina",
    "AUD": "Dólar australiano",
    "CAD": "Dólar canadiense",
    "CHF": "Franco suizo",
    "CNY": "Yuan chino",
    "SEK": "Corona sueca",
    "BRL": "Real brasileño",
    "INR": "Rupia india",
    "KRW": "Won surcoreano",
}

class CargadorDatos:
    """
    Clase encargada de obtener y almacenar las tasas de cambio actuales  y datos históricos simulados.
    Incluye un mecanismo de caché para evitar solicitudes repetidas en intervalos cortos.
    """

    def __init__(self):
        """
        Inicializa el cargador con una caché vacía y sin tasas actuales cargadas.
        """
        self.cache = {}
        self.tasas_actuales = None
        
    def obtener_tasas_actuales(self):
        """
        Obtiene las tasas de cambio actuales consultando una API pública.
        Si la conexión falla o la respuesta es inesperada, usa tasas de respaldo.

        Returns:
            dict: Diccionario con códigos de moneda como claves y tasas como valores.
        """
        try:
            # Usar API gratuita de exchangerate-api.com
            url = "https://api.exchangerate-api.com/v4/latest/USD"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if "rates" in data:
                self.tasas_actuales = data["rates"]
                print("✓ Tasas actualizadas correctamente")
                return self.tasas_actuales
            else:
                print("⚠ Estructura de respuesta inesperada, usando datos de respaldo")
                return TASAS_RESPALDO
                
        except requests.exceptions.RequestException as e:
            print(f"⚠ Error de conexión: {e}")
            print("Usando tasas de respaldo...")
            return TASAS_RESPALDO
        except Exception as e:
            print(f"⚠ Error inesperado: {e}")
            return TASAS_RESPALDO
    
    def obtener_historial(self, origen, destino, dias=7):
        """
        Obtiene el historial simulado de tasas de cambio para un par de monedas y período dado.

        Usa caché para evitar recalcular datos recientes.

        Args:
            origen (str): Código de moneda de origen (ej. 'USD').
            destino (str): Código de moneda destino (ej. 'EUR').
            dias (int): Número de días para el historial.

        Returns:
            tuple: Dos listas, una con fechas (datetime) y otra con valores (float) de la tasa.
        """
        # Verificar cache (válido por 30 minutos)
        cache_key = f"{origen}_{destino}_{dias}"
        
        if cache_key in self.cache:
            timestamp, data = self.cache[cache_key]
            if datetime.now() - timestamp < timedelta(minutes=30):
                return data
        
        try:
            # Para el historial, usaremos datos simulados basados en la tasa actual
            # ya que las APIs gratuitas de historial son limitadas
            print(f"Generando historial simulado para {origen} -> {destino}")
            resultado = self._generar_historial_realista(origen, destino, dias)
            self.cache[cache_key] = (datetime.now(), resultado)
            return resultado
                
        except Exception as e:
            print(f"Error al obtener historial: {e}")
            return self._generar_historial_realista(origen, destino, dias)
    
    def _generar_historial_realista(self, origen, destino, dias):
        """
        Genera datos de historial realistas basados en las tasas actuales

        Args:
            origen (str): Código de moneda origen.
            destino (str): Código de moneda destino.
            dias (int): Número de días para generar datos.

        Returns:
            tuple: Dos listas, fechas y valores simulados.
        """
        fechas = []
        valores = []
        
        # Obtener tasa actual
        if self.tasas_actuales:
            tasa_base = self.tasas_actuales.get(destino, 1.0) / self.tasas_actuales.get(origen, 1.0)
        else:
            tasa_base = TASAS_RESPALDO.get(destino, 1.0) / TASAS_RESPALDO.get(origen, 1.0)
        
        # Generar variaciones realistas
        np.random.seed(42) # Para consistencia
        
        for i in range(dias):
            fecha = datetime.today() - timedelta(days=dias-i-1)
            
            # Crear variación más realista basada en volatilidad típica de divisas
            if dias <= 7:
                volatilidad = 0.005 # 0.5% diario para períodos cortos
            elif dias <= 30:
                volatilidad = 0.008 # 0.8% para períodos medios
            else:
                volatilidad = 0.012 # 1.2% para períodos largos
            
            # Usar random walk con tendencia sutil
            if i == 0:
                valor = tasa_base
            else:
                cambio = np.random.normal(0, volatilidad)
                valor = valores[-1] * (1 + cambio)
            
            fechas.append(fecha)
            valores.append(valor)
        
        return fechas, valores

def convertir_divisas(cantidad, origen, destino, tasas):
    """
    Convierte una cantidad de dinero de una moneda origen a una moneda destino usando tasas dadas.

    Args:
        cantidad (float): Cantidad a convertir.
        origen (str): Código de moneda origen.
        destino (str): Código de moneda destino.
        tasas (dict): Diccionario con tasas de cambio.

    Returns:
        float or None: Resultado de la conversión o None si ocurre error (p.ej. tasa desconocida o división por cero).
    """
    try:
        return cantidad * tasas[destino] / tasas[origen]
    except (KeyError, ZeroDivisionError):
        return None
