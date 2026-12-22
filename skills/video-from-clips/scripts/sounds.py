#!/usr/bin/env python3
"""sounds.py MODEL.tflite CLIP... : timestamps of laughter, speech, babbling etc. Runs locally.
Setup, in a throwaway venv: pip install mediapipe numpy
Model: https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite"""
import sys, subprocess as sp, numpy as np
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import audio
from mediapipe.tasks.python.components import containers
WANT={'Laughter','Baby laughter','Giggle','Belly laugh','Babbling','Speech','Child speech, kid speaking','Singing','Cheering','Applause','Squeal'}
model=audio.AudioClassifier.create_from_options(audio.AudioClassifierOptions(base_options=mpp.BaseOptions(model_asset_path=sys.argv[1]),max_results=6))
for path in sys.argv[2:]:
    a=np.frombuffer(sp.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True,check=True).stdout,dtype=np.float32).copy()
    print('==',path)
    for r in model.classify(containers.AudioData.create_from_array(a,16000)):
        hit=[f'{c.category_name} {c.score:.2f}' for c in r.classifications[0].categories if c.category_name in WANT and c.score>.25]
        if hit: print(f'{r.timestamp_ms/1000:6.1f}s', ', '.join(hit))
