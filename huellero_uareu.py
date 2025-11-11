# huellero_uareu.py
"""
Módulo para interactuar con el lector de huellas U.are.U 4500
Compatible con Windows 10/11
"""

import ctypes
from ctypes import *
import hashlib
import os
import time

# Constantes del SDK de DigitalPersona
DPFPDD_SUCCESS = 0
DPFPDD_E_MORE_DATA = -2147024774
DPFPDD_PRIORITY_COOPERATIVE = 1

# Estructuras del SDK
class DPFPDD_DEV_INFO(Structure):
    _fields_ = [
        ("size", c_uint),
        ("name", c_char * 256),
        ("descr", c_char * 256),
        ("id", c_char * 256),
        ("modality", c_uint),
        ("technology", c_uint)
    ]

class DPFPDD_CAPTURE_PARAM(Structure):
    _fields_ = [
        ("size", c_uint),
        ("image_fmt", c_uint),
        ("image_proc", c_uint),
        ("image_res", c_uint)
    ]

class HuelleroUareU:
    """Clase para manejar el lector U.are.U 4500"""
    
    def __init__(self):
        self.dll = None
        self.device_handle = None
        self.inicializado = False
        self.modo_simulacion = False
        
        # Intentar cargar el SDK
        if not self._cargar_sdk():
            print("⚠️  Modo simulación activado (SDK no disponible)")
            self.modo_simulacion = True
            self.inicializado = True
        else:
            self.inicializado = self._inicializar_dispositivo()
    
    def _cargar_sdk(self):
        """Intenta cargar la DLL del SDK"""
        rutas_posibles = [
            r"C:\Windows\System32\dpfpdd.dll",
            r"C:\Windows\SysWOW64\dpfpdd.dll",
            r"C:\Program Files\DigitalPersona\Bin\dpfpdd.dll",
            r"C:\Program Files (x86)\DigitalPersona\Bin\dpfpdd.dll",
            "dpfpdd.dll"  # Buscar en PATH
        ]
        
        for ruta in rutas_posibles:
            if os.path.exists(ruta) or ruta == "dpfpdd.dll":
                try:
                    self.dll = ctypes.WinDLL(ruta)
                    print(f"✓ SDK cargado desde: {ruta}")
                    self._configurar_funciones()
                    return True
                except Exception as e:
                    print(f"✗ Error al cargar {ruta}: {e}")
                    continue
        
        print("✗ No se encontró dpfpdd.dll")
        return False
    
    def _configurar_funciones(self):
        """Configura las firmas de las funciones del SDK"""
        try:
            # dpfpdd_init()
            self.dll.dpfpdd_init.argtypes = []
            self.dll.dpfpdd_init.restype = c_int
            
            # dpfpdd_exit()
            self.dll.dpfpdd_exit.argtypes = []
            self.dll.dpfpdd_exit.restype = c_int
            
            # dpfpdd_query_devices()
            self.dll.dpfpdd_query_devices.argtypes = [POINTER(c_uint), POINTER(POINTER(DPFPDD_DEV_INFO))]
            self.dll.dpfpdd_query_devices.restype = c_int
            
            # dpfpdd_open()
            self.dll.dpfpdd_open.argtypes = [c_char_p, POINTER(c_void_p)]
            self.dll.dpfpdd_open.restype = c_int
            
            # dpfpdd_close()
            self.dll.dpfpdd_close.argtypes = [c_void_p]
            self.dll.dpfpdd_close.restype = c_int
            
            # dpfpdd_capture()
            self.dll.dpfpdd_capture.argtypes = [
                c_void_p,  # device handle
                POINTER(DPFPDD_CAPTURE_PARAM),  # capture params
                c_int,  # timeout
                POINTER(c_ubyte),  # image buffer
                POINTER(c_uint),  # image size
                POINTER(c_uint)  # capture result
            ]
            self.dll.dpfpdd_capture.restype = c_int
            
            # dpfpdd_start_stream()
            self.dll.dpfpdd_start_stream.argtypes = [c_void_p]
            self.dll.dpfpdd_start_stream.restype = c_int
            
            # dpfpdd_stop_stream()
            self.dll.dpfpdd_stop_stream.argtypes = [c_void_p]
            self.dll.dpfpdd_stop_stream.restype = c_int
            
            print("✓ Funciones del SDK configuradas")
            return True
            
        except Exception as e:
            print(f"✗ Error al configurar funciones: {e}")
            return False
    
    def _inicializar_dispositivo(self):
        """Inicializa el SDK y abre el primer dispositivo disponible"""
        try:
            # Inicializar SDK
            result = self.dll.dpfpdd_init()
            if result != DPFPDD_SUCCESS:
                print(f"✗ Error al inicializar SDK: {result}")
                return False
            
            print("✓ SDK inicializado")
            
            # Consultar dispositivos disponibles
            num_devices = c_uint(0)
            dev_info_ptr = POINTER(DPFPDD_DEV_INFO)()
            
            result = self.dll.dpfpdd_query_devices(byref(num_devices), byref(dev_info_ptr))
            
            if result != DPFPDD_SUCCESS or num_devices.value == 0:
                print("✗ No se encontraron dispositivos U.are.U")
                self.dll.dpfpdd_exit()
                return False
            
            print(f"✓ Encontrados {num_devices.value} dispositivo(s)")
            
            # Abrir el primer dispositivo
            device_name = dev_info_ptr[0].name
            device_handle = c_void_p()
            
            result = self.dll.dpfpdd_open(device_name, byref(device_handle))
            
            if result != DPFPDD_SUCCESS:
                print(f"✗ Error al abrir dispositivo: {result}")
                self.dll.dpfpdd_exit()
                return False
            
            self.device_handle = device_handle
            print(f"✓ Dispositivo abierto: {device_name.decode('utf-8', errors='ignore')}")
            
            return True
            
        except Exception as e:
            print(f"✗ Error al inicializar dispositivo: {e}")
            return False
    
    def capturar_huella(self, timeout_ms=10000):
        """
        Captura una huella digital y retorna su hash
        
        Args:
            timeout_ms: Tiempo máximo de espera en milisegundos
            
        Returns:
            str: Hash SHA256 de la huella capturada, o None si falla
        """
        if self.modo_simulacion:
            return self._capturar_huella_simulada()
        
        if not self.inicializado or not self.device_handle:
            print("✗ Dispositivo no inicializado")
            return None
        
        try:
            print("👆 Coloque el dedo en el lector...")
            
            # Configurar parámetros de captura
            capture_param = DPFPDD_CAPTURE_PARAM()
            capture_param.size = sizeof(DPFPDD_CAPTURE_PARAM)
            capture_param.image_fmt = 0  # RAW
            capture_param.image_proc = 0  # None
            capture_param.image_res = 500  # 500 DPI
            
            # Buffer para la imagen (tamaño máximo estimado)
            max_image_size = 500000  # 500KB
            image_buffer = (c_ubyte * max_image_size)()
            image_size = c_uint(max_image_size)
            capture_result = c_uint(0)
            
            # Iniciar stream de captura
            self.dll.dpfpdd_start_stream(self.device_handle)
            
            # Intentar capturar
            result = self.dll.dpfpdd_capture(
                self.device_handle,
                byref(capture_param),
                timeout_ms,
                image_buffer,
                byref(image_size),
                byref(capture_result)
            )
            
            # Detener stream
            self.dll.dpfpdd_stop_stream(self.device_handle)
            
            if result == DPFPDD_SUCCESS and image_size.value > 0:
                print(f"✓ Huella capturada ({image_size.value} bytes)")
                
                # Convertir buffer a bytes y generar hash
                image_data = bytes(image_buffer[:image_size.value])
                huella_hash = hashlib.sha256(image_data).hexdigest()
                
                return huella_hash
            else:
                print(f"✗ Error en captura: {result}")
                return None
                
        except Exception as e:
            print(f"✗ Error al capturar huella: {e}")
            try:
                self.dll.dpfpdd_stop_stream(self.device_handle)
            except:
                pass
            return None
    
    def _capturar_huella_simulada(self):
        """Simula la captura de huella para pruebas sin hardware"""
        print("👆 [SIMULACIÓN] Coloque el dedo en el lector...")
        time.sleep(2)  # Simular tiempo de captura
        
        # Generar un hash "único" basado en timestamp
        huella_data = f"huella_sim_{time.time()}".encode()
        huella_hash = hashlib.sha256(huella_data).hexdigest()
        
        print(f"✓ [SIMULACIÓN] Huella capturada")
        return huella_hash
    
    def verificar_huella(self, huella_hash_almacenada):
        """
        Verifica si la huella capturada coincide con la almacenada
        
        Args:
            huella_hash_almacenada: Hash de la huella a comparar
            
        Returns:
            bool: True si coinciden, False si no
        """
        huella_capturada = self.capturar_huella()
        
        if huella_capturada is None:
            return False
        
        return huella_capturada == huella_hash_almacenada
    
    def obtener_info_dispositivo(self):
        """Obtiene información del dispositivo conectado"""
        if self.modo_simulacion:
            return {
                'nombre': 'Simulador U.are.U 4500',
                'descripcion': 'Modo de prueba sin hardware',
                'id': 'SIM-001'
            }
        
        if not self.inicializado:
            return None
        
        try:
            num_devices = c_uint(0)
            dev_info_ptr = POINTER(DPFPDD_DEV_INFO)()
            
            result = self.dll.dpfpdd_query_devices(byref(num_devices), byref(dev_info_ptr))
            
            if result == DPFPDD_SUCCESS and num_devices.value > 0:
                info = dev_info_ptr[0]
                return {
                    'nombre': info.name.decode('utf-8', errors='ignore'),
                    'descripcion': info.descr.decode('utf-8', errors='ignore'),
                    'id': info.id.decode('utf-8', errors='ignore')
                }
        except Exception as e:
            print(f"✗ Error al obtener info: {e}")
        
        return None
    
    def cerrar(self):
        """Cierra el dispositivo y libera recursos"""
        if self.modo_simulacion:
            print("✓ Modo simulación cerrado")
            return
        
        try:
            if self.device_handle:
                self.dll.dpfpdd_close(self.device_handle)
                print("✓ Dispositivo cerrado")
            
            if self.dll:
                self.dll.dpfpdd_exit()
                print("✓ SDK finalizado")
                
        except Exception as e:
            print(f"✗ Error al cerrar: {e}")
    
    def __del__(self):
        """Destructor para asegurar limpieza de recursos"""
        self.cerrar()


# ==== PRUEBA DEL MÓDULO ====
if __name__ == "__main__":
    print("=== Prueba del módulo Huellero U.are.U 4500 ===\n")
    
    huellero = HuelleroUareU()
    
    if huellero.inicializado:
        # Mostrar info del dispositivo
        info = huellero.obtener_info_dispositivo()
        if info:
            print(f"\nDispositivo: {info['nombre']}")
            print(f"Descripción: {info['descripcion']}")
            print(f"ID: {info['id']}\n")
        
        # Capturar una huella de prueba
        print("=== Captura de prueba ===")
        huella1 = huellero.capturar_huella()
        
        if huella1:
            print(f"Hash de huella: {huella1[:32]}...")
            
            # Intentar capturar de nuevo para verificar
            input("\nPresione Enter para capturar nuevamente...")
            huella2 = huellero.capturar_huella()
            
            if huella2:
                print(f"Hash de huella: {huella2[:32]}...")
                
                if huella1 == huella2:
                    print("\n✓ Las huellas coinciden (mismo dedo)")
                else:
                    print("\n✗ Las huellas NO coinciden (diferente dedo)")
        
        huellero.cerrar()
    else:
        print("✗ No se pudo inicializar el huellero")