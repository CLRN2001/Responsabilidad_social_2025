# verificar_huellero.py
import ctypes
import os

def verificar_sdk():
    rutas_posibles = [
        r"C:\Windows\System32\dpfpdd.dll",
        r"C:\Windows\SysWOW64\dpfpdd.dll",
        r"C:\Program Files\DigitalPersona\Bin\dpfpdd.dll",
        r"C:\Program Files (x86)\DigitalPersona\Bin\dpfpdd.dll"
    ]
    
    print("Buscando SDK del huellero U.are.U 4500...\n")
    
    for ruta in rutas_posibles:
        if os.path.exists(ruta):
            print(f"✓ Encontrado: {ruta}")
            try:
                dll = ctypes.WinDLL(ruta)
                print(f"✓ DLL cargada correctamente")
                return True
            except Exception as e:
                print(f"✗ Error al cargar: {e}")
        else:
            print(f"✗ No encontrado: {ruta}")
    
    print("\n⚠️  SDK no encontrado. Necesitas instalar el driver/SDK.")
    return False

if __name__ == "__main__":
    verificar_sdk()