# Running Verdex locally (YOLOv5)

This guide gets the project running on your laptop for **inference** using the
bundled `best.pt` (a YOLOv5 weight). You do **not** need to retrain and you do
**not** need AWS/S3 for this.

The detection model is **YOLOv5** and the AI agents use **OpenAI gpt-4o-mini**.

---

## 1. Prerequisites
- Python 3.10 (recommended). Anaconda/Miniconda is convenient but venv works too.
- Git.
- An OpenAI API key (required) and an Exa API key (for research).

## 2. Create and activate an environment

**Conda**
```
conda create -p ./venv python=3.10 -y
conda activate ./venv
```

**or plain venv**
```
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

## 3. Install the project requirements
```
pip install -r requirements.txt
```

## 4. Get the YOLOv5 code (required)
`app.py` runs detection by calling `yolov5/detect.py`, so the YOLOv5 repo must
live inside the project folder. Clone it into the project root:
```
git clone https://github.com/ultralytics/yolov5.git
pip install -r yolov5/requirements.txt
```
After this you should have a `yolov5/` folder next to `app.py` and `best.pt`.

## 5. Add your API keys
Copy the template and fill in your keys:
```
# macOS/Linux:
cp .env.example .env
# Windows:
copy .env.example .env
```
Then edit `.env`. At minimum set `OPENAI_API_KEY` and `EXA_API_KEY`.
(`SERPER_API_KEY` is optional; the AWS keys are only for training.)

## 6. Run the app
```
python app.py
```
Open http://localhost:5000 in your browser. Upload a plant/crop photo, hit
**Predict**, and the agents will research the detected plant(s). You can
view the summarized report directly in the page.

---

## Quick checklist
- [ ] `best.pt` is in the project root (it ships with the project)
- [ ] `yolov5/` folder exists in the project root (step 4)
- [ ] `.env` exists with `OPENAI_API_KEY` and `EXA_API_KEY`
- [ ] `requirements.txt` and `yolov5/requirements.txt` both installed

## Notes & troubleshooting
- First run downloads a few model/helper files; allow it a minute and keep internet on.
- The first detection is slow (model load); later ones are faster.
- CPU is fine for inference. No GPU required to run the app.
- If `python yolov5/detect.py` errors about a missing package, re-run
  `pip install -r yolov5/requirements.txt`.
- You do not need to run the training pipeline or AWS/S3 to use the app; the
  bundled `best.pt` is ready for inference.