"""
Expert system with forward chaining for PMK diagnosis
"""

import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ForwardChainingEngine:
    """Forward chaining inference engine for PMK diagnosis"""
    
    def __init__(self, rules_data: Optional[List[Dict]] = None):
        self.rules = rules_data or self._get_default_rules()
        self.symptoms_map = self._create_symptoms_map()
    
    def _get_default_rules(self) -> List[Dict]:
        """Get default rules if none provided"""
        return [
            {
                "id": "R01",
                "disease_id": "D01",
                "disease": "Penyakit Mulut dan Kuku (PMK) Akut",
                "required": ["G02", "G05"],
                "additional": ["G01", "G03", "G04", "G06", "G08", "G09"],
                "confidence": 95,
                "description": "Infeksi virus akut dengan lesi pada mulut dan kuku, sangat menular",
                "severity": "Tinggi",
                "recommendations": [
                    "Karantina ketat hewan terinfeksi minimal 30 hari",
                    "Desinfeksi kandang dan peralatan 2x sehari",
                    "Beri pakan lunak (hay basah, rumput giling)",
                    "Sediakan air bersih dan elektrolit",
                    "Hubungi dinas peternakan setempat",
                    "Vaksinasi hewan sehat di sekitar",
                    "Pisahkan anak sapi dari induk yang sakit"
                ]
            },
            {
                "id": "R02",
                "disease_id": "D02",
                "disease": "PMK dengan Komplikasi",
                "required": ["G02", "G05", "G09"],
                "additional": ["G01", "G06", "G08", "G11", "G12"],
                "confidence": 85,
                "description": "PMK dengan komplikasi pergerakan dan produksi",
                "severity": "Sangat Tinggi",
                "recommendations": [
                    "Isolasi total dari hewan lain",
                    "Alas kandang empuk (jerami tebal, karet mat)",
                    "Berikan antibiotik untuk infeksi sekunder",
                    "Terapi suportif cairan dan vitamin",
                    "Monitoring suhu tubuh setiap 6 jam",
                    "Bantuan berdiri 2-3x sehari jika diperlukan",
                    "Perawatan luka kuku dengan antiseptik"
                ]
            },
            {
                "id": "R03",
                "disease_id": "D03",
                "disease": "Tersangka PMK Ringan",
                "required": ["G02", "G06"],
                "additional": ["G01", "G07", "G10"],
                "confidence": 70,
                "description": "Gejala awal atau infeksi ringan PMK",
                "severity": "Sedang",
                "recommendations": [
                    "Observasi ketat selama 48 jam",
                    "Pisahkan sementara dari kelompok utama",
                    "Berikan vitamin penambah daya tahan",
                    "Pantau perkembangan gejala setiap 12 jam",
                    "Siapkan ruang karantina darurat",
                    "Catat semua perubahan gejala",
                    "Hindari stres pada hewan"
                ]
            },
            {
                "id": "R04",
                "disease_id": "D04",
                "disease": "Bukan PMK (Penyakit Lain)",
                "required": [],
                "additional": ["G01", "G07", "G10", "G12"],
                "confidence": 60,
                "description": "Gejala mirip PMK tetapi mungkin penyakit lain",
                "severity": "Rendah",
                "recommendations": [
                    "Konsultasi dokter hewan untuk diagnosa pasti",
                    "Periksa kemungkinan penyakit lain",
                    "Observasi gejala spesifik",
                    "Lakukan tes laboratorium jika memungkinkan",
                    "Pertahankan kondisi kandang optimal",
                    "Berikan perawatan suportif"
                ]
            }
        ]
    
    def _create_symptoms_map(self) -> Dict[str, str]:
        """Create mapping of symptom IDs to names"""
        return {
            "G01": "Demam tinggi (≥40°C)",
            "G02": "Lepuh pada mulut/lidah",
            "G03": "Lepuh pada gusi",
            "G04": "Lepuh pada moncong",
            "G05": "Luka pada kuku/teracak",
            "G06": "Air liur berlebihan",
            "G07": "Nafsu makan menurun",
            "G08": "Penurunan produksi susu",
            "G09": "Kepincangan/enggan berdiri",
            "G10": "Hewan gemetar",
            "G11": "Luka pada puting susu",
            "G12": "Penurunan berat badan"
        }
    
    def diagnose(self, symptoms: List[str], additional_factors: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Perform diagnosis using forward chaining
        
        Args:
            symptoms: List of symptom IDs
            additional_factors: Additional factors for confidence adjustment
            
        Returns:
            Diagnosis result dictionary
        """
        if additional_factors is None:
            additional_factors = {}
        
        logger.info(f"Diagnosing with symptoms: {symptoms}")
        
        matched_rules = []
        
        # Forward chaining: Match symptoms with rules
        for rule in self.rules:
            # Check required symptoms
            if rule["required"]:
                required_match = all(req in symptoms for req in rule["required"])
            else:
                required_match = True
            
            if required_match:
                # Calculate additional symptoms match
                additional_match = [add for add in rule["additional"] if add in symptoms]
                match_count = len(additional_match)
                total_additional = len(rule["additional"])
                
                match_ratio = match_count / total_additional if total_additional > 0 else 0
                
                # Calculate confidence score
                base_confidence = rule["confidence"]
                
                # Adjust based on match ratio
                adjusted_confidence = base_confidence + (match_ratio * 20)
                
                # Adjust based on additional factors
                if additional_factors.get('image_analysis', False):
                    adjusted_confidence += 5
                
                if additional_factors.get('multiple_cases', False):
                    adjusted_confidence += 10
                
                if additional_factors.get('rapid_onset', False):
                    adjusted_confidence += 8
                
                # Cap at 100%
                adjusted_confidence = min(adjusted_confidence, 100)
                
                matched_rules.append({
                    **rule,
                    "matched_additional": additional_match,
                    "match_count": match_count,
                    "match_ratio": match_ratio,
                    "calculated_confidence": round(adjusted_confidence, 1),
                    "total_matched": len([s for s in symptoms if s in rule["required"] + rule["additional"]])
                })
        
        # If no rules matched, create default result
        if not matched_rules:
            return self._create_default_result(symptoms)
        
        # Sort by confidence and match count
        matched_rules.sort(key=lambda x: (x["calculated_confidence"], x["total_matched"]), reverse=True)
        
        # Get the best matching rule
        best_rule = matched_rules[0]
        
        # Generate result
        result = self._create_diagnosis_result(best_rule, symptoms, additional_factors)
        
        logger.info(f"Diagnosis complete: {result['disease']} ({result['confidence']}%)")
        return result
    
    def _create_default_result(self, symptoms: List[str]) -> Dict[str, Any]:
        """Create default result when no rules match"""
        return {
            "disease": "Tidak Dapat Didiagnosis",
            "disease_id": "D00",
            "confidence": 0,
            "description": "Gejala tidak mencukupi untuk diagnosis PMK. Perlu pemeriksaan lebih lanjut oleh dokter hewan.",
            "severity": "Tidak Diketahui",
            "severity_color": "secondary",
            "recommendations": [
                "Observasi hewan selama 24-48 jam",
                "Ukur suhu tubuh setiap 6 jam",
                "Pisahkan dari hewan lainnya",
                "Konsultasikan dengan dokter hewan untuk pemeriksaan fisik",
                "Ambil sampel untuk uji laboratorium jika diperlukan"
            ],
            "matched_symptoms": symptoms,
            "rule_used": None,
            "total_symptoms": len(symptoms),
            "matched_count": 0,
            "certainty_level": "Sangat Rendah"
        }
    
    def _create_diagnosis_result(self, rule: Dict, symptoms: List[str], additional_factors: Dict) -> Dict[str, Any]:
        """Create diagnosis result from matched rule"""
        
        # Determine severity level and color
        confidence = rule["calculated_confidence"]
        if confidence >= 90:
            severity_level = "Tinggi"
            severity_color = "danger"
            certainty = "Tinggi"
        elif confidence >= 70:
            severity_level = "Sedang"
            severity_color = "warning"
            certainty = "Sedang"
        elif confidence >= 50:
            severity_level = "Rendah"
            severity_color = "info"
            certainty = "Rendah"
        else:
            severity_level = "Sangat Rendah"
            severity_color = "secondary"
            certainty = "Sangat Rendah"
        
        # Generate case ID
        case_id = self._generate_case_id(rule["disease"], symptoms)
        
        # Map symptom IDs to names
        symptom_names = [self.symptoms_map.get(sid, sid) for sid in symptoms]
        
        return {
            "disease": rule["disease"],
            "disease_id": rule["disease_id"],
            "confidence": confidence,
            "description": rule["description"],
            "severity": severity_level,
            "severity_color": severity_color,
            "recommendations": rule["recommendations"],
            "matched_symptoms": symptoms,
            "matched_symptom_names": symptom_names,
            "rule_used": rule["id"],
            "total_symptoms": len(symptoms),
            "matched_count": rule["total_matched"],
            "certainty_level": certainty,
            "case_id": case_id,
            "timestamp": datetime.now().isoformat(),
            "additional_factors": additional_factors
        }
    
    def _generate_case_id(self, disease: str, symptoms: List[str]) -> str:
        """Generate unique case ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        symptoms_hash = hashlib.md5("".join(sorted(symptoms)).encode()).hexdigest()[:6].upper()
        
        disease_code = "PMK" if "PMK" in disease.upper() else "OTH"
        return f"{disease_code}-{timestamp}-{symptoms_hash}"
    
    def get_symptom_description(self, symptom_id: str) -> str:
        """Get description for a symptom"""
        return self.symptoms_map.get(symptom_id, "Deskripsi tidak tersedia")
    
    def get_all_symptoms(self) -> List[Dict[str, str]]:
        """Get all symptoms with descriptions"""
        return [
            {"id": sid, "name": name, "description": f"Gejala: {name}"}
            for sid, name in self.symptoms_map.items()
        ]
    
    def validate_symptoms(self, symptoms: List[str]) -> Dict[str, Any]:
        """Validate symptoms list"""
        valid_symptoms = []
        invalid_symptoms = []
        
        for symptom in symptoms:
            if symptom in self.symptoms_map:
                valid_symptoms.append(symptom)
            else:
                invalid_symptoms.append(symptom)
        
        return {
            "valid": valid_symptoms,
            "invalid": invalid_symptoms,
            "valid_count": len(valid_symptoms),
            "invalid_count": len(invalid_symptoms),
            "is_valid": len(invalid_symptoms) == 0
        }
    
    def explain_diagnosis(self, diagnosis_result: Dict) -> Dict[str, Any]:
        """Provide explanation for diagnosis"""
        explanation = {
            "rule_explanation": f"Diagnosis berdasarkan aturan {diagnosis_result.get('rule_used', 'Tidak diketahui')}",
            "symptom_analysis": f"Ditemukan {diagnosis_result.get('matched_count', 0)} dari {diagnosis_result.get('total_symptoms', 0)} gejala yang cocok",
            "confidence_factors": [],
            "next_steps": diagnosis_result.get('recommendations', [])[:3]
        }
        
        # Add confidence factors
        confidence = diagnosis_result.get('confidence', 0)
        if confidence >= 90:
            explanation["confidence_factors"].append("Tingkat kepercayaan tinggi karena gejala spesifik PMK terdeteksi")
        elif confidence >= 70:
            explanation["confidence_factors"].append("Tingkat kepercayaan sedang karena kombinasi gejala khas")
        else:
            explanation["confidence_factors"].append("Tingkat kepercayaan rendah, perlu pemeriksaan lanjutan")
        
        if diagnosis_result.get('additional_factors', {}).get('image_analysis'):
            explanation["confidence_factors"].append("Analisis gambar mendukung diagnosis")
        
        return explanation
    
    def batch_diagnose(self, symptoms_list: List[List[str]]) -> List[Dict]:
        """Perform batch diagnosis for multiple cases"""
        results = []
        for symptoms in symptoms_list:
            try:
                result = self.diagnose(symptoms)
                results.append(result)
            except Exception as e:
                logger.error(f"Error in batch diagnosis: {str(e)}")
                results.append({
                    "error": str(e),
                    "symptoms": symptoms,
                    "disease": "Error in diagnosis"
                })
        
        return results