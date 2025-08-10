import tkinter as tk
from tkinter import ttk
import threading
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.widgets import Cursor

from funciones import CargadorDatos, convertir_divisas, PERIODOS
from parser import parsear_entrada

from lexer import lexer
from parser import parser
import json

class GraficoInteractivo:
    """
    Clase encargada de generar y actualizar un gráfico interactivo de tasas de cambio, utilizando matplotlib y embebido en una interfaz Tkinter.
    """
    def __init__(self, parent, cargador_datos):
        """
        Inicializa el gráfico interactivo para mostrar tasas de cambio.

        Args:
            parent (tk.Widget): Contenedor padre en Tkinter donde se colocará el gráfico.
            cargador_datos (CargadorDatos): Instancia para cargar datos históricos y tasas.
        """
        self.parent = parent
        self.cargador_datos = cargador_datos
        self.origen = "USD"
        self.destino = "EUR"
        self.periodo = "7D"
        self.crear_grafico()
        
    def crear_grafico(self):
        """
        Crea la figura, ejes, canvas de Matplotlib y barra de herramientas dentro del contenedor padre.
        Configura colores, estilos y conecta eventos para interacción con el gráfico.
        """
        # Crear figura con mejor configuración
        self.fig, self.ax = plt.subplots(figsize=(8, 5), dpi=100)
        self.fig.patch.set_facecolor('#f5f5f5')  # gris claro
        self.ax.set_facecolor('#f5f5f5')
        # Configurar  
        self.ax.tick_params(colors='#6a4c93', labelsize=9)  # morado claro
        for spine in self.ax.spines.values():
            spine.set_color('#b497bd')  # borde morado claro
        
        # Canvas y toolbar
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.parent)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Toolbar de navegación
        toolbar_frame = tk.Frame(self.parent, bg='#f5f5f5')
        toolbar_frame.pack(fill=tk.X)

        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.config(bg='#f5f5f5')
        self.toolbar.update()
        
        # Cursor interactivo
        self.cursor = Cursor(self.ax, useblit=True, color='#d080a0', linewidth=1)  # rosado suave

        # Conectar eventos
        self.canvas.mpl_connect('motion_notify_event', self.on_mouse_move)
        self.canvas.mpl_connect('button_press_event', self.on_click)
        
        # Etiqueta para mostrar valores
        self.info_label = tk.Label(self.parent, text="Pasa el mouse sobre el gráfico para ver detalles", 
                                  bg='#f5f5f5', fg='#6a4c93', font=('Segoe UI', 10))
        self.info_label.pack(pady=5)
        
        # Tooltip para datos al pasar el mouse
        self.tooltip = tk.Label(self.parent, bg="#f0e7f9", fg="#6a4c93", font=("Segoe UI", 9), relief=tk.SOLID, bd=1)
        self.tooltip.place_forget()
        
    def actualizar_grafico(self, origen, destino, periodo="7D"):
        """
        Actualiza el gráfico con los datos históricos de tasas de cambio para las monedas especificadas.

        Parámetros:
            origen (str): Código de la moneda de origen (ej. 'USD').
            destino (str): Código de la moneda de destino (ej. 'EUR').
            periodo (str): Clave del período a mostrar en el gráfico (ej. '7D', '1M').    
        """
        self.origen = origen
        self.destino = destino
        self.periodo = periodo
        
        # Limpiar gráfico
        self.ax.clear()
        self.ax.set_facecolor('#f5f5f5')
        
        # Obtener datos en hilo separado para no bloquear UI
        def cargar_datos():
            dias = PERIODOS.get(periodo, 7)
            fechas, valores = self.cargador_datos.obtener_historial(origen, destino, dias)

            # Actualizar en hilo principal
            self.parent.after(0, lambda: self._dibujar_grafico(fechas, valores))
        
        # Mostrar mensaje de carga
        self.ax.text(0.5, 0.5, "Cargando datos...", color="#6a4c93",
                    ha='center', va='center', fontsize=14, transform=self.ax.transAxes)
        self.canvas.draw()
        
        # Cargar datos en hilo separado
        threading.Thread(target=cargar_datos, daemon=True).start()
    
    def _dibujar_grafico(self, fechas, valores):
        """
        Dibuja el gráfico de líneas con los datos históricos de tasas.

        Args:
            fechas (list of datetime): Lista de fechas para el eje X.
            valores (list of float): Valores de tasa de cambio para el eje Y.
        """
        self.ax.clear()
        self.ax.set_facecolor('#f5f5f5')
        
        if not fechas or not valores:
            self.ax.text(0.5, 0.5, "No hay datos disponibles", color="#6a4c93",
                        ha='center', va='center', fontsize=14, transform=self.ax.transAxes)
        else:
             # Guardar datos para interactividad
            self.fechas_data = fechas
            self.valores_data = valores
            
            # Dibujar línea principal
            line = self.ax.plot(fechas, valores, color="#9c27b0", linewidth=2.5, 
                               marker='o', markersize=3, alpha=0.9)[0]
            
            # Área bajo la curva
            self.ax.fill_between(fechas, valores, alpha=0.15, color='#d080a0')
            
            # Configurar título y etiquetas
            self.ax.set_title(f"Historial {self.origen} → {self.destino} ({self.periodo})", 
                             color='#6a4c93', fontsize=13, fontweight='bold', pad=20)
            self.ax.set_ylabel("Tasa de Cambio", color='#6a4c93', fontsize=11)
            
            # Formatear fechas en eje X
            if len(fechas) > 0:
                if self.periodo in ["1D", "7D"]:
                    self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
                elif self.periodo in ["1M", "3M"]:
                    self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
                else:
                    self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%Y'))
            
            # Rotar etiquetas de fecha
            plt.setp(self.ax.xaxis.get_majorticklabels(), rotation=45)
            
            # Grid sutil
            self.ax.grid(True, color='#cfc7df', alpha=0.4, linestyle='--', linewidth=0.5)

            # Configurar colores de ejes
            self.ax.tick_params(colors='#6a4c93', labelsize=9)
            for spine in self.ax.spines.values():
                spine.set_color('#b497bd')
            
            # Estadísticas
            if valores:
                min_val, max_val = min(valores), max(valores)
                avg_val = sum(valores) / len(valores)
                cambio = ((valores[-1] - valores[0]) / valores[0]) * 100 if valores[0] != 0 else 0
                
                color_cambio = '#00ff88' if cambio >= 0 else '#ff4444'
                signo = '+' if cambio >= 0 else ''
                
                stats_text = f"Min: {min_val:.4f} | Max: {max_val:.4f} | Prom: {avg_val:.4f} | Cambio: {signo}{cambio:.2f}%"
                self.ax.text(0.02, 0.98, stats_text, transform=self.ax.transAxes,
                           color='#6a4c93', fontsize=9, verticalalignment='top',
                           bbox=dict(boxstyle='round,pad=0.5', facecolor='#e0d7f9', alpha=0.9))
        
        self.fig.tight_layout()
        self.canvas.draw()
    
    def on_mouse_move(self, event):
      """
      Evento que se activa al mover el mouse sobre el gráfico.
      
      Muestra un tooltip con la fecha y valor más cercano al cursor.

      Args:
            event: Evento de Matplotlib con datos del mouse.  
      """
      if event.inaxes == self.ax and hasattr(self, 'fechas_data') and self.fechas_data:
          x = event.xdata
          # Encontrar punto más cercano
          if x is not None:
                fecha_mouse = mdates.num2date(x)
                fecha_mouse = fecha_mouse.replace(tzinfo=None)  # Convertir a naive
                fechas_naive = [f.replace(tzinfo=None) for f in self.fechas_data]  # Todas naive
                
                # Buscar el índice más cercano
                distancias = [abs((fecha - fecha_mouse).total_seconds()) for fecha in fechas_naive]
                indice_mas_cercano = distancias.index(min(distancias))

                valor = self.valores_data[indice_mas_cercano]
                fecha = self.fechas_data[indice_mas_cercano]
                
                self.tooltip.config(text=f"{fecha.strftime('%Y-%m-%d')}: {valor:.2f}")
                # Ajustar posición para que no se salga de la ventana
                x_win = event.x
                y_win = event.y - 40
                if x_win + 150 > self.parent.winfo_width():
                    x_win = self.parent.winfo_width() - 160
                if y_win < 0:
                    y_win = event.y + 20
                self.tooltip.place(x=x_win, y=y_win)
          else:
                self.tooltip.place_forget()
      else:
          self.tooltip.place_forget()
    
    def on_click(self, event):
        """
        Evento que se activa al hacer clic en el gráfico.

        Con doble clic, reajusta los ejes para mostrar toda la información visible.

        Args:
            event: Evento de Matplotlib con datos del mouse.
        """
        if event.inaxes == self.ax and event.dblclick:
            # Doble click para resetear zoom
            self.ax.relim()
            self.ax.autoscale()
            self.canvas.draw()

