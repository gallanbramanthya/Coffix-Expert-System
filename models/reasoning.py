import json
import os

# path
KB_PATH = "ontology/knowledge_base.json"
RULES_PATH = "ontology/swrl_rules.json"

# load json
def load_json(path):
    if os.path.exists(path):
        with open(path, "r", encoding='utf-8') as f:
            return json.load(f)
    return {}

KB_DATA = load_json(KB_PATH)
RULES_DATA = load_json(RULES_PATH)

# cek json
def load_knowledge_graph():
    return True if KB_DATA and RULES_DATA else None

# ambil gejala untuk cb
def get_gejala_list(onto=None):
    all_symptoms = set()
    for data in KB_DATA.values():
        for s in data.get('gejala', []):
            all_symptoms.add(s)
            
    return [{"id": s, "label": s.replace("_", " ")} for s in sorted(list(all_symptoms))]

def run_diagnosis(onto, user_symptoms_dict):
    if not user_symptoms_dict:
        return []

    disease_cf_map = {}
    matched_rules_data = {}

    if isinstance(RULES_DATA, list):
        for rule in RULES_DATA:
            gejala_syarat = rule['gejala']
            diagnosa_key = rule['nama']
            
            # Jika user memilih gejala yang ada di rule ini
            if gejala_syarat in user_symptoms_dict:
                try:
                    cf_pakar = float(rule.get('skor', 1.0))
                except ValueError:
                    cf_pakar = 1.0
                    
                cf_user = float(user_symptoms_dict[gejala_syarat])
                
                # CF Rule = CF Pakar * CF User
                cf_rule = cf_pakar * cf_user
                
                # Logika CF Kombinasi
                if diagnosa_key not in disease_cf_map:
                    disease_cf_map[diagnosa_key] = cf_rule
                    matched_rules_data[diagnosa_key] = {"gejala_cocok": [gejala_syarat]}
                else:
                    cf_old = disease_cf_map[diagnosa_key]
                    # Rumus kombinasi: CF_old + CF_new * (1 - CF_old)
                    cf_combine = cf_old + cf_rule * (1.0 - cf_old)
                    disease_cf_map[diagnosa_key] = cf_combine
                    
                    if gejala_syarat not in matched_rules_data[diagnosa_key]["gejala_cocok"]:
                        matched_rules_data[diagnosa_key]["gejala_cocok"].append(gejala_syarat)

    results = []
    for d_key, final_cf in disease_cf_map.items():
        detail = KB_DATA.get(d_key, {})
        results.append({
            "penyakit": detail.get('nama_penyakit', d_key.replace("_", " ")),
            "pengendalian": detail.get('pengendalian', []),
            "gejala_cocok": matched_rules_data[d_key]["gejala_cocok"],
            "cf_score": final_cf
        })

    # Urutkan berdasarkan nilai CF tertinggi
    results = sorted(results, key=lambda x: x['cf_score'], reverse=True)
    return results