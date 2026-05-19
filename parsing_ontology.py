import json
import os
import xml.etree.ElementTree as ET
from owlready2 import *

# path
ONTOLOGY_PATH = "ontology\coffeonto_rev.rdf"
OUTPUT_KB = "ontology\knowledge_base.json"
OUTPUT_RULES = "ontology\swrl_rules.json"

# helper untuk bersihin URL ontologi
def clean_iri(iri_text):
    if not iri_text: return ""
    if "#" in iri_text:
        return iri_text.split("#")[-1]
    return iri_text

def extract_data():
    print(f"🔄 Memulai ekstraksi data dari {ONTOLOGY_PATH}...")

    # parsing knowledge based/entities
    print("📦 [1/2] Mengekstrak Knowledge Base...")
    kb_data = {}
    
    try:
        onto = get_ontology(ONTOLOGY_PATH).load()
        
        target_instances = []
        if hasattr(onto, "Hama"): target_instances.extend(onto.Hama.instances())
        if hasattr(onto, "Penyakit"): target_instances.extend(onto.Penyakit.instances())
        target_instances = list(set(target_instances))

        for entity in target_instances:
            pengendalian_list = []
            if hasattr(entity, "dikendalikanDengan"):
                for sol in entity.dikendalikanDengan:
                    desc = getattr(sol, "deskripsi_pengendalian", [""])[0]
                    step = getattr(sol, "langkah_pengendalian", [""])[0]
                    pengendalian_list.append({
                        "nama": sol.name.replace("_", " "),
                        "deskripsi": desc,
                        "langkah": step
                    })

            kb_data[entity.name] = {
                "nama_penyakit": entity.name.replace("_", " "),
                "pengendalian": pengendalian_list,
                "gejala": []
            }

        if hasattr(onto, "Gejala"):
            for g in onto.Gejala.instances():
                if hasattr(g, "terdiagnosis"):
                    for p in g.terdiagnosis:
                        if p.name in kb_data:
                            kb_data[p.name]["gejala"].append(g.name)    

    except Exception as e:
        print(f"   ❌ Gagal load owlready2: {e}")
        return
    
    # parsing rule
    print("🧠 [2/2] Mengekstrak SWRL Rules (Sesuai format)...")
    rules_data = []

    try:
        tree = ET.parse(ONTOLOGY_PATH)
        root = tree.getroot()

        namespace = {
            'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
            'swrl': 'http://www.w3.org/2003/11/swrl#',
            'owl': 'http://www.w3.org/2002/07/owl#',
            'rdfs': 'http://www.w3.org/2000/01/rdf-schema#'
        }

        # Iterasi mencari semua node yang merupakan SWRL Rule
        for node in root.iter():
            is_rule = False
            if node.tag == f"{{{namespace['swrl']}}}Imp":
                is_rule = True
            elif node.tag == f"{{{namespace['rdf']}}}Description":
                type_tag = node.find("rdf:type", namespace)
                if type_tag is not None and type_tag.get(f"{{{namespace['rdf']}}}resource") == "http://www.w3.org/2003/11/swrl#Imp":
                    is_rule = True
                    
            if is_rule:
                rule_dict = {
                    "rule": "",
                    "gejala": "",
                    "nama": "",
                    "skor": "1.0"
                }
                
                # Cari ID Rule (Label)
                label_tag = node.find("rdfs:label", namespace)
                if label_tag is not None:
                    rule_dict["rule"] = label_tag.text
                else:
                    rule_dict["rule"] = f"R_{len(rules_data)+1:03d}"

                body = node.find("swrl:body", namespace)
                head = node.find("swrl:head", namespace)

                if body is not None and head is not None:
                    # 1. Cari Gejala di Body
                    for desc in body.findall(".//rdf:Description", namespace):
                        pred = desc.find("swrl:propertyPredicate", namespace)
                        if pred is not None:
                            res = pred.get(f"{{{namespace['rdf']}}}resource", "")
                            if "memilikiGejala" in res or "terdiagnosis" in res:
                                arg2 = desc.find("swrl:argument2", namespace)
                                if arg2 is not None:
                                    rule_dict["gejala"] = clean_iri(arg2.get(f"{{{namespace['rdf']}}}resource", ""))
                    
                    # 2. Cari Penyakit dan CF Pakar di Head
                    for desc in head.findall(".//rdf:Description", namespace):
                        pred = desc.find("swrl:propertyPredicate", namespace)
                        if pred is not None:
                            res = pred.get(f"{{{namespace['rdf']}}}resource", "")
                            # Jika targetnya CF Pakar
                            if "hasCFPakar" in res:
                                arg1 = desc.find("swrl:argument1", namespace)
                                if arg1 is not None:
                                    rule_dict["nama"] = clean_iri(arg1.get(f"{{{namespace['rdf']}}}resource", ""))
                                arg2 = desc.find("swrl:argument2", namespace)
                                if arg2 is not None and arg2.text:
                                    rule_dict["skor"] = arg2.text.strip()
                            
                            # Fallback (Jaga-jaga jika ada rule lama)
                            elif "terdiagnosis" in res:
                                arg2 = desc.find("swrl:argument2", namespace)
                                if arg2 is not None:
                                    rule_dict["nama"] = clean_iri(arg2.get(f"{{{namespace['rdf']}}}resource", ""))
                    
                    # Simpan hanya jika gejala dan penyakitnya ketemu
                    if rule_dict["gejala"] and rule_dict["nama"]:
                        rules_data.append(rule_dict)
        
        print(f"   ✅ Berhasil mengekstrak {len(rules_data)} rules ke JSON!")

    except Exception as e:
        print(f"   ❌ Gagal parsing XML: {e}")

    # === SIMPAN KE JSON ===
    os.makedirs("ontology", exist_ok=True)
    
    with open(OUTPUT_KB, "w", encoding='utf-8') as f:
        json.dump(kb_data, f, indent=4)
        
    with open(OUTPUT_RULES, "w", encoding='utf-8') as f:
        json.dump(rules_data, f, indent=4)

    print("\n🎉 SELESAI! File JSON telah diperbarui.")

if __name__ == "__main__":
    extract_data()