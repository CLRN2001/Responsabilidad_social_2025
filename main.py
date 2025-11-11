# main.py
"""
Sistema de Asistencias con Huellero U.are.U 4500
Para Windows 10/11
"""

import tkinter as tk
from tkinter import messagebox
import sys
import os

# Verificar que estamos en Windows
if sys.platform != 'win32':
    print("Este sistema solo funciona en Windows")
    sys.exit(1)

# Importar módulos del proyecto
try:
    from interfaz_asistencias import InterfazAsistencias
    from huellero_uareu import HuelleroUareU
    from gestor import GestorAsistencias
except ImportError as e:
    print(f"Error al importar módulos: {e}")
    print("Asegúrate de tener todos los archivos en el mismo directorio")
    sys.exit(1)

def verificar_requisitos():
    """Verifica que el SDK del huellero esté disponible"""
    huellero = HuelleroUareU()
    if not huellero.inicializado:
        respuesta = messagebox.askyesno(
            "SDK no encontrado",
            "No se detectó el SDK del huellero U.are.U 4500.\n\n"
            "¿Deseas continuar en modo de prueba?\n"
            "(Las huellas se simularán)"
        )
        return respuesta
    return True

def main():
    """Función principal"""
    print("=" * 50)
    print("Sistema de Asistencias - U.are.U 4500")
    print("=" * 50)
    
    # Crear ventana principal
    root = tk.Tk()
    
    # Verificar requisitos antes de iniciar
    if not verificar_requisitos():
        root.destroy()
        print("Aplicación cancelada por el usuario")
        return
    
    # Iniciar aplicación
    try:
        app = InterfazAsistencias(root)
        root.protocol("WM_DELETE_WINDOW", app.cerrar)
        
        print("\n✓ Aplicación iniciada correctamente")
        print("✓ Base de datos: escuela.db")
        print("\nCerrando consola no afectará la aplicación...")
        
        root.mainloop()
        
    except Exception as e:
        messagebox.showerror("Error Fatal", f"Error al iniciar la aplicación:\n{e}")
        print(f"\n✗ Error: {e}")
    finally:
        print("\n✓ Aplicación cerrada")

if __name__ == "__main__":
    main()