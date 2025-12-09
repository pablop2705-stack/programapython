import mysql.connector
from mysql.connector import Error #estos dos import son para la conexion a la base de datos
import re #importamos re para las validaciones de las contraseñas
import sys #este import es para la funcion de los asteriscos (asi lo volvemos mas seguro)
import msvcrt #este import tambien es para la funcion de astericos, asi nos aseguramos de que sirva bien en windows (perdon mac y linux no lo probe :c)

# funcion para realizar una clave super secreta con asteriscos y que no se vea :3
def input_con_asteriscos(mensaje):
    sys.stdout.write(mensaje)
    sys.stdout.flush()
    password = []
    while True:
        tecla = msvcrt.getch()
        if tecla == b'\r': 
            sys.stdout.write('\n')
            break
        elif tecla == b'\x08': 
            if len(password) > 0:
                password.pop()
                sys.stdout.write('\b \b')
                sys.stdout.flush()
        else:
            try:
                char = tecla.decode('utf-8')
                password.append(char)
                sys.stdout.write('*')
                sys.stdout.flush()
            except: pass
    return "".join(password)

# La clase de conexion a base de datos, es la mas importante ya que sin estos los datos no se guardarian de manera correcta, 
# importante estoy ocupando phpmyadmin y la conexion es local
class ConexionBD:
    def __init__(self):
        self.host = "localhost"
        self.user = "root"
        self.password = "" 
        self.database = "odontologia_db"
        self.conexion = None

    def conectar(self):
        try:
            self.conexion = mysql.connector.connect(
                host=self.host, user=self.user, password=self.password, database=self.database
            )
            return self.conexion
        except Error as e:
            print(f"[Error de Conexión]: {e}")
            return None

    def cerrar(self):
        if self.conexion and self.conexion.is_connected():
            self.conexion.close()

# Esta es la clase de usuarios, aqui se registran y se loguean los usuarios
class SistemaUsuarios:
    def __init__(self):
        self.db = ConexionBD()

    def validar_password(self, password):
        if len(password) < 8 or not re.search(r"\d", password) or not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            print("(!) Contraseña insegura (Min 8 caracteres, 1 número, 1 símbolo).")
            return False
        return True

    def registrar_usuario(self):
        print("\n--- REGISTRO ---")
        usuario = input("Usuario: ")
        while True:
            password = input_con_asteriscos("Contraseña: ")
            if self.validar_password(password): break
            
        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO usuarios (nombre_usuario, password) VALUES (%s, %s)", (usuario, password))
                conn.commit()
                print(f"[OK] Usuario '{usuario}' registrado. AHORA INICIA SESIÓN.")
            except Error as e:
                print(f"[Error] {e}")
            finally:
                cursor.close(); self.db.cerrar()

    def login(self):
        print("\n--- LOGIN ---")
        usuario = input("Usuario: ")
        password = input_con_asteriscos("Contraseña: ")

        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            # aqui se verifica el usuario y la contraseña
            cursor.execute("SELECT id, nombre_usuario FROM usuarios WHERE nombre_usuario = %s AND password = %s", (usuario, password))
            resultado = cursor.fetchone()
            cursor.close(); self.db.cerrar()

            if resultado:
                # resultado[0] es el ID (ej: 1), resultado[1] es el Nombre (ej: manolo)
                print(f"\nBienvenido al sistema, {resultado[1]} (ID: {resultado[0]}).")
                return resultado[0] # IMPORTANTE: Devolvemos el NÚMERO DE ID
            else:
                print("\n[X] Credenciales incorrectas.")
                return None
        return None

