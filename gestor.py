import sqlite3
from datetime import datetime, date, time
from typing import Optional, List, Dict, Tuple

class GestorAsistencias:
    def __init__(self, db_name: str = "asistencias.db"):
        """Inicializa el gestor y crea la BD si no existe"""
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self._conectar()
        self._crear_tablas()
    
    def _conectar(self):
        """Establece conexión con la base de datos"""
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
        print(f"✓ Conexión establecida con {self.db_name}")
    
    def _crear_tablas(self):
        """Crea las tablas si no existen"""
        # Tabla ALUMNOS
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alumnos (
                id_alumno INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                apellido TEXT NOT NULL,
                dni TEXT UNIQUE NOT NULL,
                huella_hash TEXT UNIQUE,
                hora_max_tardanza TEXT DEFAULT '08:15:00',
                max_inasistencias INTEGER DEFAULT 3,
                activo INTEGER DEFAULT 1,
                fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla ASISTENCIAS
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS asistencias (
                id_asistencia INTEGER PRIMARY KEY AUTOINCREMENT,
                id_alumno INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                hora_entrada TEXT,
                estado TEXT CHECK(estado IN ('presente', 'ausente', 'tardanza')) NOT NULL,
                notificado INTEGER DEFAULT 0,
                observaciones TEXT,
                FOREIGN KEY (id_alumno) REFERENCES alumnos(id_alumno),
                UNIQUE(id_alumno, fecha)
            )
        ''')
        
        self.conn.commit()
        print("✓ Tablas verificadas/creadas correctamente")
    
    # ==================== CRUD ALUMNOS ====================
    
    def agregar_alumno(self, nombre: str, apellido: str, dni: str, 
                       huella_hash: Optional[str] = None,
                       hora_max_tardanza: str = "08:15:00",
                       max_inasistencias: int = 3) -> int:
        """Agrega un nuevo alumno"""
        try:
            self.cursor.execute('''
                INSERT INTO alumnos (nombre, apellido, dni, huella_hash, 
                                    hora_max_tardanza, max_inasistencias)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (nombre, apellido, dni, huella_hash, hora_max_tardanza, max_inasistencias))
            self.conn.commit()
            print(f"✓ Alumno {nombre} {apellido} agregado con ID: {self.cursor.lastrowid}")
            return self.cursor.lastrowid
        except sqlite3.IntegrityError as e:
            print(f"✗ Error: DNI o huella ya registrados - {e}")
            return -1
    
    def obtener_alumno(self, id_alumno: int) -> Optional[Dict]:
        """Obtiene un alumno por ID"""
        self.cursor.execute('SELECT * FROM alumnos WHERE id_alumno = ?', (id_alumno,))
        row = self.cursor.fetchone()
        if row:
            return {
                'id_alumno': row[0],
                'nombre': row[1],
                'apellido': row[2],
                'dni': row[3],
                'huella_hash': row[4],
                'hora_max_tardanza': row[5],
                'max_inasistencias': row[6],
                'activo': row[7],
                'fecha_registro': row[8]
            }
        return None
    
    def obtener_alumno_por_huella(self, huella_hash: str) -> Optional[Dict]:
        """Obtiene un alumno por su huella digital"""
        self.cursor.execute('SELECT * FROM alumnos WHERE huella_hash = ?', (huella_hash,))
        row = self.cursor.fetchone()
        if row:
            return {
                'id_alumno': row[0],
                'nombre': row[1],
                'apellido': row[2],
                'dni': row[3],
                'huella_hash': row[4],
                'hora_max_tardanza': row[5],
                'max_inasistencias': row[6],
                'activo': row[7],
                'fecha_registro': row[8]
            }
        return None
    
    def modificar_alumno(self, id_alumno: int, **kwargs) -> bool:
        """Modifica datos de un alumno por ID"""
        campos_permitidos = ['nombre', 'apellido', 'dni', 'huella_hash', 
                            'hora_max_tardanza', 'max_inasistencias', 'activo']
        
        campos_actualizar = {k: v for k, v in kwargs.items() if k in campos_permitidos}
        
        if not campos_actualizar:
            print("✗ No hay campos válidos para actualizar")
            return False
        
        set_clause = ', '.join([f"{k} = ?" for k in campos_actualizar.keys()])
        valores = list(campos_actualizar.values()) + [id_alumno]
        
        try:
            self.cursor.execute(f'''
                UPDATE alumnos SET {set_clause} WHERE id_alumno = ?
            ''', valores)
            self.conn.commit()
            
            if self.cursor.rowcount > 0:
                print(f"✓ Alumno ID {id_alumno} actualizado correctamente")
                return True
            else:
                print(f"✗ No se encontró alumno con ID {id_alumno}")
                return False
        except sqlite3.IntegrityError as e:
            print(f"✗ Error al actualizar: {e}")
            return False
    
    def listar_alumnos(self, solo_activos: bool = True) -> List[Dict]:
        """Lista todos los alumnos"""
        if solo_activos:
            self.cursor.execute('SELECT * FROM alumnos WHERE activo = 1')
        else:
            self.cursor.execute('SELECT * FROM alumnos')
        
        alumnos = []
        for row in self.cursor.fetchall():
            alumnos.append({
                'id_alumno': row[0],
                'nombre': row[1],
                'apellido': row[2],
                'dni': row[3],
                'huella_hash': row[4],
                'hora_max_tardanza': row[5],
                'max_inasistencias': row[6],
                'activo': row[7],
                'fecha_registro': row[8]
            })
        return alumnos
    
    # ==================== CRUD ASISTENCIAS ====================
    
    def registrar_asistencia(self, id_alumno: int, hora_entrada: str,
                            fecha: Optional[str] = None,
                            observaciones: Optional[str] = None) -> bool:
        """Registra asistencia desde el huellero"""
        if fecha is None:
            fecha = date.today().isoformat()
        
        # Obtener datos del alumno
        alumno = self.obtener_alumno(id_alumno)
        if not alumno:
            print(f"✗ Alumno con ID {id_alumno} no encontrado")
            return False
        
        # Determinar estado según hora
        hora_max = alumno['hora_max_tardanza']
        if hora_entrada <= hora_max:
            estado = 'presente'
        else:
            estado = 'tardanza'
        
        try:
            self.cursor.execute('''
                INSERT INTO asistencias (id_alumno, fecha, hora_entrada, estado, observaciones)
                VALUES (?, ?, ?, ?, ?)
            ''', (id_alumno, fecha, hora_entrada, estado, observaciones))
            self.conn.commit()
            print(f"✓ Asistencia registrada: {alumno['nombre']} {alumno['apellido']} - {estado}")
            
            # Verificar si necesita notificación
            self._verificar_notificacion(id_alumno)
            return True
        except sqlite3.IntegrityError:
            print(f"✗ Ya existe registro de asistencia para este alumno en la fecha {fecha}")
            return False
    
    def marcar_ausencia(self, id_alumno: int, fecha: Optional[str] = None,
                       observaciones: Optional[str] = None) -> bool:
        """Marca ausencia manualmente"""
        if fecha is None:
            fecha = date.today().isoformat()
        
        try:
            self.cursor.execute('''
                INSERT INTO asistencias (id_alumno, fecha, estado, observaciones)
                VALUES (?, ?, 'ausente', ?)
            ''', (id_alumno, fecha, observaciones))
            self.conn.commit()
            print(f"✓ Ausencia registrada para alumno ID {id_alumno}")
            
            # Verificar si necesita notificación
            self._verificar_notificacion(id_alumno)
            return True
        except sqlite3.IntegrityError:
            print(f"✗ Ya existe registro para este alumno en la fecha {fecha}")
            return False
    
    def modificar_asistencia(self, id_asistencia: int, **kwargs) -> bool:
        """Modifica una asistencia por ID"""
        campos_permitidos = ['fecha', 'hora_entrada', 'estado', 'observaciones', 'notificado']
        
        campos_actualizar = {k: v for k, v in kwargs.items() if k in campos_permitidos}
        
        if not campos_actualizar:
            print("✗ No hay campos válidos para actualizar")
            return False
        
        set_clause = ', '.join([f"{k} = ?" for k in campos_actualizar.keys()])
        valores = list(campos_actualizar.values()) + [id_asistencia]
        
        try:
            self.cursor.execute(f'''
                UPDATE asistencias SET {set_clause} WHERE id_asistencia = ?
            ''', valores)
            self.conn.commit()
            
            if self.cursor.rowcount > 0:
                print(f"✓ Asistencia ID {id_asistencia} actualizada")
                return True
            else:
                print(f"✗ No se encontró asistencia con ID {id_asistencia}")
                return False
        except Exception as e:
            print(f"✗ Error al actualizar: {e}")
            return False
    
    # ==================== CONSULTAS Y REPORTES ====================
    
    def contar_inasistencias(self, id_alumno: int, 
                            fecha_inicio: Optional[str] = None,
                            fecha_fin: Optional[str] = None) -> int:
        """Cuenta las inasistencias de un alumno"""
        if fecha_inicio and fecha_fin:
            self.cursor.execute('''
                SELECT COUNT(*) FROM asistencias 
                WHERE id_alumno = ? AND estado = 'ausente' 
                AND fecha BETWEEN ? AND ?
            ''', (id_alumno, fecha_inicio, fecha_fin))
        else:
            self.cursor.execute('''
                SELECT COUNT(*) FROM asistencias 
                WHERE id_alumno = ? AND estado = 'ausente'
            ''', (id_alumno,))
        
        return self.cursor.fetchone()[0]
    
    def _verificar_notificacion(self, id_alumno: int) -> bool:
        """Verifica si un alumno necesita notificación por inasistencias"""
        alumno = self.obtener_alumno(id_alumno)
        if not alumno:
            return False
        
        total_inasistencias = self.contar_inasistencias(id_alumno)
        max_permitidas = alumno['max_inasistencias']
        
        if total_inasistencias >= max_permitidas:
            print(f"⚠️  ALERTA: {alumno['nombre']} {alumno['apellido']} tiene {total_inasistencias} inasistencias (máx: {max_permitidas})")
            return True
        return False
    
    def obtener_alumnos_con_alertas(self) -> List[Dict]:
        """Obtiene lista de alumnos que superaron el límite de inasistencias"""
        self.cursor.execute('''
            SELECT a.id_alumno, a.nombre, a.apellido, a.dni, a.max_inasistencias,
                   COUNT(CASE WHEN ast.estado = 'ausente' THEN 1 END) as total_inasistencias
            FROM alumnos a
            LEFT JOIN asistencias ast ON a.id_alumno = ast.id_alumno
            WHERE a.activo = 1
            GROUP BY a.id_alumno
            HAVING total_inasistencias >= a.max_inasistencias
        ''')
        
        alertas = []
        for row in self.cursor.fetchall():
            alertas.append({
                'id_alumno': row[0],
                'nombre': row[1],
                'apellido': row[2],
                'dni': row[3],
                'max_inasistencias': row[4],
                'total_inasistencias': row[5]
            })
        return alertas
    
    def obtener_historial_asistencias(self, id_alumno: int) -> List[Dict]:
        """Obtiene el historial completo de asistencias de un alumno"""
        self.cursor.execute('''
            SELECT * FROM asistencias WHERE id_alumno = ? ORDER BY fecha DESC
        ''', (id_alumno,))
        
        historial = []
        for row in self.cursor.fetchall():
            historial.append({
                'id_asistencia': row[0],
                'id_alumno': row[1],
                'fecha': row[2],
                'hora_entrada': row[3],
                'estado': row[4],
                'notificado': row[5],
                'observaciones': row[6]
            })
        return historial
    
    # ==================== UTILIDADES ====================
    
    def cerrar(self):
        """Cierra la conexión con la base de datos"""
        if self.conn:
            self.conn.close()
            print("✓ Conexión cerrada")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cerrar()


