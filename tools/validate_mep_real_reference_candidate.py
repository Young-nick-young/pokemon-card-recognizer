"""Build a real reference-image library from a review-only MEP candidate.
This is an isolated compatibility check, not a released catalogue or deployment.
Uses the actual registered MEP package with the shared builder.
"""
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cv2
import numpy as np
import schema_v1_library_builder as builder
from schema_v1_recognizer_engine import SchemaV1RecognizerEngine

def main():
    cv2.setNumThreads(1)
    data=json.loads((ROOT/"tools/mep_candidate_printing_matrix.json").read_text())
    assert data["status"]=="REVIEW_ONLY"
    cards=data["cards"]
    assert len(cards)==118 and [c["number"] for c in cards]==list(range(1,118))+[131]
    assert sum(len(c["printings"]) for c in cards)==161
    assert len({p["printingId"] for c in cards for p in c["printings"]})==161
    assert all(p["printingId"].startswith(c["cardId"]+":") for c in cards for p in c["printings"])
    assert all(c["status"]!="ACTIVE" for c in cards)
    assert not {118,120}.intersection(c["number"] for c in cards)
    ref131="https://images.scrydex.com/pokemon/mep-131/large"
    try:
        with urlopen(Request(ref131,method="HEAD",headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as r:
            print("MEP131 availability:",r.status,r.headers.get("Content-Type"))
    except Exception as e:
        print("MEP131 availability unverified:",type(e).__name__)
    # Include 131 for reference compatibility only; artwork identity remains under review.
    refs=tuple(builder.LibraryBuildCard(c["cardId"],c["number"],c["name"],c["referenceImage"] or ref131) for c in cards)
    assert len(refs)==118
    catalogue=builder.LibraryBuildCatalogue(data["setId"],"MEP",refs)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"card_library.pkl"
        library=builder.build_library(set_id=data["setId"],package_directory=ROOT/"sets/mega_evolution_promos",output_path=path,expected_records=118)
        from sets.mega_evolution_promos.public_package import build_public_package
        public=build_public_package()
        assert len(public["cards"])==118 and public["cards"][-1]["number"]=="131"
        assert public["inventoryWritesEnabled"] is False and sum(len(c["variants"]) for c in public["cards"]) == 147
        assert sum(bool(c["variants"]) for c in public["cards"]) == 114
        assert library["card_count"]==118
        assert list(library["cards"])==list(range(1,118))+[131]
        assert set(np.unique(library["global_card_numbers"]))==set(range(1,118))|{131}
        assert library["global_descriptors"].dtype==np.float32
        assert len(library["global_descriptors"])==len(library["global_card_numbers"])
        metadata={c.number:SimpleNamespace(number=c.number,display_number=f"MEP {c.number:03}",reference_image=c.reference_image) for c in refs}
        engine=SchemaV1RecognizerEngine(set_id=data["setId"],set_name="MEP reference candidate",card_count=len(refs),library_file=str(path),cards_by_number=metadata)
        engine.load_library()
        assert engine.library_ready,engine.library_error
        results=[]
        by_number={c.number:c for c in refs}
        for n in [1,4,9,28,37,64,82,92,93,101,111,117,131]:
            image=builder.download_card(by_number[n])
            result=engine.recognize_image(image)
            best=result.get("best_match") or {}
            results.append({"expected":n,"actual":best.get("number"),"confident":result.get("confident")})
        print("REFERENCE SELF-MATCH:",json.dumps(results))
        assert all(x["expected"]==x["actual"] for x in results)
        engine.unload_library()
        engine.load_library()
        assert engine.library_ready
        print("PASS: 118 actual reference-image identities, 13 self-matches, unload/reload; not physical scan accuracy")
if __name__=="__main__": main()