# Bienvenido a esta nueva clase, aqui se manejan las reservas dentales :3
class ClinicaDental:
    def __init__(self):
        self.db = ConexionBD()

    def agendar_reserva(self, usuario_id):
        # aqui se recibe el ID del usuario que hizo login, esto es importante ya que solo se permitira
        #  la edicion y eliminacion de las reservas que ese usuario haya creado
        print(f"\n[DEBUG] Intentando guardar reserva para el ID de usuario: {usuario_id}")
        
        if usuario_id is None:
            print("[ERROR FATAL] El ID del usuario está vacío. Vuelve a iniciar sesión.")
            return

        print("\n--- AGENDAR ---")
        paciente = input("Paciente: ")
        fecha = input("Fecha (YYYY-MM-DD): ")
        hora = input("Hora (HH:MM): ")
        motivo = input("Motivo: ")

        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            try:
                query = "INSERT INTO reservas (paciente, fecha, hora, motivo, usuario_id) VALUES (%s, %s, %s, %s, %s)"
                cursor.execute(query, (paciente, fecha, hora, motivo, usuario_id))
                conn.commit()
                print("[OK] Reserva creada exitosamente.")
            except Error as e:
                print(f"[Error SQL 1452 Detalle]: {e}")
                print("CONSEJO: Verifica que el usuario realmente exista en la tabla 'usuarios'.")
            finally:
                cursor.close(); self.db.cerrar()


    #Holiwis aqui se muestran todas las reservas de manera ordenada
    def mostrar_reservas(self):
        print("\n--- TODAS LAS RESERVAS ---")
        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            query = """
                SELECT r.id, r.paciente, r.fecha, r.hora, u.nombre_usuario 
                FROM reservas r 
                JOIN usuarios u ON r.usuario_id = u.id
            """
            cursor.execute(query)
            resultados = cursor.fetchall()
            
            print(f"{'ID':<5} {'PACIENTE':<20} {'FECHA':<12} {'HORA':<8} {'CREADO POR'}")
            print("-" * 65)
            if not resultados:
                print("No hay reservas.")
            for fila in resultados:
                print(f"{fila[0]:<5} {fila[1]:<20} {str(fila[2]):<12} {str(fila[3]):<8} {fila[4]}")
            cursor.close(); self.db.cerrar()

    def editar_reserva(self, usuario_id):
        self.mostrar_reservas()
        print("\n--- EDITAR (Solo tus reservas) ---")
        id_reserva = input("ID de reserva: ")
        if not id_reserva.isdigit(): return

        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reservas WHERE id = %s AND usuario_id = %s", (id_reserva, usuario_id))
            if not cursor.fetchone():
                print("[X] No puedes editar esta reserva (No es tuya).")
                cursor.close(); self.db.cerrar()
                return

            print("Introduce nuevos datos (Enter para mantener):")
            n_pac = input("Nuevo Paciente: ")
            n_fec = input("Nueva Fecha: ")
            n_hor = input("Nueva Hora: ")

            #importante aqui se actualizan los datos de la reserva

            if n_pac: cursor.execute("UPDATE reservas SET paciente=%s WHERE id=%s", (n_pac, id_reserva))
            if n_fec: cursor.execute("UPDATE reservas SET fecha=%s WHERE id=%s", (n_fec, id_reserva))
            if n_hor: cursor.execute("UPDATE reservas SET hora=%s WHERE id=%s", (n_hor, id_reserva))

             #por si no lo sabemos, commit es para guardar los cambios en la base de datos

            conn.commit()
            print("[OK] Actualizado.")
            cursor.close(); self.db.cerrar()

            #solo el usuario que creo la reserva puede editarla o eliminarla

    def eliminar_reserva(self, usuario_id):
        self.mostrar_reservas()
        print("\n--- ELIMINAR (Solo tus reservas) ---")
        id_reserva = input("ID a eliminar: ")
        if not id_reserva.isdigit(): return

        conn = self.db.conectar()
        if conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM reservas WHERE id = %s AND usuario_id = %s", (id_reserva, usuario_id))
            if cursor.rowcount > 0:
                conn.commit()
                print("[OK] Reserva eliminada.")
            else:
                print("[X] No puedes borrar esta reserva (No es tuya).")
            cursor.close(); self.db.cerrar()

# weno en este main comienza lo complicado asi que lo explicare pasito a pasito suave suavecito 
if __name__ == "__main__":
    sistema_auth = SistemaUsuarios()
    clinica = ClinicaDental()
    
    # Esta variable almacena el ID del usuario que ha iniciado sesión
    session_user_id = None 

    while True:
        if session_user_id is None:
            print("\n=== BIENVENIDO ===")
            print("1. Login | 2. Registro | 3. Salir")
            op = input("> ")
            if op == "1": 
                # dejamos el ID del usuario en la variable de sesión
                session_user_id = sistema_auth.login() 
            elif op == "2": 
                sistema_auth.registrar_usuario()
            elif op == "3": 
                sys.exit()
        else:
            print(f"\n=== CLÍNICA (Tu ID: {session_user_id}) ===")
            print("1. Agendar | 2. Ver Lista | 3. Editar | 4. Eliminar | 5. Logout")
            op = input("> ")

            if op == "1": 
                # agendamos la reserva del usuario que ha iniciado sesión en base a su numero identificador (ID)
                clinica.agendar_reserva(session_user_id) 
            elif op == "2": 
                clinica.mostrar_reservas()
            elif op == "3": 
                clinica.editar_reserva(session_user_id) 
            elif op == "4": 
                clinica.eliminar_reserva(session_user_id) 
            elif op == "5": 
                session_user_id = None
                print("Cerrando sesión...")

                #bueno eso fue todo todo el codigo, espero haberlon explicado bien y que te haya servido mucho :3