# ==================== EJEMPLO DE USO ====================
if __name__ == "__main__":
    # Usar context manager para manejo automático de conexión
    with GestorAsistencias("escuela.db") as gestor:
        
        # 1. Agregar alumnos
        print("\n=== AGREGANDO ALUMNOS ===")
        id1 = gestor.agregar_alumno("Juan", "Pérez", "12345678", "huella_001", "08:15:00", 3)
        id2 = gestor.agregar_alumno("María", "González", "87654321", "huella_002", "08:20:00", 5)
        id3 = gestor.agregar_alumno("Pedro", "Martínez", "11223344", "huella_003", "08:15:00", 3)
        
        # 2. Registrar asistencias
        print("\n=== REGISTRANDO ASISTENCIAS ===")
        gestor.registrar_asistencia(id1, "08:10:00")  # Presente
        gestor.registrar_asistencia(id2, "08:25:00")  # Tardanza
        gestor.marcar_ausencia(id3, observaciones="No asistió")
        
        # 3. Modificar datos de alumno
        print("\n=== MODIFICANDO ALUMNO ===")
        gestor.modificar_alumno(id1, max_inasistencias=5, hora_max_tardanza="08:20:00")
        
        # 4. Consultar inasistencias
        print("\n=== CONSULTANDO INASISTENCIAS ===")
        inasistencias = gestor.contar_inasistencias(id3)
        print(f"Pedro tiene {inasistencias} inasistencias")
        
        # 5. Ver alumnos con alertas
        print("\n=== ALUMNOS CON ALERTAS ===")
        alertas = gestor.obtener_alumnos_con_alertas()
        for alerta in alertas:
            print(f"⚠️  {alerta['nombre']} {alerta['apellido']}: {alerta['total_inasistencias']}/{alerta['max_inasistencias']}")
        
        # 6. Listar todos los alumnos
        print("\n=== LISTADO DE ALUMNOS ===")
        alumnos = gestor.listar_alumnos()
        for alumno in alumnos:
            print(f"ID: {alumno['id_alumno']} - {alumno['nombre']} {alumno['apellido']} (DNI: {alumno['dni']})")