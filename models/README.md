# Pretrained model assets

These are original pretrained ONNX files from OpenCV Zoo at commit
`48b10fa505aeb51fbd127fc60a5c660040e823b7`.

- `face_detection_yunet_2023mar.onnx`: YuNet face detector and landmark model.
  Selected for OpenCV 4.x compatibility. The model-specific MIT license is
  retained at `vendor/opencv_zoo/face_detection_yunet/LICENSE`.
- `face_recognition_sface_2021dec.onnx`: SFace face embedding model. Its
  model-specific Apache 2.0 license is retained at
  `vendor/opencv_zoo/face_recognition_sface/LICENSE`.

See `ASSET_SOURCES.json` for source URLs, byte sizes and SHA-256 hashes. The
downloader checks those hashes before accepting replacements. No model
training or fine-tuning has been carried out for this project.
