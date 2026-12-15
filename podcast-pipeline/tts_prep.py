import re
from num2words import num2words

def _num(s):
    s = s.replace(",", "")
    if "." in s:
        a, b = s.split(".")
        return num2words(int(a or 0)) + " point " + " ".join(num2words(int(c)) for c in b)
    return num2words(int(s))

def prep(t):
    t = t.replace("S and P", "S and P")
    t = re.sub(r"(\d[\d,]*\.?\d*) percent", lambda m: _num(m.group(1)) + " percent", t)
    t = re.sub(r"(\d[\d,]*\.?\d*) billion dollars", lambda m: _num(m.group(1)) + " billion dollars", t)
    t = re.sub(r"(\d[\d,]*\.?\d*) million dollars", lambda m: _num(m.group(1)) + " million dollars", t)
    t = re.sub(r"(\d[\d,]*\.?\d*) dollars", lambda m: _num(m.group(1)) + " dollars", t)
    t = re.sub(r"\b(20\d\d)\b", lambda m: num2words(int(m.group(1)), to="year"), t)
    t = re.sub(r"\b(\d+)-year\b", lambda m: _num(m.group(1)) + "-year", t)
    t = re.sub(r"\b(\d[\d,]*\.?\d*)\b", lambda m: _num(m.group(1)), t)
    t = t.replace("VIX", "vicks").replace("DRAM", "dee ram").replace("TSMC", "T S M C").replace("TrendForce", "Trend Force")
    t = t.replace("OpenAI", "Open A I").replace("Megaspeed", "Mega speed").replace("PwC", "P W C")
    t = t.replace("4:", "4:")
    return t
if __name__ == "__main__":
    for s in ["fell 3.2 percent to 7,066 from 7,297", "up 2.9 percent, about 1.37 million dollars", "fiscal 2027 target 125 billion from 115 billion", "to 72 cents", "ten-year 4.96 to 4.99 percent", "35.4 billion dollars", "about 84 dollars", "8.10 in earnings"]:
        print(prep(s))
