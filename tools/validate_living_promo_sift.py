"""Synthetic end-to-end sparse promo recognition test using accepted shared SIFT."""
import sys
import tempfile
import pickle
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cv2
import numpy as np
from schema_v1_recognizer_engine import SchemaV1RecognizerEngine
from schema_v1_library_builder import extract_features
from plan_living_promo_inventory import plan
from living_promo_runtime import build_runtime,recognition_metadata,resolve_matches,resolve_inventory_target
from test_living_promo_inventory import printing,state
from test_living_promo_runtime import image_card

def main():
    cv2.setNumThreads(1)
    cv2.setRNGSeed(123)
    rng=np.random.default_rng(123)
    old=plan(state([],[]),state([image_card(1),image_card(120)],[printing(1),printing(120)]))
    new=plan(old,state([image_card(1),image_card(118),image_card(120)],[printing(1),printing(1,"staff"),printing(118),printing(120)]))
    cards,printings=build_runtime(new)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"card_library.pkl"
        engine=SchemaV1RecognizerEngine(set_id="mega-evolution-promos",set_name="MEP synthetic",card_count=len(cards),library_file=str(path),cards_by_number=recognition_metadata(cards))
        images={};refs={};blocks=[];labels=[];offset=0
        for n in sorted(cards):
            image=rng.integers(0,256,(360,256,3),dtype=np.uint8)
            cv2.putText(image,str(n),(15,150),cv2.FONT_HERSHEY_SIMPLEX,2,(255,255,255),4)
            images[n]=image
            points,desc=extract_features(image,engine.sift)
            assert len(desc)>20
            refs[n]={"number":n,"keypoints":points,"descriptor_start":offset,"descriptor_end":offset+len(desc)}
            offset+=len(desc);blocks.append(desc);labels.append(np.full(len(desc),n,dtype=np.uint16))
        with path.open("wb") as f:
            pickle.dump({"cards":refs,"global_descriptors":np.concatenate(blocks).astype(np.float32),"global_card_numbers":np.concatenate(labels)},f)
        engine.load_library()
        assert engine.library_ready,engine.library_error
        for n,image in images.items():
            result=engine.recognize_image(image)
            resolved=resolve_matches(result,cards)
            assert resolved["cards"][0]["card"]["number"]==n,(n,result)
            assert not resolved["automaticPrinting"]
            for p in resolved["cards"][0]["card"]["printings"]:
                target=resolve_inventory_target(cards,printings,p["cardId"],p["printingId"],p["printingId"])
                assert target["row"]==p["inventoryRow"]
        engine.unload_library()
        engine.load_library()
        assert engine.library_ready
        assert engine.recognize_image(images[120])["best_match"]["number"]==120
        print("PASS: sparse 001/118/120 shared SIFT; late insertion; four printing targets; unload/reload")
if __name__=="__main__":main()
