from flask import Flask, request, jsonify, render_template
import os
import base64
import sys
import logging
import time
from src.Verdexagent.logger import logging
from src.Verdexagent.exception import CustomException
from src.Verdexagent.utils import get_label_by_index
from src.Verdexagent.components.agents.coordinator import build_coordinator
from src.Verdexagent.components.agents.subagents.report_writer import build_report_agent

app = Flask(__name__)

# Define paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
YOLO_DIR = os.path.join(BASE_DIR, "yolov5")
RUNS_DIR = os.path.join(YOLO_DIR, "runs", "detect")
WEIGHTS_PATH = os.path.join(BASE_DIR, "best.pt")
DETECTED_OBJECTS_PATH = os.path.join(BASE_DIR, "detected_objects.txt")


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_latest_exp_folder():
    try:
        if not os.path.exists(RUNS_DIR):
            logger.info("Runs directory does not exist.")
            return None
        exp_folders = sorted(
            [f for f in os.listdir(RUNS_DIR) if f.startswith("exp") and f[3:].isdigit()],
            key=lambda x: int(x[3:]),
            reverse=True,
        )
        latest_folder = os.path.join(RUNS_DIR, exp_folders[0]) if exp_folders else None
        logger.info(f"Latest experiment folder: {latest_folder}")
        return latest_folder
    except Exception as e:
        logger.error(f"Error in get_latest_exp_folder: {str(e)}")
        raise CustomException(sys, e)

def run_yolo_detection(input_image_path):
    try:
        os.makedirs(RUNS_DIR, exist_ok=True)
        logger.info("Running YOLO detection...")
        os.system(
            f'python "{os.path.join(YOLO_DIR, "detect.py")}" --weights "{WEIGHTS_PATH}" '
            f'--img 416 --conf 0.5 --source "{input_image_path}" --save-txt'
        )
        latest_exp_folder = get_latest_exp_folder()
        logger.info(f"YOLO detection completed. Latest experiment folder: {latest_exp_folder}")
        return latest_exp_folder
    except Exception as e:
        logger.error(f"Error running YOLO detection: {str(e)}")
        raise CustomException(sys, e)

def process_prediction(image_data, filename):
    try:
        image_path = os.path.join(BASE_DIR, filename)
        with open(image_path, "wb") as f:
            f.write(image_data)
        logger.info(f"Image saved to: {image_path}")

        latest_exp_folder = run_yolo_detection(image_path)
        if not latest_exp_folder:
            logger.error("YOLO detection failed. No experiment folder found.")
            return None, "Detection failed", None

        output_image_path = os.path.join(latest_exp_folder, os.path.basename(image_path))
        logger.info(f"Output image path: {output_image_path}")

        label_folder = os.path.join(latest_exp_folder, "labels")
        if not os.path.exists(label_folder):
            logger.info("No labels folder found. No objects detected.")
            return "Sorry, no objects detected", None, None

        detected_labels = set()
        for label_file in os.listdir(label_folder):
            if label_file.endswith(".txt"):
                label_path = os.path.join(label_folder, label_file)
                with open(label_path, "r") as f:
                    for line in f.readlines():
                        index = int(line.strip().split()[0])
                        detected_labels.add(get_label_by_index(index))
        logger.info(f"Detected labels: {detected_labels}")

        detected_text = "\n".join(detected_labels) if detected_labels else "Sorry, no objects detected"
        with open(DETECTED_OBJECTS_PATH, "w") as txt_file:
            txt_file.write(detected_text)
        logger.info(f"Detected objects saved to: {DETECTED_OBJECTS_PATH}")

        with open(output_image_path, "rb") as img_file:
            image_base64 = base64.b64encode(img_file.read()).decode("utf-8")
        logger.info("Output image encoded to base64.")

        return detected_text, None, image_base64
    except Exception as e:
        logger.error(f"Error in process_prediction: {str(e)}")
        raise CustomException(sys, e)

def read_detected_objects(file_path):
    if not os.path.exists(file_path):
        logger.info(f"File not found: {file_path}")
        return []
    try:
        with open(file_path, "r") as file:
            detected_objects = [line.strip() for line in file.readlines() if line.strip()]
        logger.info(f"Detected objects read from file: {detected_objects}")
        return detected_objects
    except Exception as e:
        logger.error(f"Error reading detected objects: {str(e)}")
        raise CustomException(sys, e)

# Build the deep-agent coordinator once and reuse it across requests.
_coordinator = None
_report_agent = None


def get_coordinator():
    global _coordinator
    if _coordinator is None:
        logger.info("Building LeafLogic deep-agent coordinator...")
        _coordinator = build_coordinator()
    return _coordinator


def get_report_agent():
    global _report_agent
    if _report_agent is None:
        logger.info("Building LeafLogic report-writer agent...")
        _report_agent = build_report_agent()
    return _report_agent


import re as _re

_IMG_MD = _re.compile(r"!\[[^\]]*\]\([^)]*\)")