class ConversorApp:
    """
    Clase principal que representa la aplicación de escritorio del conversor de divisas.
    Integra conversión, gráficos interactivos y análisis léxico/sintáctico de entradas.   
    """
    def __init__(self, root):
        """
        Inicializa la aplicación del conversor de divisas.

        Configura la ventana principal, estilos, widgets y carga los datos iniciales.

        Args:
            root (tk.Tk): Instancia principal de la ventana Tkinter.
        """
        self.root = root
        self.root.title("Conversor de Divisas Profesional")
        self.root.geometry("1200x800")
        self.root.configure(bg="#f5f5f5")  # fondo gris claro
        
        # Inicializar cargador de datos
        self.cargador_datos = CargadorDatos()
        self.tasas = {}
        
        self.setup_styles()
        self.crear_widgets()
        self.actualizar_datos()

    def setup_styles(self):
        """
        Configura los estilos y temas personalizados para los widgets ttk con paleta minimalista.
        """
        estilo = ttk.Style()
        estilo.theme_use("clam")
        
        bg_general = "#f5f5f5"           # Gris muy claro para fondos
        bg_panel = "#e0e0e0"             # Gris claro para paneles
        fg_texto = "#6a4c93"             # Morado claro elegante
        fg_secundario = "#d080a0"        # Rosado suave para detalles
        fg_info = "#b47ead"              # Otro morado para info
        
        estilo.configure("TLabel", background=bg_general, foreground=fg_texto, font=("Segoe UI", 11))
        estilo.configure("Title.TLabel", background=bg_general, foreground=fg_secundario, font=("Segoe UI", 18, "bold"))
        estilo.configure("Result.TLabel", background=bg_general, foreground="#9c27b0", font=("Segoe UI", 16, "bold"))
        
        estilo.configure("TButton", background=bg_panel, foreground=fg_texto, font=("Segoe UI", 10, "bold"), padding=8, borderwidth=0)
        estilo.map("TButton",
                  background=[('active', "#d4a5f4"), ('!active', bg_panel)],
                  foreground=[('active', 'white'), ('!active', fg_texto)])
        
        estilo.configure("TCombobox",
                         fieldbackground=bg_panel, background=bg_panel,
                         foreground=fg_texto, font=("Segoe UI", 11),
                         bordercolor="#b497bd", lightcolor="#b497bd", darkcolor="#b497bd")
        
        estilo.configure("TEntry",
                         fieldbackground=bg_panel,
                         foreground=fg_texto,
                         font=("Segoe UI", 12),
                         bordercolor="#b497bd", lightcolor="#b497bd", darkcolor="#b497bd")

    def crear_widgets(self):
        """
        Crea y posiciona los widgets principales en la interfaz gráfica.

        Incluye campos para ingresar cantidad, selección de monedas origen y destino,
        botón para intercambiar monedas, resultado de conversión, selección de período para gráfico,
        botón para mostrar análisis y el panel del gráfico interactivo.
        """
        bg_general = "#f5f5f5"
        bg_panel = "#e0e0e0"
        fg_texto = "#6a4c93"
        fg_result = "#9c27b0"
        fg_info = "#b47ead"

        # Panel principal
        main_frame = tk.Frame(self.root, bg=bg_general)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Panel izquierdo (controles)
        panel_izq = tk.Frame(main_frame, bg=bg_general, width=320)
        panel_izq.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 15))
        panel_izq.pack_propagate(False)
        
        # Título
        ttk.Label(panel_izq, text="💱 Conversor de Divisas", style="Title.TLabel").pack(pady=(0, 25))
        
        # Cantidad
        cantidad_frame = tk.Frame(panel_izq, bg=bg_general)
        cantidad_frame.pack(fill=tk.X, pady=(0, 15))
        ttk.Label(cantidad_frame, text="Cantidad:").pack(anchor=tk.W, pady=(0, 5))
        self.entrada_cantidad = tk.StringVar(value="1")
        entry_cantidad = ttk.Entry(cantidad_frame, textvariable=self.entrada_cantidad, font=("Segoe UI", 14), justify="center")
        entry_cantidad.pack(fill=tk.X, ipady=8)
        self.entrada_cantidad.trace_add("write", self.actualizar_conversion)
        
        # Moneda origen
        origen_frame = tk.Frame(panel_izq, bg=bg_general)
        origen_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(origen_frame, text="De:").pack(anchor=tk.W, pady=(0, 5))
        from funciones import TASAS_RESPALDO
        from funciones import MONEDAS
        self.lista_monedas = [f"{nombre} ({codigo})" for codigo, nombre in MONEDAS.items()]
        self.combo_origen = ttk.Combobox(origen_frame, values=self.lista_monedas, state="readonly", font=("Segoe UI", 11))
        self.combo_origen.pack(fill=tk.X, ipady=5)
        self.combo_origen.set("Dólar estadounidense (USD)")
        self.combo_origen.bind("<<ComboboxSelected>>", self.actualizar_conversion)
        
        # Botón intercambiar
        btn_intercambiar = ttk.Button(panel_izq, text="⇄ Intercambiar", command=self.intercambiar_monedas)
        btn_intercambiar.pack(fill=tk.X, pady=10)
        
        # Moneda destino
        destino_frame = tk.Frame(panel_izq, bg=bg_general)
        destino_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(destino_frame, text="A:").pack(anchor=tk.W, pady=(0, 5))
        self.combo_destino = ttk.Combobox(destino_frame, values=self.lista_monedas, state="readonly", font=("Segoe UI", 11))
        self.combo_destino.pack(fill=tk.X, ipady=5)
        self.combo_destino.set("Euro (EUR)")
        self.combo_destino.bind("<<ComboboxSelected>>", self.actualizar_conversion)
        
        # Marco para el resultado
        resultado_frame = tk.Frame(panel_izq, bg="#f0e7f9", relief=tk.RAISED, bd=2)
        resultado_frame.pack(fill=tk.X, pady=(0, 20), padx=5)
        
        ttk.Label(resultado_frame, text="Resultado:", background="#f0e7f9").pack(pady=(10, 5))
        
        self.etiqueta_resultado = tk.Label(resultado_frame, text="1.00 EUR", bg="#f0e7f9", fg=fg_result, font=("Segoe UI", 18, "bold"), wraplength=280)
        self.etiqueta_resultado.pack(pady=(0, 5))
        
        # Información adicional
        self.info_conversion = tk.Label(resultado_frame, text="1 USD = 0.85 EUR", bg="#f0e7f9", fg=fg_info, font=("Segoe UI", 11))
        self.info_conversion.pack(pady=(0, 10))
        
        # Separador
        separator = tk.Frame(panel_izq, height=2, bg="#b497bd")
        separator.pack(fill=tk.X, pady=20)
        
        # Período de tiempo
        periodo_frame = tk.Frame(panel_izq, bg=bg_general)
        periodo_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(periodo_frame, text="📊 Período del gráfico:").pack(anchor=tk.W, pady=(0, 5))
        self.combo_periodo = ttk.Combobox(periodo_frame, values=list(PERIODOS.keys()), state="readonly", font=("Segoe UI", 11))
        self.combo_periodo.pack(fill=tk.X, ipady=5)
        self.combo_periodo.set("7D")
        self.combo_periodo.bind("<<ComboboxSelected>>", self.cambiar_periodo)
        
        # Botón para mostrar análisis léxico y sintáctico en ventana aparte
        btn_mostrar_analisis = ttk.Button(panel_izq, text="Mostrar Análisis", command=self.mostrar_analisis)
        btn_mostrar_analisis.pack(fill=tk.X, pady=10)
        
        # Panel derecho (gráfico)
        panel_der = tk.Frame(main_frame, bg=bg_general)
        panel_der.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Crear gráfico interactivo
        self.grafico = GraficoInteractivo(panel_der, self.cargador_datos)
        
        self.actualizar_datos()

    def intercambiar_monedas(self):
        """
        Intercambia las monedas seleccionadas en los combobox origen y destino.

        Actualiza la conversión y el gráfico para reflejar el cambio.
        """
        origen = self.combo_origen.get()
        destino = self.combo_destino.get()
        
        self.combo_origen.set(destino)
        self.combo_destino.set(origen)
        
        self.actualizar_conversion()
        self.actualizar_datos()

    def actualizar_conversion(self, *args):
        """
        Actualiza la conversión mostrada basado en la cantidad y monedas seleccionadas.

        Valida la cantidad, obtiene las tasas actuales y calcula el resultado.

        Args:
            *args: Argumentos variables (usados para vinculación con eventos).
        """
        cantidad_str = self.entrada_cantidad.get()
        origen_str = self.combo_origen.get()
        destino_str = self.combo_destino.get()

        cantidad, origen, destino = parsear_entrada(cantidad_str, origen_str, destino_str)

        if cantidad is None:
            # Resultado principal
            self.etiqueta_resultado.config(text="Cantidad inválida")
            self.info_conversion.config(text="")
            return

        if not self.tasas:
            self.etiqueta_resultado.config(text="Cargando tasas...")
            return

        resultado = convertir_divisas(cantidad, origen, destino, self.tasas)
        if resultado is None:
            self.etiqueta_resultado.config(text="Error en conversión")
            self.info_conversion.config(text="")
            return

        self.etiqueta_resultado.config(text=f"{resultado:.4f} {destino}")
        tasa_actual = self.tasas[destino] / self.tasas[origen]
        self.info_conversion.config(text=f"1 {origen} = {tasa_actual:.4f} {destino}")

    def cambiar_periodo(self, event):
        """
        Evento que se activa al cambiar el período seleccionado para el gráfico.

        Actualiza el gráfico con el nuevo período.

        Args:
            event (tk.Event): Evento de selección del combobox.
        """
        self.actualizar_grafico()

    def actualizar_grafico(self):
        """
        Actualiza el gráfico de historial de tasas de cambio.

        Obtiene los códigos de moneda del combobox y solicita al gráfico interactivo que actualice su contenido según el período seleccionado.
        """
        origen = self.combo_origen.get()
        destino = self.combo_destino.get()
        periodo = self.combo_periodo.get()
        from lexer import extraer_codigo_moneda
        cod_origen = extraer_codigo_moneda(origen)
        cod_destino = extraer_codigo_moneda(destino)
        self.grafico.actualizar_grafico(cod_origen, cod_destino, periodo)

    def actualizar_datos(self):
        """
        Carga las tasas de cambio actuales en un hilo separado para no bloquear la interfaz.

        Una vez cargadas, actualiza la conversión y el gráfico en la interfaz principal.
        """
        def hilo_carga():
            # Recargar tasas
            self.tasas = self.cargador_datos.obtener_tasas_actuales()
            self.root.after(0, self.actualizar_conversion)
            self.root.after(0, self.actualizar_grafico)
        threading.Thread(target=hilo_carga, daemon=True).start()
    
    def mostrar_analisis(self):
        """
        Muestra una nueva ventana con el resultado del análisis léxico y sintáctico de la entrada actual.
        Utiliza lexer y parser personalizados para mostrar tokens y el árbol sintáctico.
        """
        cantidad_str = self.entrada_cantidad.get()
        origen_str = self.combo_origen.get()
        destino_str = self.combo_destino.get()
        tokens = lexer(cantidad_str, origen_str, destino_str)
        resultado, arbol = parser(tokens)
        VentanaAnalisis(self.root, tokens, resultado, arbol) 

