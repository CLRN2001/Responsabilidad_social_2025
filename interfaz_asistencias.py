# interfaz_asistencias.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from gestor import GestorAsistencias
from huellero_uareu import HuelleroUareU

class InterfazAsistencias:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Asistencias - U.are.U 4500")
        self.root.geometry("800x600")
        
        self.gestor = GestorAsistencias("escuela.db")
        self.huellero = HuelleroUareU()
        
        self.crear_interfaz()
    
    def crear_interfaz(self):
        # Notebook para pestañas
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Pestaña 1: Enrolamiento
        frame_enrolar = ttk.Frame(notebook)
        notebook.add(frame_enrolar, text="Enrolar Estudiante")
        self.crear_pestaña_enrolar(frame_enrolar)
        
        # Pestaña 2: Registro de Asistencia
        frame_asistencia = ttk.Frame(notebook)
        notebook.add(frame_asistencia, text="Registrar Asistencia")
        self.crear_pestaña_asistencia(frame_asistencia)
        
        # Pestaña 3: Consultas
        frame_consultas = ttk.Frame(notebook)
        notebook.add(frame_consultas, text="Consultas")
        self.crear_pestaña_consultas(frame_consultas)
    
    def crear_pestaña_enrolar(self, frame):
        # Campos de entrada
        ttk.Label(frame, text="Nombre:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
        self.entry_nombre = ttk.Entry(frame, width=30)
        self.entry_nombre.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(frame, text="Apellido:").grid(row=1, column=0, padx=10, pady=10, sticky='w')
        self.entry_apellido = ttk.Entry(frame, width=30)
        self.entry_apellido.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(frame, text="DNI:").grid(row=2, column=0, padx=10, pady=10, sticky='w')
        self.entry_dni = ttk.Entry(frame, width=30)
        self.entry_dni.grid(row=2, column=1, padx=10, pady=10)
        
        # Botón para capturar huella
        btn_capturar = ttk.Button(frame, text="Capturar Huella", 
                                   command=self.capturar_huella_enrolar)
        btn_capturar.grid(row=3, column=0, columnspan=2, pady=20)
        
        self.label_huella = ttk.Label(frame, text="Huella no capturada", foreground="red")
        self.label_huella.grid(row=4, column=0, columnspan=2)
        
        # Botón para guardar
        btn_guardar = ttk.Button(frame, text="Guardar Estudiante", 
                                 command=self.guardar_estudiante)
        btn_guardar.grid(row=5, column=0, columnspan=2, pady=20)
    
    def crear_pestaña_asistencia(self, frame):
        ttk.Label(frame, text="Coloque el dedo en el lector para registrar asistencia", 
                 font=('Arial', 14)).pack(pady=30)
        
        btn_registrar = ttk.Button(frame, text="Registrar Asistencia", 
                                   command=self.registrar_asistencia_huella,
                                   width=30)
        btn_registrar.pack(pady=20)
        
        # Área de texto para mostrar registros
        self.text_registros = tk.Text(frame, height=15, width=70)
        self.text_registros.pack(pady=20, padx=20)
    
    def crear_pestaña_consultas(self, frame):
        # Lista de alumnos
        ttk.Label(frame, text="Alumnos Registrados:", font=('Arial', 12)).pack(pady=10)
        
        self.tree_alumnos = ttk.Treeview(frame, columns=('ID', 'Nombre', 'DNI', 'Inasistencias'), 
                                         show='headings', height=15)
        self.tree_alumnos.heading('ID', text='ID')
        self.tree_alumnos.heading('Nombre', text='Nombre Completo')
        self.tree_alumnos.heading('DNI', text='DNI')
        self.tree_alumnos.heading('Inasistencias', text='Inasistencias')
        
        self.tree_alumnos.column('ID', width=50)
        self.tree_alumnos.column('Nombre', width=250)
        self.tree_alumnos.column('DNI', width=100)
        self.tree_alumnos.column('Inasistencias', width=100)
        
        self.tree_alumnos.pack(pady=10, padx=20)
        
        btn_actualizar = ttk.Button(frame, text="Actualizar Lista", 
                                    command=self.actualizar_lista_alumnos)
        btn_actualizar.pack(pady=10)
        
        self.actualizar_lista_alumnos()
    
    def capturar_huella_enrolar(self):
        self.huella_hash = self.huellero.capturar_huella()
        if self.huella_hash:
            self.label_huella.config(text="✓ Huella capturada correctamente", foreground="green")
        else:
            messagebox.showerror("Error", "No se pudo capturar la huella")
    
    def guardar_estudiante(self):
        nombre = self.entry_nombre.get()
        apellido = self.entry_apellido.get()
        dni = self.entry_dni.get()
        
        if not all([nombre, apellido, dni, hasattr(self, 'huella_hash')]):
            messagebox.showwarning("Advertencia", "Complete todos los campos y capture la huella")
            return
        
        id_alumno = self.gestor.agregar_alumno(nombre, apellido, dni, self.huella_hash)
        
        if id_alumno > 0:
            messagebox.showinfo("Éxito", f"Estudiante {nombre} {apellido} enrolado correctamente")
            self.limpiar_campos_enrolar()
        else:
            messagebox.showerror("Error", "No se pudo enrolar al estudiante")
    
    def registrar_asistencia_huella(self):
        huella_capturada = self.huellero.capturar_huella()
        
        if not huella_capturada:
            messagebox.showerror("Error", "No se pudo capturar la huella")
            return
        
        alumno = self.gestor.obtener_alumno_por_huella(huella_capturada)
        
        if alumno:
            hora_actual = datetime.now().strftime("%H:%M:%S")
            exito = self.gestor.registrar_asistencia(alumno['id_alumno'], hora_actual)
            
            if exito:
                mensaje = f"✓ {datetime.now().strftime('%H:%M:%S')} - {alumno['nombre']} {alumno['apellido']}\n"
                self.text_registros.insert('1.0', mensaje)
                messagebox.showinfo("Éxito", f"Asistencia registrada para {alumno['nombre']} {alumno['apellido']}")
            else:
                messagebox.showwarning("Advertencia", "Ya existe un registro para hoy")
        else:
            messagebox.showerror("Error", "Huella no reconocida")
    
    def actualizar_lista_alumnos(self):
        # Limpiar tabla
        for item in self.tree_alumnos.get_children():
            self.tree_alumnos.delete(item)
        
        # Cargar alumnos
        alumnos = self.gestor.listar_alumnos()
        for alumno in alumnos:
            inasistencias = self.gestor.contar_inasistencias(alumno['id_alumno'])
            nombre_completo = f"{alumno['nombre']} {alumno['apellido']}"
            self.tree_alumnos.insert('', 'end', values=(
                alumno['id_alumno'],
                nombre_completo,
                alumno['dni'],
                inasistencias
            ))
    
    def limpiar_campos_enrolar(self):
        self.entry_nombre.delete(0, tk.END)
        self.entry_apellido.delete(0, tk.END)
        self.entry_dni.delete(0, tk.END)
        self.label_huella.config(text="Huella no capturada", foreground="red")
        if hasattr(self, 'huella_hash'):
            delattr(self, 'huella_hash')
    
    def cerrar(self):
        self.gestor.cerrar()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = InterfazAsistencias(root)
    root.protocol("WM_DELETE_WINDOW", app.cerrar)
    root.mainloop()