def _clean_facet(text):
    """Strip image markdown so the per-tab content stays clean and skimmable."""
    if not text:
        return ""
    text = _IMG_MD.sub("", str(text))
    # collapse blank lines left behind by removed images
    text = _re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def research_plant(plant_name: str):
    """Research a single plant with the deep-agent coordinator.

    The coordinator plans the work itself and returns a structured
    PlantResearch object (general / health / season / price).
    """
    try:
        coordinator = get_coordinator()
        result = coordinator.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            f"Research the crop/plant '{plant_name}' and produce "
                            f"a complete profile covering its general information "
                            f"(with images), health aspects, growing season and "
                            f"conditions, and current market prices."
                        ),
                    }
                ]
            },
            # Hard cap on graph steps. Two subagent calls + a structured answer
            # need only a handful of steps; this stops any runaway tool-call
            # loop from spinning indefinitely.
            config={"recursion_limit": 25},
        )

        structured = result.get("structured_response")
        if structured is not None:
            return {
                "general": _clean_facet(structured.general),
                "health": _clean_facet(structured.health),
                "season": _clean_facet(structured.season),
                "disease": _clean_facet(getattr(structured, "disease", "")),
                "price": _clean_facet(structured.price),
            }

        # Fallback: no structured output — surface the agent's last message.
        messages = result.get("messages", [])
        text = getattr(messages[-1], "content", "") if messages else ""
        return {
            "general": _clean_facet(text),
            "health": "",
            "season": "",
            "disease": "",
            "price": "",
        }

    except Exception as e:
        logger.error(f"Error in research_plant for {plant_name}: {e}")
        raise Exception(f"Error in research_plant for {plant_name}: {e}")


def execute_research_and_report(plant_names):
    research_results = {}
    try:
        if not plant_names:
            return research_results
        for plant_name in plant_names:
            research_results[plant_name] = research_plant(plant_name)
        return research_results
    except Exception as e:
        logger.error(f"Error in execute_research_and_report: {str(e)}")
        raise Exception(f"Error in execute_research_and_report: {str(e)}")

def generate_summarized_report(research_results):
    """Generate the final report with the report-writer agent (Markdown).

    Falls back to a deterministic Markdown build if the agent is unavailable.
    """
    try:
        if not research_results:
            return "No research results to summarize."
        agent = get_report_agent()
        prompt = (
            "Write the LeafLogic report from the following research:\n\n"
            + _research_to_prompt(research_results)
        )
        result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
        messages = result.get("messages", [])
        text = getattr(messages[-1], "content", "") if messages else ""
        # Some models return content as a list of blocks.
        if isinstance(text, list):
            text = "".join(
                b.get("text", "") for b in text if isinstance(b, dict)
            )
        return text.strip() or _fallback_markdown_report(research_results)
    except Exception as e:
        logger.error(f"Error in generate_summarized_report: {str(e)}")
        return _fallback_markdown_report(research_results)


def _research_to_prompt(research_results):
    parts = []
    for plant, data in research_results.items():
        parts.append(
            f"# {plant}\n\n"
            f"General:\n{data.get('general', 'No data')}\n\n"
            f"Health:\n{data.get('health', 'No data')}\n\n"
            f"Growing season:\n{data.get('season', 'No data')}\n\n"
            f"Diseases & treatment:\n{data.get('disease', 'No data')}\n\n"
            f"Market price:\n{data.get('price', 'No data')}\n"
        )
    return "\n\n".join(parts)


def _fallback_markdown_report(research_results):
    """Deterministic Markdown report used if the report agent fails."""
    lines = ["# 🌿 Plant Research Report\n"]
    for plant, data in research_results.items():
        lines.append(f"## {plant.capitalize()}\n")
        lines.append(f"### Overview\n\n{data.get('general', 'No data available.')}\n")
        lines.append(f"### Health\n\n{data.get('health', 'No data available.')}\n")
        lines.append(f"### Growing season\n\n{data.get('season', 'No data available.')}\n")
        lines.append(f"### Diseases & treatment\n\n{data.get('disease', 'No data available.')}\n")
        lines.append(f"### Market price\n\n{data.get('price', 'No data available.')}\n")
    return "\n".join(lines)

@app.route("/")
def index():
    return render_template("index.html", app_name="Verdex")

