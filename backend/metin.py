import re


def normalize(sorgu):
    """Sorguyu model için ortak biçime getirir. Eğitimde ve sitede aynısı kullanılır."""
    s = str(sorgu).lower()
    s = re.sub(r"%([23][0-9a-f])", lambda m: chr(int(m.group(1), 16)), s)  # %27 -> '
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r" ?([^\w ]) ?", r"\1", s)  # "1  =  1" -> "1=1"
    return s
