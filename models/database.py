"""
Database models and operations
"""

import mysql.connector
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

class Database:
    """Database operations class"""
    
    def __init__(self, host: str, user: str, password: str, database: str):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.init_tables()
    
    def get_connection(self):
        """Get database connection"""
        conn = mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
        )
        return conn
    
    def init_tables(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        # Symptoms table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS symptoms (
                id VARCHAR(64) PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                category VARCHAR(255),
                description TEXT,
                severity INT DEFAULT 1
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # Diseases table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diseases (
                id VARCHAR(64) PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                severity INT,
                mortality_rate FLOAT,
                contagion_level VARCHAR(255)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # Rules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rules (
                id VARCHAR(64) PRIMARY KEY,
                disease_id VARCHAR(64),
                required_symptoms TEXT,
                additional_symptoms TEXT,
                confidence INT,
                recommendations TEXT,
                FOREIGN KEY (disease_id) REFERENCES diseases(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # History table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id VARCHAR(64) PRIMARY KEY,
                case_id VARCHAR(64),
                diagnosis_result TEXT,
                created_at DATETIME,
                image_path VARCHAR(255)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # Diagnosis Image Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diagnosis_image (
                id VARCHAR(64) PRIMARY KEY,
                diagnosis_id VARCHAR(64),
                original_image LONGBLOB,
                processed_image LONGBLOB,
                detected_symptoms TEXT,
                analysis_result TEXT,
                processing_time FLOAT,
                FOREIGN KEY (diagnosis_id) REFERENCES history(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # ...feedback table creation removed...
        conn.commit()
        conn.close()
        # Insert default data if tables are empty
        # self._insert_default_data(cursor)  # Uncomment if ingin insert data default otomatis
    
    def _insert_default_data(self, cursor):
        """Insert default data into tables"""
        
        # Check if symptoms table is empty
        cursor.execute("SELECT COUNT(*) FROM symptoms")
        if cursor.fetchone()[0] == 0:
            symptoms = [
                ("G01", "Demam tinggi (≥40°C)", "umum", "Suhu tubuh melebihi 40 derajat Celsius", 2),
                ("G02", "Lepuh pada mulut/lidah", "spesifik", "Vesikel atau lepuh pada daerah mulut dan lidah", 3),
                ("G03", "Lepuh pada gusi", "spesifik", "Vesikel pada gusi dan jaringan mulut", 3),
                ("G04", "Lepuh pada moncong", "spesifik", "Lepuh pada bagian moncong/hidung", 2),
                ("G05", "Luka pada kuku/teracak", "spesifik", "Erosi dan luka pada kuku atau teracak", 3),
                ("G06", "Air liur berlebihan", "spesifik", "Produksi air liur berlebih dari mulut", 2),
                ("G07", "Nafsu makan menurun", "umum", "Penurunan konsumsi pakan", 1),
                ("G08", "Penurunan produksi susu", "spesifik", "Produksi susu menurun drastis", 2),
                ("G09", "Kepincangan/enggan berdiri", "spesifik", "Kesulitan berdiri atau berjalan", 3),
                ("G10", "Hewan gemetar", "umum", "Tremor atau gemetar pada tubuh", 2),
                ("G11", "Luka pada puting susu", "spesifik", "Erosi atau luka pada puting susu", 2),
                ("G12", "Penurunan berat badan", "umum", "Penurunan berat badan yang signifikan", 1)
            ]
            cursor.executemany(
                "INSERT INTO symptoms (id, name, category, description, severity) VALUES (%s, %s, %s, %s, %s)",
                symptoms
            )
        
        # Check if diseases table is empty
        cursor.execute("SELECT COUNT(*) FROM diseases")
        if cursor.fetchone()[0] == 0:
            diseases = [
                ("D01", "Penyakit Mulut dan Kuku (PMK) Akut", 
                 "Infeksi virus akut dengan lesi pada mulut dan kuku, sangat menular", 
                 4, 5.0, "sangat tinggi"),
                ("D02", "PMK dengan Komplikasi", 
                 "PMK dengan komplikasi pergerakan dan produksi", 
                 5, 10.0, "sangat tinggi"),
                ("D03", "Tersangka PMK Ringan", 
                 "Gejala awal atau infeksi ringan PMK", 
                 2, 1.0, "sedang"),
                ("D04", "Bukan PMK (Penyakit Lain)", 
                 "Gejala mirip PMK tetapi penyakit lain", 
                 1, 0.0, "rendah")
            ]
            cursor.executemany(
                "INSERT INTO diseases (id, name, description, severity, mortality_rate, contagion_level) VALUES (%s, %s, %s, %s, %s, %s)",
                diseases
            )
        
        # Check if rules table is empty
        cursor.execute("SELECT COUNT(*) FROM rules")
        if cursor.fetchone()[0] == 0:
            rules = [
                ("R01", "D01", json.dumps(["G02", "G05"]), json.dumps(["G01", "G03", "G04", "G06", "G08", "G09"]), 
                 95, json.dumps([
                    "Karantina ketat hewan terinfeksi minimal 30 hari",
                    "Desinfeksi kandang dan peralatan 2x sehari",
                    "Beri pakan lunak (hay basah, rumput giling)",
                    "Sediakan air bersih dan elektrolit",
                    "Hubungi dinas peternakan setempat",
                    "Vaksinasi hewan sehat di sekitar",
                    "Pisahkan anak sapi dari induk yang sakit"
                 ])),
                ("R02", "D02", json.dumps(["G02", "G05", "G09"]), json.dumps(["G01", "G06", "G08", "G11", "G12"]), 
                 85, json.dumps([
                    "Isolasi total dari hewan lain",
                    "Alas kandang empuk (jerami tebal, karet mat)",
                    "Berikan antibiotik untuk infeksi sekunder",
                    "Terapi suportif cairan dan vitamin",
                    "Monitoring suhu tubuh setiap 6 jam",
                    "Bantuan berdiri 2-3x sehari jika diperlukan",
                    "Perawatan luka kuku dengan antiseptik"
                 ])),
                ("R03", "D03", json.dumps(["G02", "G06"]), json.dumps(["G01", "G07", "G10"]), 
                 70, json.dumps([
                    "Observasi ketat selama 48 jam",
                    "Pisahkan sementara dari kelompok utama",
                    "Berikan vitamin penambah daya tahan",
                    "Pantau perkembangan gejala setiap 12 jam",
                    "Siapkan ruang karantina darurat",
                    "Catat semua perubahan gejala",
                    "Hindari stres pada hewan"
                 ])),
                ("R04", "D04", json.dumps([]), json.dumps(["G01", "G07", "G10", "G12"]), 
                 60, json.dumps([
                    "Konsultasi dokter hewan untuk diagnosa pasti",
                    "Periksa kemungkinan penyakit lain",
                    "Observasi gejala spesifik",
                    "Lakukan tes laboratorium jika memungkinkan",
                    "Pertahankan kondisi kandang optimal",
                    "Berikan perawatan suportif"
                 ]))
            ]
            cursor.executemany(
                "INSERT INTO rules (id, disease_id, required_symptoms, additional_symptoms, confidence, recommendations) VALUES (%s, %s, %s, %s, %s, %s)",
                rules
            )
    
    # Symptoms operations
    def get_all_symptoms(self) -> List[Dict]:
        """Get all symptoms"""
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM symptoms ORDER BY category, id")
        symptoms = cursor.fetchall()
        conn.close()
        return symptoms
    
    def get_symptom_by_id(self, symptom_id: str) -> Optional[Dict]:
        """Get symptom by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM symptoms WHERE id = ?", (symptom_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    # Diagnosis operations
    def save_diagnosis(self, diagnosis_data: Dict) -> str:
        """Save diagnosis to database (for simple history table)"""
        import uuid
        conn = self.get_connection()
        cursor = conn.cursor()
        diagnosis_id = str(uuid.uuid4())
        diagnosis_result = json.dumps(diagnosis_data)
        created_at = diagnosis_data.get('created_at') or datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        image_path = diagnosis_data.get('image_path', '')
        cursor.execute(
            "INSERT INTO history (id, diagnosis_result, created_at, image_path) VALUES (%s, %s, %s, %s)",
            (diagnosis_id, diagnosis_result, created_at, image_path)
        )
        conn.commit()
        conn.close()
        return diagnosis_id
    

    def get_diagnosis_history(self, limit: int = 20) -> List[Dict]:
        """Get diagnosis history (full fields)"""
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM history ORDER BY created_at DESC LIMIT %s",
            (limit,)
        )
        history = cursor.fetchall()
        conn.close()
        # Parse diagnosis_result JSON string and merge fields to top-level for frontend compatibility
        parsed_history = []
        for item in history:
            diag = {}
            try:
                diag = json.loads(item.get('diagnosis_result') or '{}')
            except Exception:
                pass
            # Merge important fields to top-level
            item['disease'] = diag.get('disease') or diag.get('diseases')
            item['confidence'] = diag.get('confidence')
            item['case_id'] = diag.get('case_id')
            # Tanggal diagnosis: prioritaskan created_at, lalu date dari diagnosis_result
            item['date'] = diag.get('created_at') or diag.get('date') or item.get('created_at')
            item['created_at'] = diag.get('created_at') or item.get('created_at')
            parsed_history.append(item)
        return parsed_history

    def get_history(self, limit: int = 20):
        """Get diagnosis history (for compatibility with app.py)"""
        return self.get_diagnosis_history(limit)
    
    def get_diagnosis_by_id(self, diagnosis_id: int) -> Optional[Dict]:
        """Get diagnosis by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM history WHERE id = %s", (diagnosis_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_diagnosis_by_case_id(self, case_id: str) -> Optional[Dict]:
        """Get diagnosis by case ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM history WHERE case_id = %s", (case_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    # Rules operations
    def get_all_rules(self) -> List[Dict]:
        """Get all rules"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT r.*, d.name as disease_name, d.description as disease_description
            FROM rules r
            JOIN diseases d ON r.disease_id = d.id
            ORDER BY r.confidence DESC
        ''')
        rules = [dict(row) for row in cursor.fetchall()]
        
        # Parse JSON fields
        for rule in rules:
            rule['required_symptoms'] = json.loads(rule['required_symptoms'])
            rule['additional_symptoms'] = json.loads(rule['additional_symptoms'])
            rule['recommendations'] = json.loads(rule['recommendations'])
        
        conn.close()
        return rules
    
    # Statistics operations
    def get_statistics(self) -> Dict:
        """Get system statistics"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Total diagnoses
        cursor.execute("SELECT COUNT(*) FROM history")
        total = cursor.fetchone()[0]
        
        # Today's diagnoses
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("SELECT COUNT(*) FROM history WHERE created_at LIKE %s", (f'{today}%',))
        today_count = cursor.fetchone()[0]
        
        # Disease distribution
        cursor.execute("SELECT diagnosis_result, COUNT(*) as count FROM history GROUP BY diagnosis_result")
        disease_stats = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Average confidence (parse from JSON field)
        cursor.execute("SELECT diagnosis_result FROM history")
        confidences = []
        for row in cursor.fetchall():
            try:
                data = json.loads(row[0])
                if 'confidence' in data:
                    confidences.append(float(data['confidence']))
            except Exception:
                pass
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # Recent diagnoses (last 7 days)
        cursor.execute('''
            SELECT DATE(created_at) as day, COUNT(*) as count 
            FROM history 
            WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            GROUP BY day
            ORDER BY day
        ''')
        weekly_stats = {str(row[0]): row[1] for row in cursor.fetchall()}
        
        conn.close()
        
        return {
            'total_diagnoses': total,
            'today_diagnoses': today_count,
            'average_confidence': round(avg_confidence, 2),
            'disease_distribution': disease_stats,
            'weekly_trend': weekly_stats
        }
    
    # Image analysis operations
    def save_image_analysis(self, analysis_data: Dict) -> int:
        """Save image analysis results"""
        import uuid
        conn = self.get_connection()
        cursor = conn.cursor()
        analysis_id = str(uuid.uuid4())
        params = (
            analysis_id,
            analysis_data.get('diagnosis_id'),
            analysis_data.get('original_image'),
            analysis_data.get('processed_image'),
            json.dumps(analysis_data.get('detected_symptoms', [])),
            analysis_data.get('analysis_result'),
            analysis_data.get('processing_time')
        )
        print('DEBUG: save_image_analysis params:', params)
        cursor.execute(
            """
            INSERT INTO diagnosis_image 
            (id, diagnosis_id, original_image, processed_image, detected_symptoms, analysis_result, processing_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            params
        )
        conn.commit()
        conn.close()
        return analysis_id
    
    def get_image_analysis(self, diagnosis_id: int) -> Optional[Dict]:
        """Get image analysis by diagnosis ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM diagnosis_image WHERE diagnosis_id = %s", (diagnosis_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None