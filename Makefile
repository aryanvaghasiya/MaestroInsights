.PHONY: backend frontend test labels manifest features train-quick

backend:
	cd backend && uvicorn app.main:app --reload --port 8001

frontend:
	cd frontend && npm run dev

test:
	cd backend && python3 -m unittest discover -s tests

labels:
	cd backend && python3 scripts/prepare_midiexplorer_labels.py --genre-tsv /home/aryan/Downloads/midiexplorer/genre.tsv --output ../data/derived/genre_labels.csv

manifest:
	cd backend && python3 scripts/build_training_manifest.py --clean-midi-root /home/aryan/Downloads/clean_midi --genre-tsv /home/aryan/Downloads/midiexplorer/genre.tsv --output ../data/derived/training_manifest.csv --unmatched-output ../data/derived/unmatched_genre_labels.csv

features:
	cd backend && python3 scripts/extract_training_features.py --manifest ../data/derived/training_manifest.csv --output ../data/derived/training_features_quick.csv --failures-output ../data/derived/feature_failures_quick.csv --limit-per-class 120

train-quick:
	cd backend && python3 scripts/train_genre_model.py --features ../data/derived/training_features_quick.csv --output ../data/models/genre_classifier.joblib