@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json["image"]
        image_data = base64.b64decode(data)
        logger.info("Image data received and decoded.")

        labels_text, error, processed_image = process_prediction(image_data, "uploaded_image.jpg")
        if error:
            logger.error(f"Error in process_prediction: {error}")
            return jsonify({"error": error, "image": None}), 500

        detected_objects = read_detected_objects(DETECTED_OBJECTS_PATH)
        logger.info(f"Detected objects: {detected_objects}")

        research_started = False
        research_results = {}
        summarized_report = "No detected objects to generate a report."
        if detected_objects:
            logger.info("Starting research and report generation.")
            research_started = True
            try:
                research_results = execute_research_and_report(detected_objects)
                summarized_report = generate_summarized_report(research_results)
                logger.info("Research and report generation completed.")
            except Exception as e:
                logger.error(f"Error in research and report generation: {str(e)}")

        # Convert Task objects to strings for serialization
        serialized_research_results = {
            plant: {key: str(value) for key, value in data.items()}
            for plant, data in research_results.items()
        }

        return jsonify(
            {
                "labels_text": labels_text,
                "image": processed_image,
                "detected_objects": detected_objects,
                "research_results": serialized_research_results,
                "summarized_report": summarized_report,
                "research_started": research_started,
            }
        )
    except Exception as e:
        logger.error(f"Error in predict endpoint: {str(e)}")
        return jsonify({"error": str(e), "image": None}), 500

@app.route("/download-pdf", methods=["POST"])
def download_pdf():
    """Render the report (HTML from the client) into a styled PDF."""
    try:
        from io import BytesIO
        from flask import send_file
        from xhtml2pdf import pisa

        payload = request.json or {}
        body_html = payload.get("html", "")
        title = payload.get("title", "Verdex report")
        stamp = time.strftime("%Y-%m-%d")

        doc = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>
  @page {{ size: A4; margin: 2cm; }}
  body {{ font-family: Helvetica, Arial, sans-serif; color: #1e2030; line-height: 1.6; font-size: 11pt; }}
  h1 {{ font-size: 20pt; margin-bottom: 2px; color: #1e2030; }}
  h2 {{ font-size: 15pt; margin-top: 18px; border-bottom: 1px solid #ddd; padding-bottom: 4px; }}
  h3 {{ font-size: 12pt; color: #4a3ac4; margin-top: 12px; }}
  a  {{ color: #5a48e8; text-decoration: none; }}
  ul, ol {{ margin: 6px 0 12px 18px; }}
  li {{ margin-bottom: 3px; }}
  .meta {{ font-size: 8pt; letter-spacing: 1px; text-transform: uppercase; color: #9aa0b5; margin-bottom: 20px; }}
  hr {{ border: none; border-top: 1px solid #eee; }}
</style></head><body>
<p class="meta">Verdex &middot; plant intelligence &middot; {stamp}</p>
{body_html}
</body></html>"""

        buf = BytesIO()
        result = pisa.CreatePDF(src=doc, dest=buf, encoding="utf-8")
        if result.err:
            logger.error("xhtml2pdf reported %s errors", result.err)
            return jsonify({"error": "PDF generation failed"}), 500
        buf.seek(0)
        safe = "".join(c for c in title if c.isalnum() or c in " -_").strip() or "report"
        return send_file(
            buf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"verdex-{safe.lower().replace(' ', '-')}-{stamp}.pdf",
        )
    except Exception as e:
        logger.error(f"Error in download_pdf endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500


# Languages offered in the report-tab dropdown (label -> instruction name).
TTS_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "ar": "Arabic",
    "zh": "Chinese",
}

_openai_client = None


def get_openai_client():
    global _openai_client
    if _openai_client is None:
        from openai import OpenAI
        _openai_client = OpenAI()  # reads OPENAI_API_KEY from env
    return _openai_client


@app.route("/tts", methods=["POST"])
def tts():
    """Translate the report into the chosen language, then speak it (OpenAI TTS)."""
    try:
        from io import BytesIO
        from flask import send_file

        payload = request.json or {}
        text = (payload.get("text") or "").strip()
        lang = payload.get("lang", "en")
        voice = payload.get("voice", "alloy")
        if not text:
            return jsonify({"error": "No text to speak."}), 400

        # Keep the audio request reasonable in size.
        text = text[:4000]
        client = get_openai_client()
        language = TTS_LANGUAGES.get(lang, "English")

        # 1) Translate (skip the call when the target is English).
        if lang != "en":
            translation = client.chat.completions.create(
                model="gpt-4o-mini",
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"Translate the user's text into {language}. "
                            "Return only the translation, plain prose suitable "
                            "for being read aloud. Drop markdown symbols."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
            )
            spoken = translation.choices[0].message.content.strip()
        else:
            spoken = text

        # 2) Text-to-speech.
        speech = client.audio.speech.create(
            model="gpt-4o-mini-tts",
            voice=voice,
            input=spoken,
        )
        audio = BytesIO(speech.read())
        audio.seek(0)
        return send_file(audio, mimetype="audio/mpeg", download_name="report.mp3")
    except Exception as e:
        logger.error(f"Error in tts endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/end-program", methods=["POST"])
def end_program():
    try:
        logger.info("Received request to shut down the application.")
        def shutdown_server():
            time.sleep(1)
            logger.info("Shutting down server.")
            os._exit(0)
        import threading
        threading.Thread(target=shutdown_server).start()
        return {"message": "Server shutting down..."}, 200
    except Exception as e:
        logger.error(f"Error in end_program endpoint: {str(e)}")
        return {"error": str(e)}, 500

if __name__ == "__main__":
    logger.info("Starting Flask server...")
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)