import os
import cv2
import numpy as np
import shutil
import zipfile
import concurrent.futures # <--- LIBRERÍA PARA PARALELISMO
from pdf2image import convert_from_path
from pyzbar.pyzbar import decode
from app.models.schemas import FileProcessResult

# --- CONFIGURACIÓN ---
POPPLER_PATH = r"C:\Release-25.12.0-0\poppler-25.12.0\Library\bin" # <--- VERIFICA TU RUTA
UPLOAD_DIR = "uploads"
PROCESSED_DIR = "static/processed"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

class PDFService:
    
    @staticmethod
    def _clean_filename(text: str) -> str:
        return "".join([c for c in text if c.isalnum() or c in ('-','_')])

    # Esta función ahora procesa UN solo archivo y devuelve su resultado
    def _process_single_file_logic(self, file_info):
        """
        Lógica aislada para procesar 1 archivo.
        file_info es una tupla: (ruta_original, nombre_original)
        """
        temp_path, original_filename = file_info
        
        try:
            # 1. Leer Barcode (DPI 300 para mejor lectura)
            # Nota: thread_count=1 evita que pdf2image intente crear sus propios hilos
            images = convert_from_path(temp_path, first_page=1, last_page=1, dpi=300, poppler_path=POPPLER_PATH, thread_count=1)
            
            code = None
            if images:
                img_np = np.array(images[0])
                img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
                img_gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                
                codes = decode(img_gray)
                if codes:
                    code = codes[0].data.decode("utf-8")
            
            # 2. Determinar nombre
            if code:
                new_name = f"{self._clean_filename(code)}.pdf"
                status = "Renombrado exitosamente"
                success = True
            else:
                new_name = original_filename
                status = "No se detectó código"
                success = False

            # 3. Mover a procesados
            final_path = os.path.join(PROCESSED_DIR, new_name)
            
            # Manejo de duplicados (simple pero efectivo para hilos)
            # Usamos un identificador aleatorio corto si hay colisión para evitar bloqueo entre hilos
            if os.path.exists(final_path):
                import uuid
                name, ext = os.path.splitext(new_name)
                final_path = os.path.join(PROCESSED_DIR, f"{name}_{uuid.uuid4().hex[:4]}{ext}")

            shutil.move(temp_path, final_path)
            
            return {
                "result_obj": FileProcessResult(
                    original_name=original_filename,
                    new_name=os.path.basename(final_path),
                    status=status,
                    success=success
                ),
                "final_path": final_path
            }
            
        except Exception as e:
            print(f"Error procesando {original_filename}: {e}")
            return {
                "result_obj": FileProcessResult(
                    original_name=original_filename,
                    new_name=original_filename,
                    status=f"Error: {str(e)}",
                    success=False
                ),
                "final_path": None
            }

    def process_files(self, files) -> tuple[list[FileProcessResult], str]:
        # Limpiar carpeta output
        for f in os.listdir(PROCESSED_DIR):
            try: os.remove(os.path.join(PROCESSED_DIR, f))
            except: pass

        # 1. Guardado Rápido (I/O Bound)
        # Primero guardamos todos los archivos en disco lo más rápido posible
        # No usamos hilos aquí porque escribir en disco suele ser secuencial
        paths_to_process = []
        for file in files:
            temp_path = os.path.join(UPLOAD_DIR, file.filename)
            with open(temp_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            paths_to_process.append((temp_path, file.filename))

        results = []
        files_to_zip = []

        print(f"--- Iniciando procesamiento paralelo de {len(paths_to_process)} archivos ---")

        # 2. Procesamiento Paralelo (CPU Bound)
        # max_workers=None usará (n_cpus * 5) por defecto, ajustándose a tu servidor potente.
        with concurrent.futures.ThreadPoolExecutor() as executor:
            # Enviamos todos los archivos a procesar a la vez
            futures = [executor.submit(self._process_single_file_logic, item) for item in paths_to_process]
            
            # Recogemos resultados conforme terminan
            for future in concurrent.futures.as_completed(futures):
                data = future.result()
                results.append(data["result_obj"])
                if data["final_path"]:
                    files_to_zip.append(data["final_path"])

        # 3. Crear ZIP
        zip_name = "lote_procesado.zip"
        zip_path = os.path.join("static", zip_name)
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for f in files_to_zip:
                zipf.write(f, os.path.basename(f))

        return results, zip_name