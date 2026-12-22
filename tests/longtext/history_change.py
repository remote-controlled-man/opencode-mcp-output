"""Local same-path invalidation controls. No paid mode. Only mutate disposable copies."""

import os
import shutil
import subprocess
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from tests import driver
from .demand import READER, wire
from .feedback import digest
from .feedback_run import normalize
from .history_run import QUESTIONS, Turn, execute, invocation, prepare, scripted, warm
from .measure import check


def verify(observations):
    first, repeat, changed = observations
    check(first[1] == repeat[1] != changed[1], "Document did not change as planned")
    for i, (text, fingerprint, read) in enumerate(observations):
        view = driver.parse(text)
        check(("sameAsCall" in view) == (i==1), "Missing or stale match")
        if view.get("$mcpOutput")==READER:
            value = driver.parse(read)
            if "preview" in view:
                check(view["preview"]==[{"path":"/pages/6","value":value["pages"][6]}], "Changed page")
        elif view.get("$mcpOutput")=="full_text/v1":
            decoder = Path(__file__).resolve().parents[2]/"restore.mjs"
            raw = subprocess.check_output(["node", str(decoder)],input=text,text=True)
            value = driver.parse(normalize(raw,str(Path.cwd())))
        else:
            value = view
        check(digest(value)==fingerprint, "Read does not match the current document")


def replace(name, path):
    if name=="read-zh":
        path.write_text(path.read_text().replace("713","714"))
    elif name=="word-stock":
        from docx import Document
        doc = Document(path)
        doc.add_paragraph("Amended manifest.")
        doc.save(path)
    elif name=="ocr-en":
        from PIL import Image, ImageOps
        with Image.open(path) as image:
            enlarged = ImageOps.expand(image, border=8, fill="white")
        enlarged.save(path)
    else:
        import fitz
        with fitz.open(path) as pdf:
            pdf[10].insert_text((44,808), "Amended page")
            amended = pdf.tobytes()
        path.write_bytes(amended)


def trial(name, filename, field):
    alias, args, options = invocation(name,"stable")
    options["reuseDocuments"] = options.pop("autoPreview")
    root = Path.cwd()/"fixtures"
    with TemporaryDirectory(dir=root) as folder, TemporaryDirectory() as home:
        path = Path(folder)/filename
        shutil.copyfile(root/filename,path)
        if name=="read-zh":
            path.write_text(path.read_text()*2)
        args[field] = path.as_uri() if field=="uri" else str(path)
        calls, answers, observations = [], [], []
        for i, label in enumerate(("First", "Again", "After revision")):
            if i==2:
                replace(name,path)
            prompt = label + ". " + QUESTIONS[name][0][0]
            run = Turn(alias,"reuse",i,"local",scripted,calls,answers)
            with ExitStack() as stack:
                text, fingerprint, _ = execute(alias,args,options,run,question=prompt,launched=warm(name,stack),
                                                dialogue=(home,i,False))
            observations.append((text,fingerprint,next((s["result"] for s in run.steps if "result" in s), None)))
            calls = run.calls
            answers.append(run.answer)
        verify(observations)


if __name__=="__main__":
    os.umask(0o077)
    driver.check_version()
    prepare()
    for case in [("read-zh","zh.txt","path"), ("pdf-depot","pdf-depot.pdf","file_path"),
                 ("ocr-en","en.png","path"), ("word-stock","word-stock.docx","uri")]:
        trial(*case)
        print(case[0], "fresh, repeat, changed verified",flush=True)