class VentanaAnalisis(tk.Toplevel):
    """
    Ventana secundaria que despliega el análisis léxico y sintáctico en dos secciones: tokens encontrados y árbol sintáctico.
    """
    def __init__(self, master, tokens, resultado, arbol):
        """
        Inicializa la ventana de detalle para mostrar el análisis léxico y sintáctico.

        Args:
            master (tk.Widget): Ventana o frame padre sobre el cual se construye esta ventana.
            tokens (list of dict): Lista de tokens, donde cada token es un diccionario con claves como 'linea', 'tipo' y 'valor'.
            resultado (str): Resultado textual del análisis sintáctico.
            arbol (dict): Árbol sintáctico representado como un diccionario que será mostrado en formato JSON.
        """
        super().__init__(master)
        self.title("Detalle del Analizador Léxico y Sintáctico")
        self.geometry("700x500")
        self.configure(bg="#f5f5f5")

        fg_texto = "#6a4c93"
        bg_text = "#f0e7f9"

        ttk.Label(self, text="Analizador Léxico:", style="Title.TLabel").pack(pady=(10, 0))
        self.text_lexer = tk.Text(self, height=10, bg=bg_text, fg=fg_texto, font=("Consolas", 10))
        self.text_lexer.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        for t in tokens:
            linea = t.get('linea', 'N/A')
            tipo = t.get('tipo', 'N/A')
            valor = t.get('valor', 'N/A')

            self.text_lexer.insert(tk.END, f"Línea {linea} | Tipo: {tipo} | Valor: {valor}\n")

        ttk.Label(self, text="Analizador Sintáctico:", style="Title.TLabel").pack(pady=(10, 0))
        self.text_parser = tk.Text(self, height=10, bg=bg_text, fg=fg_texto, font=("Consolas", 10))
        self.text_parser.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.text_parser.insert(tk.END, f"Resultado: {resultado}\nÁrbol sintáctico:\n{json.dumps(arbol, indent=4)}")

        btn_cerrar = ttk.Button(self, text="Cerrar", command=self.destroy)
        btn_cerrar.pack(pady=10)

def main():
    root = tk.Tk()
    app = ConversorApp(root)
    
    # Manejar cierre de ventana
    def on_closing():
        root.quit()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
