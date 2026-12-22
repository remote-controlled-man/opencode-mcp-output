"""Offline regression. Query both display aliases on genuine compact Vision results."""

import time
from pathlib import Path

from tests import driver
from .choice_run import options, source
from .feedback import digest
from .feedback_run import normalize
from .first_run import execute
from .measure import check
from .versions import controls


class Alias:
    def __init__(self, path, expected):
        self.path, self.expected = path, expected

    def __call__(self, body):
        replies = [p["output"] for p in body["input"] if "call_id" in p and "output" in p]
        if not replies:
            return
        if len(replies)==1:
            return {"ref":driver.parse(replies[0])["ref"], "path":self.path}
        value = driver.parse(normalize(replies[1],str(Path.cwd())))
        check(len(replies)==2 and value==self.expected,"Changed OCR result")
        self.finished = time.monotonic()
        return "OK"


if __name__=="__main__":
    driver.check_version()
    name = "ocr-en"
    doc = controls()[name+".old"]
    _,args = source(name)
    opts = options(name,"single")
    opts["readLimitBytes"] = 524288
    for path,expected in (("/data",doc),("/data/lines",doc["lines"])):
        _,fingerprint,_ = execute(name,args,opts,Alias(path,expected))
        check(fingerprint==digest(doc),"Wrong OCR extraction")
        print(path,"matches the original")
